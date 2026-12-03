"""Role-filtered dashboards, registrant lists and safe CSV downloads."""
import csv
import logging

from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from accounts.models import OrganizerRequest
from events.models import Event, EventCategory
from events.services import check_event_owner
from events.views import filtered_events
from portal.helpers import administrator_required, organizer_required
from rsvps.models import RSVP

logger = logging.getLogger("rsvps.exports")


def authorized_events(user):
    # Every report and export starts with the same ownership restriction.
    queryset = Event.objects.select_related("category", "organizer")
    if not user.is_staff:
        queryset = queryset.filter(organizer=user)
    return queryset


@organizer_required
def dashboard(request):
    events = filtered_events(request, authorized_events(request.user))
    status = request.GET.get("status", "")
    if status in Event.Status.values:
        events = events.filter(status=status)
    event_id = request.GET.get("event", "")
    if event_id.isdigit():
        events = events.filter(pk=event_id)
    # Distinct is unnecessary here: every Count joins the same RSVP table.
    events = events.annotate(
        rsvp_total=Count("rsvps"),
        guest_total=Count("rsvps", filter=Q(rsvps__registration_source="GUEST")),
        account_total=Count("rsvps", filter=Q(rsvps__registration_source="ACCOUNT")),
    )
    rows = list(events)
    for event in rows:
        event.seats_left = max(0, event.capacity - event.rsvp_total)
        event.occupancy = round(event.rsvp_total / event.capacity * 100, 1)
    export_query = request.GET.copy()
    return render(request, "reports/dashboard.html", {
        "events": rows, "total_rsvps": sum(event.rsvp_total for event in rows),
        "total_capacity": sum(event.capacity for event in rows),
        "guest_total": sum(event.guest_total for event in rows),
        "categories": EventCategory.objects.all(), "statuses": Event.Status.choices,
        "export_query": export_query.urlencode(),
    })


@organizer_required
def registrants(request, pk):
    event = get_object_or_404(Event, pk=pk)
    check_event_owner(request.user, event)
    rows = event.rsvps.all()
    search = request.GET.get("q", "").strip()[:150]
    if search:
        rows = rows.filter(Q(attendee_name__icontains=search) | Q(email_snapshot__icontains=search))
    return render(request, "reports/registrants.html", {"event": event, "rsvps": rows})


def csv_value(value):
    # Spreadsheets can interpret these prefixes as executable formulas.
    text = "" if value is None else str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        text = "'" + text
    return text


@organizer_required
def export_csv(request):
    events = filtered_events(request, authorized_events(request.user))
    event_id = request.GET.get("event", "")
    if event_id.isdigit():
        # Do not silently export another event if a forged ID was supplied.
        get_object_or_404(events, pk=event_id)
        events = events.filter(pk=event_id)
    status = request.GET.get("status", "")
    if status in Event.Status.values:
        events = events.filter(status=status)
    rows = RSVP.objects.filter(event__in=events).select_related("event")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="ug-event-registrations.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    # WhatsApp numbers and management secrets are deliberately not export columns.
    writer.writerow(["Event ID", "Event", "Event status", "RSVP UUID", "Full name", "Collected email", "Source", "Registered at (UTC)"])
    count = 0
    for rsvp in rows.iterator():
        writer.writerow([csv_value(value) for value in [
            rsvp.event_id, rsvp.event.title, rsvp.event.status, rsvp.pk,
            rsvp.attendee_name, rsvp.email_snapshot, rsvp.registration_source, rsvp.registered_at.isoformat(),
        ]])
        count += 1
    # Access evidence contains record counts and IDs, never exported contact data.
    logger.info("CSV export by user ID %s: %s registration rows.", request.user.pk, count)
    return response


@administrator_required
def admin_dashboard(request):
    return render(request, "reports/admin.html", {
        "event_total": Event.objects.count(), "rsvp_total": RSVP.objects.count(),
        "pending_events": Event.objects.filter(status=Event.Status.PENDING).select_related("organizer"),
        "pending_requests": OrganizerRequest.objects.filter(status=OrganizerRequest.Status.PENDING).select_related("requester"),
        "category_counts": EventCategory.objects.annotate(event_total=Count("events", distinct=True), rsvp_total=Count("events__rsvps")),
        "status_counts": Event.objects.values("status").annotate(total=Count("pk")).order_by("status"),
    })
