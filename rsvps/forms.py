# Zakariya Bacchus
# Summary: Conditional RSVP form that adapts its fields to match what the event collects (name-only, email, WhatsApp, or both).
# Note: When editing an existing RSVP, it keeps the fields originally captured for that booking even if the event's settings changed later.
"""One conditional form supports all allowed event contact settings."""
from django import forms
from rsvps.validation import clean_phone_num


# Single form class used for both creating a new RSVP and editing an existing one
class RSVPForm(forms.Form):
    # Full name is always required on every RSVP (guest or logged-in account)
    attendee_name = forms.CharField(label="Full name", max_length=150)
    # Email and WhatsApp start on the form by default, then __init__ deletes whichever ones aren't needed
    email_snapshot = forms.EmailField(label="Email", max_length=254)
    # Kept as CharField so clean_phone_num can accept spaces/dashes and enforce +country code
    whatsapp_e164 = forms.CharField(label="WhatsApp number", max_length=30, help_text="Include your country code, such as +5926001234.")
    # Optional update preference checkbox; defaults to checked, and never counts as real messaging consent
    
    
    
    
    
    #this was built when we were still thinking of using whatsapp. Updated label to. use whatsapp. We now use email in the ui and notifcaiton end pts

    whatsapp_checkbox_submitted = forms.BooleanField(
        label="I would like updates about this event via email. I can opt out at any time.",
        required=False, initial=True,
        help_text="We will send your RSVP confirmation via email. So please ensure you enter the coorect email",
    )
    # Hidden signed attempt key so double-clicking Submit doesn't book two seats
    submission = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, event, rsvp=None, **kwargs):
        # Let Django build all the base fields first before we trim any off
        super().__init__(*args, **kwargs)
        # New RSVPs follow the event's current toggles; edits keep whatever fields were originally saved on that RSVP
        email_enabled = event.collect_email if rsvp is None else rsvp.email_snapshot is not None
        phone_enabled = event.collect_whatsapp_number if rsvp is None else rsvp.whatsapp_e164 is not None
        # Drop email if this reservation doesn't use it
        if not email_enabled:
            del self.fields["email_snapshot"]
        # Drop both the phone input and its update-preference checkbox if WhatsApp isn't collected
        if not phone_enabled:
            del self.fields["whatsapp_e164"]
            del self.fields["whatsapp_checkbox_submitted"]
        # Edits don't need the new-registration anti-replay submission token
        if rsvp is not None:
            del self.fields["submission"]

    # Clean whitespace and lowercase the email so duplicate checks match consistently
    def clean_email_snapshot(self):
        return self.cleaned_data["email_snapshot"].strip().lower()

    # Validate and normalize the WhatsApp number into +E.164 format
    def clean_whatsapp_e164(self):
        return clean_phone_num(self.cleaned_data["whatsapp_e164"])
