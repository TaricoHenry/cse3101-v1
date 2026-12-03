"""Only current RSVP rows are stored; cancellation deletes the row."""
import uuid
from django.conf import settings
from django.db import models


class RSVP(models.Model):
    # The UUID is a public reference, never a private management credential.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="rsvps")
    attendee_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="rsvps")
    attendee_name = models.CharField(max_length=150)
    email_snapshot = models.EmailField(null=True, blank=True)
    whatsapp_e164 = models.CharField(max_length=16, null=True, blank=True)
    registration_source = models.CharField(max_length=7, choices=[("GUEST", "Guest"), ("ACCOUNT", "Account")])
    submission_key = models.UUIDField(unique=True)
    management_token_hash = models.CharField(max_length=64, blank=True)
    whatsapp_checkbox_submitted = models.BooleanField(default=False)
    whatsapp_messaging_authorized = models.BooleanField(default=False, editable=False)
    notice_version = models.CharField(max_length=30, blank=True)
    preference_recorded_at = models.DateTimeField(null=True, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-registered_at"]
        # NULL contact fields allow independent name-only guest registrations.
        constraints = [
            models.UniqueConstraint(fields=["event", "attendee_user"], name="one_account_rsvp_per_event"),
            models.UniqueConstraint(fields=["event", "email_snapshot"], name="one_email_rsvp_per_event"),
            models.UniqueConstraint(fields=["event", "whatsapp_e164"], name="one_phone_rsvp_per_event"),
        ]

    def __str__(self):
        return f"{self.attendee_name} — {self.event.title}"
