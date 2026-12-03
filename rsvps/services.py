"""Seat allocation and changes share a transaction lock on their Event."""
# Hash private guest tokens and rate-limit address keys.
import hashlib
# Raise readable validation or permission errors through Django.
from django.core.exceptions import PermissionDenied, ValidationError
# Use Django's database transactions, models or migration tools.
from django.db import IntegrityError, transaction
# Build database fields, counts, filters and constraints with Django's ORM.
from django.db.models import Q
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone
# Compare secrets safely or derive a secret using Django's keyed HMAC helper.
from django.utils.crypto import constant_time_compare

# Bring in the project's Event definitions used by this file.
from events.models import Event
# Bring in the project's RSVP definitions used by this file.
from rsvps.models import RSVP
# Bring in the project's notify_registration definitions used by this file.
from rsvps.notifications import notify_registration


# Turn the raw private guest secret into a one-way hash for storage.
def token_hash(token):
    # Only a hash of the high-entropy guest capability is stored on the RSVP.
    return hashlib.sha256(token.encode()).hexdigest()


# Check account ownership or a valid private guest secret before exposing an RSVP.
def authorize_rsvp(user, rsvp, token=None):
    # Use account ownership when this RSVP is linked to a registered user.
    if rsvp.attendee_user_id:
        # Check the current login and access requirements before continuing this branch.
        if not user.is_authenticated or user.pk != rsvp.attendee_user_id:
            # Stop this request with HTTP 403 because the required permission or secret is missing.
            raise PermissionDenied("This RSVP belongs to another account.")
    # Check this alternative only when the earlier branch did not apply.
    elif not token or not constant_time_compare(rsvp.management_token_hash, token_hash(token)):
        # Stop this request with HTTP 403 because the required permission or secret is missing.
        raise PermissionDenied("A valid private management link is required.")


# Look for an existing account, collected email or collected phone match on this event.
def check_duplicates(event, data, user_id=None, exclude_id=None):
    # Matching names never count as identity evidence.
    query = Q(pk__in=[])
    # Include account identity in duplicate detection only for an account-linked RSVP.
    if user_id:
        # Also match an existing reservation belonging to this account.
        query |= Q(attendee_user_id=user_id)
    # Include email in duplicate detection only when an email was actually collected.
    if data.get("email_snapshot"):
        # Also match this collected normalized email on the same event.
        query |= Q(email_snapshot=data["email_snapshot"])
    # Include phone in duplicate detection only when a number was actually collected.
    if data.get("whatsapp_e164"):
        # Also match this collected normalized WhatsApp number on the same event.
        query |= Q(whatsapp_e164=data["whatsapp_e164"])
    # Narrow or order the database queryset before it is displayed or counted.
    existing = RSVP.objects.filter(event=event).filter(query)
    # Ignore the current RSVP while checking an edit against other registrations.
    if exclude_id:
        # Ignore this RSVP itself when checking an edit for duplicates.
        existing = existing.exclude(pk=exclude_id)
    # Check for an existing matching record before creating or changing anything.
    if existing.exists():
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("We could not create or update this registration with those details. Check My RSVPs or your saved private link.")


