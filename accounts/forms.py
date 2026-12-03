"""Plain Django forms handle validation before anything is saved."""
from django import forms
from django.contrib.auth.forms import UserCreationForm

from accounts.models import OrganizerRequest, User
from rsvps.validation import normalize_phone


class SignUpForm(UserCreationForm):
    # This form creates an account; a guest RSVP never uses it.
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["phone"].required = True
        self.fields["phone"].help_text = "Include your country code, for example +5926001234."

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email

    def clean_phone(self):
        return normalize_phone(self.cleaned_data["phone"])


class ProfileForm(forms.ModelForm):
    # Changing email/password is kept out of this simple profile form.
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = True

    def clean_phone(self):
        return normalize_phone(self.cleaned_data["phone"])


class OrganizerRequestForm(forms.ModelForm):
    class Meta:
        model = OrganizerRequest
        fields = ["reason"]
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}


class ReviewForm(forms.Form):
    # Both organizer-access and initial-event reviews need a clear decision.
    decision = forms.ChoiceField(choices=[("approve", "Approve"), ("reject", "Reject")])
    notes = forms.CharField(required=False, max_length=1500, widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        data = super().clean()
        if data.get("decision") == "reject" and not data.get("notes"):
            self.add_error("notes", "Explain the reason for rejection.")
        return data
