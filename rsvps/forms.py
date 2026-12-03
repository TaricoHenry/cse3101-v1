"""One conditional form supports all allowed event contact settings."""
# Use Django's form fields and validation support.
from django import forms
# Bring in the project's normalize_phone definitions used by this file.
from rsvps.validation import normalize_phone


# Display only the contact fields required by the relevant RSVP policy.
class RSVPForm(forms.Form):
    # Always capture a name for this reservation, including guest bookings.
    attendee_name = forms.CharField(label="Full name", max_length=150)
    # Validate this email input when the event enables it; __init__ removes it otherwise.
    email_snapshot = forms.EmailField(label="Email", max_length=254)
    # Accept the international number as text before clean_whatsapp_e164 validates its format.
    whatsapp_e164 = forms.CharField(label="WhatsApp number", max_length=30, help_text="Include your country code, such as +5926001234.")
    # Record the submitted update preference without treating it as verified consent.
    whatsapp_checkbox_submitted = forms.BooleanField(
        # Explain the optional event-update preference beside its checkbox.
        label="I would like updates about this event via WhatsApp. I can opt out at any time.",
        # Start this preference checked, but allow an unchecked value without blocking registration.
        required=False, initial=True,
        # Make clear that this checkbox does not activate real WhatsApp messages.
        help_text="Preference only. Live WhatsApp messaging is currently disabled.",
    )
    # Carry the signed form-attempt key in a hidden input; the view verifies its signature.
    submission = forms.CharField(widget=forms.HiddenInput, required=False)

    # Initialize the inherited object before applying this class's form or request settings.
    def __init__(self, *args, event, rsvp=None, **kwargs):
        # Let Django initialize the inherited form fields before customizing them.
        super().__init__(*args, **kwargs)
        # Existing RSVPs retain their original field set after event-policy changes.
        email_enabled = event.collect_email if rsvp is None else rsvp.email_snapshot is not None
        # Use the original RSVP's captured phone field when editing an older reservation.
        phone_enabled = event.collect_whatsapp_number if rsvp is None else rsvp.whatsapp_e164 is not None
        # Remove the email field when it was not enabled for this reservation.
        if not email_enabled:
            # Remove the email input completely when this RSVP does not collect email.
            del self.fields["email_snapshot"]
        # Remove the number and update-preference fields when phone collection is disabled.
        if not phone_enabled:
            # Remove the WhatsApp input completely when this RSVP does not collect a number.
            del self.fields["whatsapp_e164"]
            # Remove the update checkbox when no WhatsApp number is collected.
            del self.fields["whatsapp_checkbox_submitted"]
        # Use editing rules for an existing reservation rather than creating a new booking.
        if rsvp is not None:
            # Existing RSVP edits do not need a new-registration submission key.
            del self.fields["submission"]

    # Normalize the email collected specifically for this RSVP.
    def clean_email_snapshot(self):
        # Return a lowercase email snapshot with surrounding spaces removed.
        return self.cleaned_data["email_snapshot"].strip().lower()

    # Validate and normalize the WhatsApp number collected by this form.
    def clean_whatsapp_e164(self):
        # Return this RSVP's validated, normalized WhatsApp number.
        return normalize_phone(self.cleaned_data["whatsapp_e164"])
