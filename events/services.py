"""All event writes lock the same event row used for allocating seats."""
# Raise readable validation or permission errors through Django.
from django.core.exceptions import PermissionDenied, ValidationError
# Use Django transactions to keep related database checks and writes together.
from django.db import transaction
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone

# Bring in the project's Event definitions used by this file.
from events.models import Event


# Require event ownership unless the acting user is an administrator.
def check_event_owner(user, event):
    # Staff may moderate; ordinary organizers must own the event.
    if not user.is_staff and event.organizer_id != user.pk:
        # Stop this request with HTTP 403 because the required permission or secret is missing.
        raise PermissionDenied("You can only manage your own events.")


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Save permitted event edits while checking capacity under a database lock.
def save_event(user, cleaned_data, event_id=None):
    # Distinguish an existing event edit from creation of a new draft.
    if event_id:
        # Lock and load this database record until the surrounding transaction ends.
        event = Event.objects.select_for_update().get(pk=event_id)
        # Verify that the acting user is permitted to manage this event.
        check_event_owner(user, event)
        # Check that this record is in the correct workflow state for the requested action.
        if event.status in [Event.Status.PENDING, Event.Status.CANCELLED]:
            # Stop the invalid operation and report this specific explanation to its caller.
            raise ValidationError("Pending or cancelled events cannot be edited.")
    # Use this alternative when the preceding condition did not apply.
    else:
        # Keep the selected event while preserving its owner and approval state.
        event = Event(organizer=user)
    # Only fields from the validated organizer form are copied here.
    for field, value in cleaned_data.items():
        # Assign this explicitly validated field name and value to the authorized object.
        setattr(event, field, value)
    # Run model validation before any event change reaches the database.
    event.full_clean()
    # Reject or handle a capacity value that would break the current seat limit.
    if event.pk and event.capacity < event.rsvps.count():
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Capacity cannot be lower than the existing RSVP count.")
    # Write the validated event and keep its unrelated fields intact.
    event.save()
    # Return the validated event to the view that called this service.
    return event


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Move an owned draft or rejected event into the initial review queue.
def submit_event(user, event_id):
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=event_id)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(user, event)
    # Check that this record is in the correct workflow state for the requested action.
    if event.status not in [Event.Status.DRAFT, Event.Status.REJECTED]:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Only a draft or rejected event can be submitted.")
    # Check the event date ordering or whether its start time has already passed.
    if event.starts_at <= timezone.now():
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Choose a future event start time before submitting.")
    # Run model validation before any event change reaches the database.
    event.full_clean()
    # Set the event's status using the already-validated operation.
    event.status = Event.Status.PENDING
    # Set the event's review notes using the already-validated operation.
    event.review_notes = ""
    # Write the validated event and keep its unrelated fields intact.
    event.save()


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Record an administrator's initial publication decision.
def review_event(user, event_id, decision, notes):
    # Check administrator access before exposing or changing protected data.
    if not user.is_staff:
        # Stop this request with HTTP 403 because the required permission or secret is missing.
        raise PermissionDenied
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=event_id)
    # Check that this record is in the correct workflow state for the requested action.
    if event.status != Event.Status.PENDING:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("This event is no longer awaiting review.")
    # Check the event date ordering or whether its start time has already passed.
    if decision == "approve" and event.starts_at <= timezone.now():
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("An event that has already started cannot be published.")
    # Set the event's status using the already-validated operation.
    event.status = Event.Status.PUBLISHED if decision == "approve" else Event.Status.REJECTED
    # Set the event's initial reviewer using the already-validated operation.
    event.initial_reviewer = user
    # Set the event's initial reviewed at using the already-validated operation.
    event.initial_reviewed_at = timezone.now()
    # Set the event's review notes using the already-validated operation.
    event.review_notes = notes
    # Write the validated event and keep its unrelated fields intact.
    event.save()


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Cancel a published event without removing its stored RSVP records.
def cancel_event(user, event_id):
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=event_id)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(user, event)
    # Check that this record is in the correct workflow state for the requested action.
    if event.status != Event.Status.PUBLISHED:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Only a published event can be cancelled.")
    # Registrations are preserved, so registrants can still see what happened.
    event.status = Event.Status.CANCELLED
    # Write the validated event and keep its unrelated fields intact.
    event.save()


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Permanently remove only an owned draft with no reservations.
def delete_draft(user, event_id):
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=event_id)
    # Verify that the acting user is permitted to manage this event.
    check_event_owner(user, event)
    # Check dependent registrations before deciding whether deletion is safe.
    if event.status != Event.Status.DRAFT or event.rsvps.exists():
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Only an unused draft can be permanently deleted.")
    # Permanently delete this unused draft after the earlier safety checks.
    event.delete()
