"""Organizer event fields; ownership and approval are intentionally absent."""
from django import forms
from events.models import Event, EventCategory


class EventForm(forms.ModelForm):
    # Every editable field is listed explicitly to prevent forged role/status input.
    class Meta:
        model = Event
        fields = [
            "title", "category", "description", "venue", "starts_at", "ends_at",
            "registration_opens_at", "registration_closes_at", "capacity",
            "registration_access", "collect_email", "collect_whatsapp_number", "qr_confirmation_enabled",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Inactive categories stay visible on an existing event, but not a new one.
        categories = EventCategory.objects.filter(is_active=True)
        if self.instance.pk:
            categories = EventCategory.objects.filter(pk=self.instance.category_id) | categories
        self.fields["category"].queryset = categories.distinct()
        for name in ["starts_at", "ends_at", "registration_opens_at", "registration_closes_at"]:
            self.fields[name].widget = forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]
            self.fields[name].help_text = "Guyana time (UTC−4)."
        self.fields["collect_email"].label = "Collect and require email"
        self.fields["collect_whatsapp_number"].label = "Collect and require WhatsApp number"
        self.fields["qr_confirmation_enabled"].label = "Enable downloadable QR confirmation"


class CategoryForm(forms.ModelForm):
    class Meta:
        model = EventCategory
        fields = ["name", "description", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
