"""Role-filtered dashboards, registrant lists and safe CSV downloads."""
# Import csv support for the Django migration definitions below.
import csv
# Write useful application messages without exposing private data.
import logging

# Build database fields, counts, filters and constraints with Django's ORM.
from django.db.models import Count, Q
# Return HTTP pages/files and use the appropriate not-found response.
from django.http import HttpResponse
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import get_object_or_404, render

# Bring in the project's OrganizerRequest definitions used by this file.
from accounts.models import OrganizerRequest
# Bring in the project's Event, EventCategory definitions used by this file.
from events.models import Event, EventCategory
# Bring in the project's check_event_owner definitions used by this file.
from events.services import check_event_owner
# Bring in the project's filtered_events definitions used by this file.
from events.views import filtered_events
# Bring in the project's administrator_required, organizer_required definitions used by this file.
from portal.helpers import administrator_required, organizer_required
# Bring in the project's RSVP definitions used by this file.
from rsvps.models import RSVP

# Record export access using user IDs and row counts rather than personal data.
logger = logging.getLogger("rsvps.exports")


# Start report queries with the current user's permitted event scope.
def authorized_events(user):
    # Every report and export starts with the same ownership restriction.
    queryset = Event.objects.select_related("category", "organizer")
    # Check administrator access before exposing or changing protected data.
    if not user.is_staff:
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(organizer=user)
    # Return the filtered set of permitted event records.
    return queryset


# Require approved organizer or administrator access before running this page.
@organizer_required
# Calculate current RSVP totals and capacity for the permitted filtered events.
def dashboard(request):
    # Keep only the events permitted for the current report and its filters.
    events = filtered_events(request, authorized_events(request.user))
    # Read the status filter and apply it only if it is a defined status choice.
    status = request.GET.get("status", "")
    # Check that this record is in the correct workflow state for the requested action.
    if status in Event.Status.values:
        # Narrow or order the database queryset before it is displayed or counted.
        events = events.filter(status=status)
    # Read the optional event filter before checking its authorized scope.
    event_id = request.GET.get("event", "")
    # Only treat this event filter as a record ID when it contains digits.
    if event_id.isdigit():
        # Narrow or order the database queryset before it is displayed or counted.
        events = events.filter(pk=event_id)
    # Distinct is unnecessary here: every Count joins the same RSVP table.
    events = events.annotate(
        # Count all currently stored reservations for each event.
        rsvp_total=Count("rsvps"),
        # Count only guest reservations for the guest/account breakdown.
        guest_total=Count("rsvps", filter=Q(rsvps__registration_source="GUEST")),
        # Count only account-linked reservations for that same breakdown.
        account_total=Count("rsvps", filter=Q(rsvps__registration_source="ACCOUNT")),
    )
    # Prepare the permitted database rows used by this page or export.
    rows = list(events)
    # Calculate the display values for each event in the filtered report.
    for event in rows:
        # Set the event's seats left using the already-validated operation.
        event.seats_left = max(0, event.capacity - event.rsvp_total)
        # Set the event's occupancy using the already-validated operation.
        event.occupancy = round(event.rsvp_total / event.capacity * 100, 1)
    # Keep the current filters so the CSV link exports the same event scope.
    export_query = request.GET.copy()
    # Render the Django template 'reports/dashboard.html' with this view's page data.
    return render(request, "reports/dashboard.html", {
        # Pass the filtered events and their combined current RSVP count to the report.
        "events": rows, "total_rsvps": sum(event.rsvp_total for event in rows),
        # Add the selected event capacities for the report summary.
        "total_capacity": sum(event.capacity for event in rows),
        # Add the selected event guest counts for the report summary.
        "guest_total": sum(event.guest_total for event in rows),
        # Pass category and status choices for the report's existing filters.
        "categories": EventCategory.objects.all(), "statuses": Event.Status.choices,
        # Encode the same filters into the CSV download link.
        "export_query": export_query.urlencode(),
    })


