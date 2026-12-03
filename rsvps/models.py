"""Only current RSVP rows are stored; cancellation deletes the row."""
# Generate or read UUID references for RSVP records and form attempts.
import uuid
# Read the shared Django settings, including the selected user model.
from django.conf import settings
# Use Django model classes to describe tables and relationships in Python.
from django.db import models


# Store one current reservation, with optional account and contact details.
class RSVP(models.Model):
    # The UUID is a public reference, never a private management credential.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Link this RSVP to its event and protect the referenced event from deletion.
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT, related_name="rsvps")
    # Link an account RSVP to its user; NULL deliberately allows guest RSVPs.
    attendee_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="rsvps")
    # Always capture a name for this reservation, including guest bookings.
    attendee_name = models.CharField(max_length=150)
    # Store the email collected for this RSVP; NULL allows events that do not collect it.
    email_snapshot = models.EmailField(null=True, blank=True)
    # Store the collected international phone number, or NULL when not collected.
    whatsapp_e164 = models.CharField(max_length=16, null=True, blank=True)
    # Record whether the reservation came from a guest or a signed-in account.
    registration_source = models.CharField(max_length=7, choices=[("GUEST", "Guest"), ("ACCOUNT", "Account")])
    # Identify one form attempt so repeating that attempt does not reserve another seat.
    submission_key = models.UUIDField(unique=True)
    # Store only the hash of the private guest-management secret.
    management_token_hash = models.CharField(max_length=64, blank=True)
    # Record the submitted update preference without treating it as verified consent.
    whatsapp_checkbox_submitted = models.BooleanField(default=False)
    # Keep live WhatsApp authorization false unless a separate valid consent flow exists.
    whatsapp_messaging_authorized = models.BooleanField(default=False, editable=False)
    # Record which update-preference notice was shown for this RSVP.
    notice_version = models.CharField(max_length=30, blank=True)
    # Record when the RSVP update preference was collected.
    preference_recorded_at = models.DateTimeField(null=True, blank=True)
    # Set the timestamp when this RSVP is first created.
    registered_at = models.DateTimeField(auto_now_add=True)
    # Refresh this timestamp whenever the row is saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Group the options Django reads for this model or form.
    class Meta:
        # Choose the default order in which Django returns these records.
        ordering = ["-registered_at"]
        # NULL contact fields allow independent name-only guest registrations.
        constraints = [
            # Prevent one non-null account from having two stored RSVPs for the same event.
            models.UniqueConstraint(fields=["event", "attendee_user"], name="one_account_rsvp_per_event"),
            # Prevent two stored RSVPs with the same collected email on the same event.
            models.UniqueConstraint(fields=["event", "email_snapshot"], name="one_email_rsvp_per_event"),
            # Prevent two stored RSVPs with the same collected phone on the same event.
            models.UniqueConstraint(fields=["event", "whatsapp_e164"], name="one_phone_rsvp_per_event"),
        ]

    # Give Django a short readable label for this object.
    def __str__(self):
        # Show a readable name/event label when Django displays this RSVP object.
        return f"{self.attendee_name} — {self.event.title}"
