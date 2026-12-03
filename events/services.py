"""All event writes lock the same event row used for allocating seats."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from events.models import Event


def check_event_owner(user, event):
    # Staff may moderate; ordinary organizers must own the event.
    if not user.is_staff and event.organizer_id != user.pk:
        raise PermissionDenied("You can only manage your own events.")


@transaction.atomic
def save_event(user, cleaned_data, event_id=None):
    if event_id:
        event = Event.objects.select_for_update().get(pk=event_id)
        check_event_owner(user, event)
        if event.status in [Event.Status.PENDING, Event.Status.CANCELLED]:
            raise ValidationError("Pending or cancelled events cannot be edited.")
    else:
        event = Event(organizer=user)
    # Only fields from the validated organizer form are copied here.
    for field, value in cleaned_data.items():
        setattr(event, field, value)
    event.full_clean()
    if event.pk and event.capacity < event.rsvps.count():
        raise ValidationError("Capacity cannot be lower than the existing RSVP count.")
    event.save()
    return event


@transaction.atomic
def submit_event(user, event_id):
    event = Event.objects.select_for_update().get(pk=event_id)
    check_event_owner(user, event)
    if event.status not in [Event.Status.DRAFT, Event.Status.REJECTED]:
        raise ValidationError("Only a draft or rejected event can be submitted.")
    if event.starts_at <= timezone.now():
        raise ValidationError("Choose a future event start time before submitting.")
    event.full_clean()
    event.status = Event.Status.PENDING
    event.review_notes = ""
    event.save()


@transaction.atomic
def review_event(user, event_id, decision, notes):
    if not user.is_staff:
        raise PermissionDenied
    event = Event.objects.select_for_update().get(pk=event_id)
    if event.status != Event.Status.PENDING:
        raise ValidationError("This event is no longer awaiting review.")
    if decision == "approve" and event.starts_at <= timezone.now():
        raise ValidationError("An event that has already started cannot be published.")
    event.status = Event.Status.PUBLISHED if decision == "approve" else Event.Status.REJECTED
    event.initial_reviewer = user
    event.initial_reviewed_at = timezone.now()
    event.review_notes = notes
    event.save()


@transaction.atomic
def cancel_event(user, event_id):
    event = Event.objects.select_for_update().get(pk=event_id)
    check_event_owner(user, event)
    if event.status != Event.Status.PUBLISHED:
        raise ValidationError("Only a published event can be cancelled.")
    # Registrations are preserved, so registrants can still see what happened.
    event.status = Event.Status.CANCELLED
    event.save()


@transaction.atomic
def delete_draft(user, event_id):
    event = Event.objects.select_for_update().get(pk=event_id)
    check_event_owner(user, event)
    if event.status != Event.Status.DRAFT or event.rsvps.exists():
        raise ValidationError("Only an unused draft can be permanently deleted.")
    event.delete()