# Require approved organizer or administrator access before running this page.
@organizer_required
# Display collected registration details only to this event's owner or an administrator.
def registrants(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(Event, pk=pk)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(request.user, event)
    # Prepare the permitted database rows used by this page or export.
    rows = event.rsvps.all()
    # Trim the search phrase and limit its length before querying.
    search = request.GET.get("q", "").strip()[:150]
    # Apply a text filter only when the visitor supplied a search phrase.
    if search:
        # Narrow or order the database queryset before it is displayed or counted.
        rows = rows.filter(Q(attendee_name__icontains=search) | Q(email_snapshot__icontains=search))
    # Render the Django template 'reports/registrants.html' with this view's page data.
    return render(request, "reports/registrants.html", {"event": event, "rsvps": rows})


# Keep spreadsheet software from interpreting an exported value as a formula.
def csv_value(value):
    # Spreadsheets can interpret these prefixes as executable formulas.
    text = "" if value is None else str(value)
    # Detect formula prefixes or leading control characters before exporting a spreadsheet cell.
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        # Prefix a risky value with an apostrophe so it is treated as text by spreadsheets.
        text = "'" + text
    # Return the spreadsheet-safe text for this CSV cell.
    return text


# Require approved organizer or administrator access before running this page.
@organizer_required
# Write a filtered CSV without WhatsApp numbers or private guest secrets.
def export_csv(request):
    # Keep only the events permitted for the current report and its filters.
    events = filtered_events(request, authorized_events(request.user))
    # Read the optional event filter before checking its authorized scope.
    event_id = request.GET.get("event", "")
    # Only treat this event filter as a record ID when it contains digits.
    if event_id.isdigit():
        # Do not silently export another event if a forged ID was supplied.
        get_object_or_404(events, pk=event_id)
        # Narrow or order the database queryset before it is displayed or counted.
        events = events.filter(pk=event_id)
    # Read the status filter and apply it only if it is a defined status choice.
    status = request.GET.get("status", "")
    # Check that this record is in the correct workflow state for the requested action.
    if status in Event.Status.values:
        # Narrow or order the database queryset before it is displayed or counted.
        events = events.filter(status=status)
    # Prepare the permitted database rows used by this page or export.
    rows = RSVP.objects.filter(event__in=events).select_related("event")
    # Prepare the HTTP response and its appropriate content type.
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    # Set this response header to control downloads, caching or private-page exposure.
    response["Content-Disposition"] = 'attachment; filename="ug-event-registrations.csv"'
    # Add a UTF-8 marker so spreadsheet software reads the CSV text correctly.
    response.write("\ufeff")
    # Write correctly escaped CSV rows directly into the download response.
    writer = csv.writer(response)
    # WhatsApp numbers and management secrets are deliberately not export columns.
    writer.writerow(["Event ID", "Event", "Event status", "RSVP UUID", "Full name", "Collected email", "Source", "Registered at (UTC)"])
    # Start a counter for the exported rows or this request window.
    count = 0
    # Write one authorized stored registration at a time into the CSV.
    for rsvp in rows.iterator():
        # Write this CSV row using the already-approved columns and spreadsheet-safe values.
        writer.writerow([csv_value(value) for value in [
            # Export the permitted event details and this reservation's UUID reference.
            rsvp.event_id, rsvp.event.title, rsvp.event.status, rsvp.pk,
            # Export the captured name/email, registration source and UTC timestamp.
            rsvp.attendee_name, rsvp.email_snapshot, rsvp.registration_source, rsvp.registered_at.isoformat(),
        ]])
        # Count the exported row without logging its contact details.
        count += 1
    # Access evidence contains record counts and IDs, never exported contact data.
    logger.info("CSV export by user ID %s: %s registration rows.", request.user.pk, count)
    # Return the completed HTTP page/file response to the browser.
    return response


# Require administrator access before running this page.
@administrator_required
# Show administrator review queues and current platform totals.
def admin_dashboard(request):
    # Render the Django template 'reports/admin.html' with this view's page data.
    return render(request, "reports/admin.html", {
        # Show current stored event and RSVP totals without inventing attendance figures.
        "event_total": Event.objects.count(), "rsvp_total": RSVP.objects.count(),
        # Load the events still waiting for their first publication review.
        "pending_events": Event.objects.filter(status=Event.Status.PENDING).select_related("organizer"),
        # Load organizer requests still waiting for an administrator decision.
        "pending_requests": OrganizerRequest.objects.filter(status=OrganizerRequest.Status.PENDING).select_related("requester"),
        # Count each category's distinct events and current registrations for the summary.
        "category_counts": EventCategory.objects.annotate(event_total=Count("events", distinct=True), rsvp_total=Count("events__rsvps")),
        # Group events by their current status and count each group.
        "status_counts": Event.objects.values("status").annotate(total=Count("pk")).order_by("status"),
    })
