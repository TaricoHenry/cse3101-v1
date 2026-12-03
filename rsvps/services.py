"""Seat allocation and changes share a transaction lock on their Event."""
import hashlib
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from events.models import Event
from rsvps.models import RSVP
from rsvps.notifications import notify_registration


def token_hash(token):
    # Only a hash of the high-entropy guest capability is stored on the RSVP.
    return hashlib.sha256(token.encode()).hexdigest()


def authorize_rsvp(user, rsvp, token=None):
    if rsvp.attendee_user_id:
        if not user.is_authenticated or user.pk != rsvp.attendee_user_id:
            raise PermissionDenied("This RSVP belongs to another account.")
    elif not token or not constant_time_compare(rsvp.management_token_hash, token_hash(token)):
        raise PermissionDenied("A valid private management link is required.")


def check_duplicates(event, data, user_id=None, exclude_id=None):
    # Matching names never count as identity evidence.
    query = Q(pk__in=[])
    if user_id:
        query |= Q(attendee_user_id=user_id)
    if data.get("email_snapshot"):
        query |= Q(email_snapshot=data["email_snapshot"])
    if data.get("whatsapp_e164"):
        query |= Q(whatsapp_e164=data["whatsapp_e164"])
    existing = RSVP.objects.filter(event=event).filter(query)
    if exclude_id:
        existing = existing.exclude(pk=exclude_id)
    if existing.exists():
        raise ValidationError("We could not create or update this registration with those details. Check My RSVPs or your saved private link.")


def preference_fields(data):
    # A checkbox preference never becomes verified live-messaging consent.
    collected = bool(data.get("whatsapp_e164"))
    return {
        "whatsapp_checkbox_submitted": collected and data.get("whatsapp_checkbox_submitted", False),
        "whatsapp_messaging_authorized": False,
        "notice_version": "event-preference-v1" if collected else "",
        "preference_recorded_at": timezone.now() if collected else None,
    }


@transaction.atomic
def create_rsvp(event_id, user, data, submission_key, guest_token):
    event = Event.objects.select_for_update().get(pk=event_id)
    # The signed submission key has already been checked against this browser session.
    existing = RSVP.objects.filter(submission_key=submission_key).first()
    if existing:
        if existing.event_id != event.pk:
            raise ValidationError("Please open a fresh RSVP form.")
        authorize_rsvp(user, existing, guest_token)
        return existing
    if not event.registration_is_open:
        raise ValidationError("Registration is not open for this event.")
    if event.registration_access == Event.Access.LOGIN and not user.is_authenticated:
        raise PermissionDenied("Please sign in before registering for this event.")
    # Recheck policy while holding the lock, in case the organizer just changed it.
    for enabled, field in [(event.collect_email, "email_snapshot"), (event.collect_whatsapp_number, "whatsapp_e164")]:
        if enabled and not data.get(field):
            raise ValidationError("The RSVP requirements changed. Reload this form and try again.")
        if not enabled:
            data[field] = None
    user_id = user.pk if user.is_authenticated else None
    check_duplicates(event, data, user_id)
    if event.rsvps.count() >= event.capacity:
        raise ValidationError("This event is full. No more seats are available.")
    try:
        # A nested savepoint lets us turn a uniqueness conflict into a friendly error.
        with transaction.atomic():
            rsvp = RSVP.objects.create(
                event=event, attendee_user_id=user_id, attendee_name=data["attendee_name"],
                email_snapshot=data.get("email_snapshot") or None,
                whatsapp_e164=data.get("whatsapp_e164") or None,
                registration_source="ACCOUNT" if user_id else "GUEST",
                submission_key=submission_key,
                management_token_hash="" if user_id else token_hash(guest_token),
                **preference_fields(data),
            )
    except IntegrityError:
        raise ValidationError("This registration could not be saved. Check your existing RSVP before trying again.")
    # A failed optional hook must never roll back an already confirmed reservation.
    transaction.on_commit(lambda: notify_registration(rsvp.pk), robust=True)
    return rsvp


@transaction.atomic
def update_rsvp(user, rsvp_id, data, token=None):
    original = RSVP.objects.get(pk=rsvp_id)
    event = Event.objects.select_for_update().get(pk=original.event_id)
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    authorize_rsvp(user, rsvp, token)
    check_duplicates(event, data, rsvp.attendee_user_id, exclude_id=rsvp.pk)
    rsvp.attendee_name = data["attendee_name"]
    # Preserve the registration-time set of collected fields, not today's settings.
    if rsvp.email_snapshot is not None:
        rsvp.email_snapshot = data["email_snapshot"]
    if rsvp.whatsapp_e164 is not None:
        rsvp.whatsapp_e164 = data["whatsapp_e164"]
    for field, value in preference_fields(data).items():
        setattr(rsvp, field, value)
    rsvp.save()
    return rsvp


@transaction.atomic
def delete_rsvp(user, rsvp_id, token=None):
    original = RSVP.objects.get(pk=rsvp_id)
    Event.objects.select_for_update().get(pk=original.event_id)
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    authorize_rsvp(user, rsvp, token)
    # Deleting this row immediately frees its seat; there is no cancellation history.
    rsvp.delete()
