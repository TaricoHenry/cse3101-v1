"""Public listings and the organizer's ordinary Django pages."""
# Use Django's saved messages to explain the result on the next page.
from django.contrib import messages
# Raise readable validation or permission errors through Django.
from django.core.exceptions import ValidationError
# Split the event catalog into manageable result pages.
from django.core.paginator import Paginator
# Build database fields, counts, filters and constraints with Django's ORM.
from django.db.models import Count, Q
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import get_object_or_404, redirect, render
# Build a page address from its named URL instead of hard-coding a path.
from django.urls import reverse
# Read date filters in the expected year-month-day format.
from django.utils.dateparse import parse_date

# Bring in the project's ReviewForm definitions used by this file.
from accounts.forms import ReviewForm
# Bring in the project's EventForm definitions used by this file.
from events.forms import EventForm
# Bring in the project's Event, EventCategory definitions used by this file.
from events.models import Event, EventCategory
# Bring in the project's cancel_event, check_event_owner, delete_draft, review_event, save_event, submit_event definitions used by this file.
from events.services import cancel_event, check_event_owner, delete_draft, review_event, save_event, submit_event
# Bring in the project's administrator_required, organizer_required definitions used by this file.
from portal.helpers import administrator_required, organizer_required


# Apply the existing search, category and date filters to an event queryset.
def filtered_events(request, queryset):
    # Ignore invalid filter inputs instead of allowing a malformed URL to crash.
    search = request.GET.get("q", "").strip()[:150]
    # Link the event to its category; PROTECT prevents deleting a category in use.
    category = request.GET.get("category", "")
    # Handle the expected failure below so an invalid request gets a useful response.
    try:
        # Read a valid lower date bound, or ignore an invalid/missing date.
        date_from = parse_date(request.GET.get("from", ""))
    # Ignore an invalid calendar date rather than crashing the event filters.
    except ValueError:
        # Read a valid lower date bound, or ignore an invalid/missing date.
        date_from = None
    # Handle the expected failure below so an invalid request gets a useful response.
    try:
        # Read a valid upper date bound, or ignore an invalid/missing date.
        date_to = parse_date(request.GET.get("to", ""))
    # Ignore an invalid calendar date rather than crashing the event filters.
    except ValueError:
        # Read a valid upper date bound, or ignore an invalid/missing date.
        date_to = None
    # Apply a text filter only when the visitor supplied a search phrase.
    if search:
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(venue__icontains=search))
    # Apply a category ID only when the filter is numeric.
    if category.isdigit():
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(category_id=category)
    # Apply the lower date bound only when it parsed successfully.
    if date_from:
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(starts_at__date__gte=date_from)
    # Apply the upper date bound only when it parsed successfully.
    if date_to:
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(starts_at__date__lte=date_to)
    # Return the filtered set of permitted event records.
    return queryset


# List only published events with filtering and pagination.
def catalog(request):
    # Prepare an ORM queryset; the later filters still run on the database.
    queryset = Event.objects.filter(status=Event.Status.PUBLISHED).select_related("category", "organizer").annotate(rsvp_total=Count("rsvps"))
    # Narrow or order the database queryset before it is displayed or counted.
    queryset = filtered_events(request, queryset).order_by("starts_at", "pk")
    # Select the requested catalog page while handling invalid page numbers safely.
    page = Paginator(queryset, 9).get_page(request.GET.get("page"))
    # Render the Django template 'events/catalog.html' with this view's page data.
    return render(request, "events/catalog.html", {
        # Pass this catalog page and the active category filter choices to the template.
        "page_obj": page, "categories": EventCategory.objects.filter(is_active=True),
        # Show the total published event count without counting hidden drafts or pending events.
        "published_count": Event.objects.filter(status=Event.Status.PUBLISHED).count(),
    })


# Display an event only when this visitor is allowed to see it.
def event_detail(request, pk, slug):
    # Owners/admins can preview; everyone else only sees published records.
    queryset = Event.objects.select_related("category", "organizer")
    # Check the current login and access requirements before continuing this branch.
    if not request.user.is_authenticated or not request.user.is_staff:
        # Check the current login and access requirements before continuing this branch.
        if request.user.is_authenticated and request.user.is_organizer:
            # Narrow or order the database queryset before it is displayed or counted.
            queryset = queryset.filter(Q(status=Event.Status.PUBLISHED) | Q(organizer=request.user))
        # Use this alternative when the preceding condition did not apply.
        else:
            # Narrow or order the database queryset before it is displayed or counted.
            queryset = queryset.filter(status=Event.Status.PUBLISHED)
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(queryset, pk=pk)
    # Render the Django template 'events/detail.html' with this view's page data.
    return render(request, "events/detail.html", {"event": event})


