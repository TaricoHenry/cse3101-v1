# Zakariya Bacchus
# Summary: Transactional RSVP business logic for booking, updating, deleting, duplicate checking, and verifying guest/account ownership.
# Note: Every capacity-changing function locks the Event row with select_for_update() inside @transaction.atomic to prevent overbooking under concurrency.
"""Seat allocation and changes share a transaction lock on their Event."""
import hashlib
# Join the browser's site address to the existing reservation-management route.
from urllib.parse import urljoin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
# Build management paths from Django's named routes rather than hardcoding them.
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from events.models import Event
from rsvps.models import RSVP
from rsvps.notifications import send_rsvp_hook


# Hash the raw guest management token with SHA-256 before storing or comparing it
def hash_guest_tok(token):
    return hashlib.sha256(token.encode()).hexdigest()


# Verify that the caller owns this RSVP (either logged in as the linked user, or holding the matching guest secret)
def check_rsvp_auth(user, rsvp, token=None):
    # Account-linked RSVPs require that exact user to be signed in
    if rsvp.attendee_user_id:
        if not user.is_authenticated or user.pk != rsvp.attendee_user_id:
            raise PermissionDenied("This RSVP belongs to another account.")
    # Guest RSVPs compare the hashed token in constant time to avoid timing leaks
    elif not token or not constant_time_compare(rsvp.management_token_hash, hash_guest_tok(token)):
        raise PermissionDenied("A valid private management link is required.")


# Check if another RSVP on the same event already uses this account, collected email, or collected phone
def find_dup_rsvps(event, data, user_id=None, exclude_id=None):
    # Start with an empty match; matching names by themselves are never treated as duplicates
    query = Q(pk__in=[])
    if user_id:
        query |= Q(attendee_user_id=user_id)
    if data.get("email_snapshot"):
        query |= Q(email_snapshot=data["email_snapshot"])
    if data.get("whatsapp_e164"):
        query |= Q(whatsapp_e164=data["whatsapp_e164"])
    existing = RSVP.objects.filter(event=event).filter(query)
    # When editing an existing RSVP, exclude itself so saving unchanged details doesn't self-conflict
    if exclude_id:
        existing = existing.exclude(pk=exclude_id)
    if existing.exists():
        # Neutral error wording so we don't leak whether an email or phone is already registered
        raise ValidationError("We could not create or update this registration with those details. Check My RSVPs or your saved private link.")


# Build the WhatsApp preference metadata fields while keeping live messaging authorization False
def get_pref_fields(data):
    collected = bool(data.get("whatsapp_e164"))
    return {
        "whatsapp_checkbox_submitted": collected and data.get("whatsapp_checkbox_submitted", False),
        # Checkbox preference never turns into verified live-messaging consent
        "whatsapp_messaging_authorized": False,
        "notice_version": "event-preference-v1" if collected else "",
        "preference_recorded_at": timezone.now() if collected else None,
    }


# Lock the Event row, recheck policy/duplicates/capacity, and create the RSVP atomically
@transaction.atomic
def save_new_rsvp(event_id, user, data, submission_key, guest_token, site_url=""):
    # Row-level lock on the Event ensures two simultaneous requests for the last seat queue up cleanly
    event = Event.objects.select_for_update().get(pk=event_id)
    # If this exact form attempt already succeeded (e.g. double-submit/refresh), return that existing RSVP instead of booking twice
    existing = RSVP.objects.filter(submission_key=submission_key).first()
    if existing:
        if existing.event_id != event.pk:
            raise ValidationError("Please open a fresh RSVP form.")
        check_rsvp_auth(user, existing, guest_token)
        return existing
    # Make sure the event is still published and inside its registration time window
    if not event.registration_is_open:
        raise ValidationError("Registration is not open for this event.")
    # Enforce login-required events on the server even if someone POSTs directly
    if event.registration_access == Event.Access.LOGIN and not user.is_authenticated:
        raise PermissionDenied("Please sign in before registering for this event.")
    # Recheck contact-collection toggles while holding the lock in case the organizer just edited them
    for enabled, field in [(event.collect_email, "email_snapshot"), (event.collect_whatsapp_number, "whatsapp_e164")]:
        if enabled and not data.get(field):
            raise ValidationError("The RSVP requirements changed. Reload this form and try again.")
        if not enabled:
            # Drop any extra contact value if that field is turned off
            data[field] = None
    # Link the logged-in user ID, or keep NULL for guest registrations
    user_id = user.pk if user.is_authenticated else None
    find_dup_rsvps(event, data, user_id)
    # Check remaining capacity under the lock
    if event.rsvps.count() >= event.capacity:
        raise ValidationError("This event is full. No more seats are available.")
    try:
        # Nested savepoint lets us catch a DB unique constraint error cleanly without breaking the outer transaction
        with transaction.atomic():
            rsvp = RSVP.objects.create(
                event=event, attendee_user_id=user_id, attendee_name=data["attendee_name"],
                email_snapshot=data.get("email_snapshot") or None,
                whatsapp_e164=data.get("whatsapp_e164") or None,
                registration_source="ACCOUNT" if user_id else "GUEST",
                submission_key=submission_key,
                management_token_hash="" if user_id else hash_guest_tok(guest_token),
                **get_pref_fields(data),
            )
    except IntegrityError:
        raise ValidationError("This registration could not be saved. Check your existing RSVP before trying again.")
    # Account links require sign-in; guest links use the same separate secret as the confirmation page.
    if user_id:
        # The UUID alone never grants access to another account's booking.
        management_path = reverse("rsvp_detail", args=[rsvp.pk])
    else:
        # Keep the raw secret only in this temporary URL, never in another database field.
        management_path = reverse("guest_detail", args=[rsvp.pk, guest_token])
    # Use the browser's validated site address, including its scheme and port.
    management_url = urljoin(site_url, management_path) if site_url else ""
    # Send only after commit; the private link goes to this RSVP's email and is never logged.
    transaction.on_commit(lambda: send_rsvp_hook(rsvp.pk, management_url), robust=True)
    return rsvp


# Lock Event + RSVP, verify ownership, and update only the fields originally collected for this booking
@transaction.atomic
def edit_rsvp_info(user, rsvp_id, data, token=None):
    original = RSVP.objects.get(pk=rsvp_id)
    # Lock in consistent Event -> RSVP order to avoid deadlocks with create/delete
    event = Event.objects.select_for_update().get(pk=original.event_id)
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    check_rsvp_auth(user, rsvp, token)
    find_dup_rsvps(event, data, rsvp.attendee_user_id, exclude_id=rsvp.pk)
    rsvp.attendee_name = data["attendee_name"]
    # Keep the original field set from registration time rather than today's event toggles
    if rsvp.email_snapshot is not None:
        rsvp.email_snapshot = data["email_snapshot"]
    if rsvp.whatsapp_e164 is not None:
        rsvp.whatsapp_e164 = data["whatsapp_e164"]
    for field, value in get_pref_fields(data).items():
        setattr(rsvp, field, value)
    rsvp.save()
    return rsvp


# Lock Event + RSVP, verify ownership, and permanently delete the row to free its seat
@transaction.atomic
def del_rsvp_booking(user, rsvp_id, token=None):
    original = RSVP.objects.get(pk=rsvp_id)
    Event.objects.select_for_update().get(pk=original.event_id)
    rsvp = RSVP.objects.select_for_update().get(pk=rsvp_id)
    check_rsvp_auth(user, rsvp, token)
    # Hard delete frees the seat immediately; no cancellation log is kept
    rsvp.delete()