# Prepare preference metadata while keeping live messaging authorization false.
def preference_fields(data):
    # A checkbox preference never becomes verified live-messaging consent.
    collected = bool(data.get("whatsapp_e164"))
    # Return this prepared value to the code that called the function.
    return {
        # Record the submitted update preference without treating it as verified consent.
        "whatsapp_checkbox_submitted": collected and data.get("whatsapp_checkbox_submitted", False),
        # Keep live WhatsApp authorization false unless a separate valid consent flow exists.
        "whatsapp_messaging_authorized": False,
        # Record which update-preference notice was shown for this RSVP.
        "notice_version": "event-preference-v1" if collected else "",
        # Record when the RSVP update preference was collected.
        "preference_recorded_at": timezone.now() if collected else None,
    }


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Allocate one seat and create the RSVP inside the event's database transaction.
def create_rsvp(event_id, user, data, submission_key, guest_token):
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=event_id)
    # The signed submission key has already been checked against this browser session.
    existing = RSVP.objects.filter(submission_key=submission_key).first()
    # Reuse the earlier RSVP when this exact signed form attempt has already succeeded.
    if existing:
        # Reject a replayed submission key if it refers to a different event.
        if existing.event_id != event.pk:
            # Stop the invalid operation and report this specific explanation to its caller.
            raise ValidationError("Please open a fresh RSVP form.")
        # Verify RSVP ownership before using or changing its private details.
        authorize_rsvp(user, existing, guest_token)
        # Return this prepared value to the code that called the function.
        return existing
    # Reject new reservations when this event is not currently accepting registration.
    if not event.registration_is_open:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Registration is not open for this event.")
    # Check the current login and access requirements before continuing this branch.
    if event.registration_access == Event.Access.LOGIN and not user.is_authenticated:
        # Stop this request with HTTP 403 because the required permission or secret is missing.
        raise PermissionDenied("Please sign in before registering for this event.")
    # Recheck policy while holding the lock, in case the organizer just changed it.
    for enabled, field in [(event.collect_email, "email_snapshot"), (event.collect_whatsapp_number, "whatsapp_e164")]:
        # Reject a missing contact value when the event now requires that field.
        if enabled and not data.get(field):
            # Stop the invalid operation and report this specific explanation to its caller.
            raise ValidationError("The RSVP requirements changed. Reload this form and try again.")
        # Discard this contact value entirely when the organizer disabled its collection.
        if not enabled:
            # Discard any submitted value for a contact field disabled by the current event policy.
            data[field] = None
    # Link a signed-in account, or deliberately use NULL for a guest RSVP.
    user_id = user.pk if user.is_authenticated else None
    # Reject a conflicting account or collected contact identifier on this event.
    check_duplicates(event, data, user_id)
    # Reject or handle a capacity value that would break the current seat limit.
    if event.rsvps.count() >= event.capacity:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("This event is full. No more seats are available.")
    # Handle the expected failure below so an invalid request gets a useful response.
    try:
        # A nested savepoint lets us turn a uniqueness conflict into a friendly error.
        with transaction.atomic():
            # Create this database row using the values prepared below.
            rsvp = RSVP.objects.create(
                # Link this RSVP to its event and protect the referenced event from deletion.
                event=event, attendee_user_id=user_id, attendee_name=data["attendee_name"],
                # Store the email collected for this RSVP; NULL allows events that do not collect it.
                email_snapshot=data.get("email_snapshot") or None,
                # Store the collected international phone number, or NULL when not collected.
                whatsapp_e164=data.get("whatsapp_e164") or None,
                # Record whether the reservation came from a guest or a signed-in account.
                registration_source="ACCOUNT" if user_id else "GUEST",
                # Identify one form attempt so repeating that attempt does not reserve another seat.
                submission_key=submission_key,
                # Store only the hash of the private guest-management secret.
                management_token_hash="" if user_id else token_hash(guest_token),
                # Add the submitted preference metadata while keeping verified messaging consent false.
                **preference_fields(data),
            )
    # Turn a database uniqueness conflict into a readable RSVP form error.
    except IntegrityError:
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("This registration could not be saved. Check your existing RSVP before trying again.")
    # A failed optional hook must never roll back an already confirmed reservation.
    transaction.on_commit(lambda: notify_registration(rsvp.pk), robust=True)
    # Return the existing or newly saved RSVP to the calling view.
    return rsvp


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Update an authorized RSVP without changing its original captured field set.
def update_rsvp(user, rsvp_id, data, token=None):
    # Read the RSVP's event ID before locking that event for a change.
    original = RSVP.objects.get(pk=rsvp_id)
    # Lock and load this database record until the surrounding transaction ends.
    event = Event.objects.select_for_update().get(pk=original.event_id)
    # Lock and load this database record until the surrounding transaction ends.
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    # Verify RSVP ownership before using or changing its private details.
    authorize_rsvp(user, rsvp, token)
    # Reject a conflicting account or collected contact identifier on this event.
    check_duplicates(event, data, rsvp.attendee_user_id, exclude_id=rsvp.pk)
    # Update only this reservation's attendee name snapshot or preference.
    rsvp.attendee_name = data["attendee_name"]
    # Preserve the registration-time set of collected fields, not today's settings.
    if rsvp.email_snapshot is not None:
        # Update only this reservation's email snapshot snapshot or preference.
        rsvp.email_snapshot = data["email_snapshot"]
    # Update a phone snapshot only when the original RSVP collected a number.
    if rsvp.whatsapp_e164 is not None:
        # Update only this reservation's whatsapp e164 snapshot or preference.
        rsvp.whatsapp_e164 = data["whatsapp_e164"]
    # Handle each (field, value) from this explicit set of demo records or source files.
    for field, value in preference_fields(data).items():
        # Assign this explicitly validated field name and value to the authorized object.
        setattr(rsvp, field, value)
    # Save the authorized RSVP changes without creating another reservation.
    rsvp.save()
    # Return the existing or newly saved RSVP to the calling view.
    return rsvp


# Wrap this function in a database transaction so its lock lasts until commit or rollback.
@transaction.atomic
# Delete an authorized RSVP and release its seat inside the event transaction.
def delete_rsvp(user, rsvp_id, token=None):
    # Read the RSVP's event ID before locking that event for a change.
    original = RSVP.objects.get(pk=rsvp_id)
    # Lock and load this database record until the surrounding transaction ends.
    Event.objects.select_for_update().get(pk=original.event_id)
    # Lock and load this database record until the surrounding transaction ends.
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    # Verify RSVP ownership before using or changing its private details.
    authorize_rsvp(user, rsvp, token)
    # Deleting this row immediately frees its seat; there is no cancellation history.
    rsvp.delete()
