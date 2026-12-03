"""Organizer event fields; ownership and approval are intentionally absent."""
# Use Django's form fields and validation support.
from django import forms
# Bring in the project's Event, EventCategory definitions used by this file.
from events.models import Event, EventCategory


# Expose the event fields an organizer may edit, excluding owner and approval status.
class EventForm(forms.ModelForm):
    # Every editable field is listed explicitly to prevent forged role/status input.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = Event
        # List the permitted form fields or columns explicitly.
        fields = [
            # Allow the organizer to edit the event identity, description, location and event times.
            "title", "category", "description", "venue", "starts_at", "ends_at",
            # Allow the organizer to edit the registration window and seat limit.
            "registration_opens_at", "registration_closes_at", "capacity",
            # Allow the existing guest/login, contact collection and QR settings to be edited.
            "registration_access", "collect_email", "collect_whatsapp_number", "qr_confirmation_enabled",
        ]
        # Choose which HTML controls Django uses to display these form fields.
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}

    # Initialize the inherited object before applying this class's form or request settings.
    def __init__(self, *args, **kwargs):
        # Let Django initialize the inherited form fields before customizing them.
        super().__init__(*args, **kwargs)
        # Inactive categories stay visible on an existing event, but not a new one.
        categories = EventCategory.objects.filter(is_active=True)
        # When editing an existing event, retain its current category among the permitted choices.
        if self.instance.pk:
            # Prepare the active or currently selected event categories for the form.
            categories = EventCategory.objects.filter(pk=self.instance.category_id) | categories
        # Limit the form's selectable records to this permitted category queryset.
        self.fields["category"].queryset = categories.distinct()
        # Apply the same field setup to each item in this explicit list.
        for name in ["starts_at", "ends_at", "registration_opens_at", "registration_closes_at"]:
            # Use the browser's date/time control with the format accepted by the Django field.
            self.fields[name].widget = forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
            # Accept the date/time text format produced by that browser control.
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]
            # Explain the expected input beside this field.
            self.fields[name].help_text = "Guyana time (UTC−4)."
        # Use a readable label for this field in the HTML form.
        self.fields["collect_email"].label = "Collect and require email"
        # Use a readable label for this field in the HTML form.
        self.fields["collect_whatsapp_number"].label = "Collect and require WhatsApp number"
        # Use a readable label for this field in the HTML form.
        self.fields["qr_confirmation_enabled"].label = "Enable downloadable QR confirmation"


# Create or update categories through Django validation.
class CategoryForm(forms.ModelForm):
    # Group the options Django reads for this model or form.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = EventCategory
        # List the permitted form fields or columns explicitly.
        fields = ["name", "description", "is_active"]
        # Choose which HTML controls Django uses to display these form fields.
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
