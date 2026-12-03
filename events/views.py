"""Public listings and the organizer's ordinary Django pages."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date

from accounts.forms import ReviewForm
from events.forms import EventForm
from events.models import Event, EventCategory
from events.services import cancel_event, check_event_owner, delete_draft, review_event, save_event, submit_event
from portal.helpers import administrator_required, organizer_required


def filtered_events(request, queryset):
    # Ignore invalid filter inputs instead of allowing a malformed URL to crash.
    search = request.GET.get("q", "").strip()[:150]
    category = request.GET.get("category", "")
    try:
        date_from = parse_date(request.GET.get("from", ""))
    except ValueError:
        date_from = None
    try:
        date_to = parse_date(request.GET.get("to", ""))
    except ValueError:
        date_to = None
    if search:
        queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(venue__icontains=search))
    if category.isdigit():
        queryset = queryset.filter(category_id=category)
    if date_from:
        queryset = queryset.filter(starts_at__date__gte=date_from)
    if date_to:
        queryset = queryset.filter(starts_at__date__lte=date_to)
    return queryset


def catalog(request):
    queryset = Event.objects.filter(status=Event.Status.PUBLISHED).select_related("category", "organizer").annotate(rsvp_total=Count("rsvps"))
    queryset = filtered_events(request, queryset).order_by("starts_at", "pk")
    page = Paginator(queryset, 9).get_page(request.GET.get("page"))
    return render(request, "events/catalog.html", {
        "page_obj": page, "categories": EventCategory.objects.filter(is_active=True),
        "published_count": Event.objects.filter(status=Event.Status.PUBLISHED).count(),
    })


def event_detail(request, pk, slug):
    # Owners/admins can preview; everyone else only sees published records.
    queryset = Event.objects.select_related("category", "organizer")
    if not request.user.is_authenticated or not request.user.is_staff:
        if request.user.is_authenticated and request.user.is_organizer:
            queryset = queryset.filter(Q(status=Event.Status.PUBLISHED) | Q(organizer=request.user))
        else:
            queryset = queryset.filter(status=Event.Status.PUBLISHED)
    event = get_object_or_404(queryset, pk=pk)
    return render(request, "events/detail.html", {"event": event})


@organizer_required
def organizer_events(request):
    # Administrators see all events; organizers see only their own.
    queryset = Event.objects.select_related("category").annotate(rsvp_total=Count("rsvps"))
    if not request.user.is_staff:
        queryset = queryset.filter(organizer=request.user)
    events = filtered_events(request, queryset)
    return render(request, "events/organizer_list.html", {"events": events, "categories": EventCategory.objects.all()})


@organizer_required
def event_edit(request, pk=None):
    event = get_object_or_404(Event, pk=pk) if pk else None
    if event:
        check_event_owner(request.user, event)
    form = EventForm(request.POST or None, instance=event)
    if request.method == "POST" and form.is_valid():
        try:
            event = save_event(request.user, form.cleaned_data, pk)
            messages.success(request, "Event saved. Published edits take effect immediately." if event.status == Event.Status.PUBLISHED else "Draft saved. Preview it before submitting for approval.")
            return redirect("organizer_event", pk=event.pk)
        except ValidationError as error:
            form.add_error(None, " ".join(error.messages))
    return render(request, "events/form.html", {"form": form, "event": event})


@organizer_required
def organizer_event(request, pk):
    event = get_object_or_404(Event, pk=pk)
    check_event_owner(request.user, event)
    return render(request, "events/manage.html", {"event": event})


@organizer_required
def event_action(request, pk, action):
    event = get_object_or_404(Event, pk=pk)
    check_event_owner(request.user, event)
    descriptions = {
        "submit": ("Submit for initial approval?", "An administrator will review this event before its first publication.", "Submit event"),
        "cancel": ("Cancel this event?", "Existing RSVPs will be retained. New registrations will be blocked.", "Cancel event"),
        "delete": ("Permanently delete this draft?", "Only unused drafts can be deleted. This cannot be undone.", "Delete draft"),
    }
    title, description, button = descriptions[action]
    if request.method == "POST":
        try:
            if action == "submit":
                submit_event(request.user, pk)
            elif action == "cancel":
                cancel_event(request.user, pk)
            else:
                delete_draft(request.user, pk)
            messages.success(request, "Event action completed.")
            return redirect("organizer_events")
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
            return redirect("organizer_event", pk=pk)
    return render(request, "confirm.html", {"title": title, "description": description, "button": button, "back_url": reverse("organizer_event", args=[pk])})


@administrator_required
def event_review(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            review_event(request.user, pk, form.cleaned_data["decision"], form.cleaned_data["notes"])
            messages.success(request, "Event review saved.")
            return redirect("admin_dashboard")
        except ValidationError as error:
            form.add_error(None, error)
    return render(request, "events/review.html", {"event": event, "form": form})
