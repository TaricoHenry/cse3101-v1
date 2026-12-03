"""One conditional form supports all allowed event contact settings."""
from django import forms
from rsvps.validation import normalize_phone


class RSVPForm(forms.Form):
    attendee_name = forms.CharField(label="Full name", max_length=150)
    email_snapshot = forms.EmailField(label="Email", max_length=254)
    whatsapp_e164 = forms.CharField(label="WhatsApp number", max_length=30, help_text="Include your country code, such as +5926001234.")
    whatsapp_checkbox_submitted = forms.BooleanField(
        label="I would like updates about this event via WhatsApp. I can opt out at any time.",
        required=False, initial=True,
        help_text="Preference only. Live WhatsApp messaging is currently disabled.",
    )
    submission = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, event, rsvp=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Existing RSVPs retain their original field set after event-policy changes.
        email_enabled = event.collect_email if rsvp is None else rsvp.email_snapshot is not None
        phone_enabled = event.collect_whatsapp_number if rsvp is None else rsvp.whatsapp_e164 is not None
        if not email_enabled:
            del self.fields["email_snapshot"]
        if not phone_enabled:
            del self.fields["whatsapp_e164"]
            del self.fields["whatsapp_checkbox_submitted"]
        if rsvp is not None:
            del self.fields["submission"]

    def clean_email_snapshot(self):
        return self.cleaned_data["email_snapshot"].strip().lower()

    def clean_whatsapp_e164(self):
        return normalize_phone(self.cleaned_data["whatsapp_e164"])