# Require approved organizer or administrator access before running this page.
@organizer_required
# List all permitted events for the current organizer or administrator.
def organizer_events(request):
    # Administrators see all events; organizers see only their own.
    queryset = Event.objects.select_related("category").annotate(rsvp_total=Count("rsvps"))
    # Check administrator access before exposing or changing protected data.
    if not request.user.is_staff:
        # Narrow or order the database queryset before it is displayed or counted.
        queryset = queryset.filter(organizer=request.user)
    # Keep only the events permitted for the current report and its filters.
    events = filtered_events(request, queryset)
    # Render the Django template 'events/organizer_list.html' with this view's page data.
    return render(request, "events/organizer_list.html", {"events": events, "categories": EventCategory.objects.all()})


# Require approved organizer or administrator access before running this page.
@organizer_required
# Display the event form and pass validated edits to the save service.
def event_edit(request, pk=None):
    # Link this RSVP to its event and protect the referenced event from deletion.
    event = get_object_or_404(Event, pk=pk) if pk else None
    # Apply the ownership check when an existing event is being edited.
    if event:
        # Verify that the acting user is permitted to manage this event.
        check_event_owner(request.user, event)
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = EventForm(request.POST or None, instance=event)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Save permitted event edits while checking capacity under a database lock.
            event = save_event(request.user, form.cleaned_data, pk)
            # Save a success message for the page displayed after this action.
            messages.success(request, "Event saved. Published edits take effect immediately." if event.status == Event.Status.PUBLISHED else "Draft saved. Preview it before submitting for approval.")
            # Send the browser to 'organizer_event' after processing the request.
            return redirect("organizer_event", pk=event.pk)
        # Show the service validation problem through the form or page message.
        except ValidationError as error:
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error(None, " ".join(error.messages))
    # Render the Django template 'events/form.html' with this view's page data.
    return render(request, "events/form.html", {"form": form, "event": event})


# Require approved organizer or administrator access before running this page.
@organizer_required
# Show an owned event's management actions and saved RSVP preview.
def organizer_event(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(Event, pk=pk)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(request.user, event)
    # Render the Django template 'events/manage.html' with this view's page data.
    return render(request, "events/manage.html", {"event": event})


# Require approved organizer or administrator access before running this page.
@organizer_required
# Require a confirmation POST before submitting, cancelling or deleting an event.
def event_action(request, pk, action):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(Event, pk=pk)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(request.user, event)
    # Keep each confirmed event action's heading, explanation and button label together.
    descriptions = {
        # Explain that submission sends a draft to initial administrator review.
        "submit": ("Submit for initial approval?", "An administrator will review this event before its first publication.", "Submit event"),
        # Explain that event cancellation keeps registrations and blocks new ones.
        "cancel": ("Cancel this event?", "Existing RSVPs will be retained. New registrations will be blocked.", "Cancel event"),
        # Explain that confirmed deletion permanently removes only an unused draft.
        "delete": ("Permanently delete this draft?", "Only unused drafts can be deleted. This cannot be undone.", "Delete draft"),
    }
    # Read the selected action's confirmation heading, explanation and button text.
    title, description, button = descriptions[action]
    # Only process a submitted POST; a normal GET just displays this page.
    if request.method == "POST":
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Select the requested submit action without changing the other workflows.
            if action == "submit":
                # Move an owned draft or rejected event into the initial review queue.
                submit_event(request.user, pk)
            # Check this alternative only when the earlier branch did not apply.
            elif action == "cancel":
                # Cancel a published event without removing its stored RSVP records.
                cancel_event(request.user, pk)
            # Use this alternative when the preceding condition did not apply.
            else:
                # Permanently remove only an owned draft with no reservations.
                delete_draft(request.user, pk)
            # Save a success message for the page displayed after this action.
            messages.success(request, "Event action completed.")
            # Send the browser to 'organizer_events' after processing the request.
            return redirect("organizer_events")
        # Show the service validation problem through the form or page message.
        except ValidationError as error:
            # Save a error message for the page displayed after this action.
            messages.error(request, " ".join(error.messages))
            # Send the browser to 'organizer_event' after processing the request.
            return redirect("organizer_event", pk=pk)
    # Render the Django template 'confirm.html' with this view's page data.
    return render(request, "confirm.html", {"title": title, "description": description, "button": button, "back_url": reverse("organizer_event", args=[pk])})


# Require administrator access before running this page.
@administrator_required
# Display and process the administrator's initial event review form.
def event_review(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(Event, pk=pk)
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = ReviewForm(request.POST or None)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Record an administrator's initial publication decision.
            review_event(request.user, pk, form.cleaned_data["decision"], form.cleaned_data["notes"])
            # Save a success message for the page displayed after this action.
            messages.success(request, "Event review saved.")
            # Send the browser to 'admin_dashboard' after processing the request.
            return redirect("admin_dashboard")
        # Show the service validation problem through the form or page message.
        except ValidationError as error:
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error(None, error)
    # Render the Django template 'events/review.html' with this view's page data.
    return render(request, "events/review.html", {"event": event, "form": form})
