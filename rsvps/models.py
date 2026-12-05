# Zakariya Bacchus
# Summary: Defines the RSVP database model for both guest and signed-in bookings.
# Note: Uses a UUID primary key (for QR/reference only), stores only a SHA-256 hash of guest management tokens, and hard-deletes rows on cancellation.
"""Only current RSVP rows are stored; cancellation deletes the row."""
import uuid
from django.conf import settings
from django.db import models


# Main reservation table storing active bookings only
class RSVP(models.Model):
    # Random UUID acts as the public RSVP reference (encoded in QR); it does not grant edit/delete access by itself
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # PROTECT stops an event from being deleted while RSVPs are still attached
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="rsvps")
    # Linked to a User for account bookings, or left NULL for guest bookings
    attendee_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="rsvps")
    # Always stored even for name-only guest events; matching names are allowed and don't collide
    attendee_name = models.CharField(max_length=150)
    # Snapshots stored only if collected at registration time (NULL means not collected)
    email_snapshot = models.EmailField(null=True, blank=True)
    whatsapp_e164 = models.CharField(max_length=16, null=True, blank=True)
    # Tracks whether the booking came from a guest or a signed-in user
    registration_source = models.CharField(max_length=7, choices=[("GUEST", "Guest"), ("ACCOUNT", "Account")])
    # Unique per form attempt so refreshing/retrying the same submit doesn't allocate an extra seat
    submission_key = models.UUIDField(unique=True)
    # SHA-256 hash of the guest's secret link token (blank for account-owned RSVPs)
    management_token_hash = models.CharField(max_length=64, blank=True)
    # Records the WhatsApp preference checkbox, while keeping actual messaging authorization locked to False
    whatsapp_checkbox_submitted = models.BooleanField(default=False)
    whatsapp_messaging_authorized = models.BooleanField(default=False, editable=False)
    # Version label and timestamp for when the update preference notice was recorded
    notice_version = models.CharField(max_length=30, blank=True)
    preference_recorded_at = models.DateTimeField(null=True, blank=True)
    # Automatic created/updated timestamps
    registered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Show newest reservations first by default
        ordering = ["-registered_at"]
        # Database-level uniqueness checks; NULL emails/phones are ignored by SQL so name-only guests can share names freely
        constraints = [
            models.UniqueConstraint(fields=["event", "attendee_user"], name="one_account_rsvp_per_event"),
            models.UniqueConstraint(fields=["event", "email_snapshot"], name="one_email_rsvp_per_event"),
            models.UniqueConstraint(fields=["event", "whatsapp_e164"], name="one_phone_rsvp_per_event"),
        ]

    # Readable label for Django admin or shell inspection
    def __str__(self):
        return f"{self.attendee_name} — {self.event.title}"
