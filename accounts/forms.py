"""Plain Django forms handle validation before anything is saved."""
# Use Django's form fields and validation support.
from django import forms
# Reuse Django's account and password validation.
from django.contrib.auth.forms import UserCreationForm

# Bring in the project's OrganizerRequest, User definitions used by this file.
from accounts.models import OrganizerRequest, User
# Bring in the project's normalize_phone definitions used by this file.
from rsvps.validation import normalize_phone


# Reuse Django's password validation for public account registration.
class SignUpForm(UserCreationForm):
    # This form creates an account; a guest RSVP never uses it.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = User
        # List the permitted form fields or columns explicitly.
        fields = ["first_name", "last_name", "email", "phone"]

    # Initialize the inherited object before applying this class's form or request settings.
    def __init__(self, *args, **kwargs):
        # Let Django initialize the inherited form fields before customizing them.
        super().__init__(*args, **kwargs)
        # Make this field mandatory when Django validates the form.
        self.fields["first_name"].required = True
        # Make this field mandatory when Django validates the form.
        self.fields["last_name"].required = True
        # Make this field mandatory when Django validates the form.
        self.fields["phone"].required = True
        # Explain the expected input beside this field.
        self.fields["phone"].help_text = "Include your country code, for example +5926001234."

    # Normalize the email and check that another account does not already use it.
    def clean_email(self):
        # Trim spaces and lowercase this submitted email before checking account uniqueness.
        email = self.cleaned_data["email"].strip().lower()
        # Check for an existing matching record before creating or changing anything.
        if User.objects.filter(email=email).exists():
            # Stop the invalid operation and report this specific explanation to its caller.
            raise forms.ValidationError("An account already uses this email address.")
        # Return the normalized email after its uniqueness check.
        return email

    # Validate and normalize the account's international phone number.
    def clean_phone(self):
        # Return the validated international phone number after removing visual separators.
        return normalize_phone(self.cleaned_data["phone"])


# Limit profile editing to the user's name and phone.
class ProfileForm(forms.ModelForm):
    # Changing email/password is kept out of this simple profile form.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = User
        # List the permitted form fields or columns explicitly.
        fields = ["first_name", "last_name", "phone"]

    # Initialize the inherited object before applying this class's form or request settings.
    def __init__(self, *args, **kwargs):
        # Let Django initialize the inherited form fields before customizing them.
        super().__init__(*args, **kwargs)
        # Apply the same field setup to each item in this explicit list.
        for field in self.fields.values():
            # Require each listed profile field when Django validates the submitted form.
            field.required = True

    # Validate and normalize the account's international phone number.
    def clean_phone(self):
        # Return the validated international phone number after removing visual separators.
        return normalize_phone(self.cleaned_data["phone"])


# Expose only the reason when someone requests organizer access.
class OrganizerRequestForm(forms.ModelForm):
    # Group the options Django reads for this model or form.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = OrganizerRequest
        # List the permitted form fields or columns explicitly.
        fields = ["reason"]
        # Choose which HTML controls Django uses to display these form fields.
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}


# Collect an approve/reject decision and an optional explanation.
class ReviewForm(forms.Form):
    # Both organizer-access and initial-event reviews need a clear decision.
    decision = forms.ChoiceField(choices=[("approve", "Approve"), ("reject", "Reject")])
    # Collect short review notes; clean() makes an explanation mandatory for rejection.
    notes = forms.CharField(required=False, max_length=1500, widget=forms.Textarea(attrs={"rows": 3}))

    # Validate these related fields together and report errors through Django.
    def clean(self):
        # Start from the values already cleaned by the parent Django form.
        data = super().clean()
        # Require an explanation when the administrator chooses rejection.
        if data.get("decision") == "reject" and not data.get("notes"):
            # Attach this explanation to the form so the visitor can correct the submission.
            self.add_error("notes", "Explain the reason for rejection.")
        # Return the cleaned form values for later validation and saving.
        return data
