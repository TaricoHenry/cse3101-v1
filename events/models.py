"""Event/category records with simple validation and protected relationships."""
# Read the shared Django settings, including the selected user model.
from django.conf import settings
# Raise readable validation or permission errors through Django.
from django.core.exceptions import ValidationError
# Use Django model classes to describe tables and relationships in Python.
from django.db import models
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone
# Create a readable URL slug from an event title.
from django.utils.text import slugify


# Store the categories used to group events.
class EventCategory(models.Model):
    # Referenced categories cannot be deleted while an event still uses them.
    name = models.CharField(max_length=80, unique=True)
    # Store the longer description shown on the relevant page.
    description = models.TextField(blank=True, max_length=1000)
    # Keep an on/off flag so a referenced record can be disabled instead of deleted.
    is_active = models.BooleanField(default=True)
    # Set the creation time automatically when the row is first saved.
    created_at = models.DateTimeField(auto_now_add=True)
    # Refresh this timestamp whenever the row is saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Group the options Django reads for this model or form.
    class Meta:
        # Choose the default order in which Django returns these records.
        ordering = ["name"]
        # Give Django a readable plural name for this model.
        verbose_name_plural = "Event categories"

    # Give Django a short readable label for this object.
    def __str__(self):
        # Use the category name as its readable Django label.
        return self.name


# Store an event's details, publication state and RSVP settings.
class Event(models.Model):
    # Define the stored workflow values and their readable labels.
    class Status(models.TextChoices):
        # Pair the stored DRAFT value with its readable label for Django forms and pages.
        DRAFT = "DRAFT", "Draft"
        # Pair the stored PENDING value with its readable label for Django forms and pages.
        PENDING = "PENDING", "Pending review"
        # Pair the stored PUBLISHED value with its readable label for Django forms and pages.
        PUBLISHED = "PUBLISHED", "Published"
        # Pair the stored REJECTED value with its readable label for Django forms and pages.
        REJECTED = "REJECTED", "Rejected"
        # Pair the stored CANCELLED value with its readable label for Django forms and pages.
        CANCELLED = "CANCELLED", "Cancelled"

    # Define guest-allowed and login-required event registration modes.
    class Access(models.TextChoices):
        # Pair the stored PUBLIC value with its readable label for Django forms and pages.
        PUBLIC = "PUBLIC_GUEST_ALLOWED", "Guests welcome"
        # Pair the stored LOGIN value with its readable label for Django forms and pages.
        LOGIN = "LOGIN_REQUIRED", "Login required"

    # These foreign keys use PROTECT to prevent accidental loss of records.
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organized_events")
    # Link the event to its category; PROTECT prevents deleting a category in use.
    category = models.ForeignKey(EventCategory, on_delete=models.PROTECT, related_name="events")
    # Store the event title displayed in listings and detail pages.
    title = models.CharField(max_length=180)
    # Store the readable title portion of an event address.
    slug = models.SlugField(max_length=200, blank=True)
    # Store the longer description shown on the relevant page.
    description = models.TextField(max_length=10000)
    # Store the event location displayed to visitors.
    venue = models.CharField(max_length=200)
    # Store the event start date and time.
    starts_at = models.DateTimeField(db_index=True)
    # Store the event end date and time.
    ends_at = models.DateTimeField()
    # Store the earliest time at which the event accepts a new RSVP.
    registration_opens_at = models.DateTimeField()
    # Store the time after which the event stops accepting new RSVPs.
    registration_closes_at = models.DateTimeField()
    # Store the maximum number of reservations available for the event.
    capacity = models.PositiveIntegerField()
    # Store the current workflow state using the defined status choices.
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    # Choose whether a guest may RSVP or must sign in first.
    registration_access = models.CharField(max_length=25, choices=Access.choices, default=Access.PUBLIC)
    # Choose whether new RSVPs show and require an email field.
    collect_email = models.BooleanField(default=True)
    # Choose whether new RSVPs show and require a WhatsApp number.
    collect_whatsapp_number = models.BooleanField(default=True)
    # Choose whether attendees can view and download a QR confirmation.
    qr_confirmation_enabled = models.BooleanField(default=False)
    # Keep the administrator who made the initial publication decision.
    initial_reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_events")
    # Keep the time of the initial publication review.
    initial_reviewed_at = models.DateTimeField(null=True, blank=True)
    # Store the administrator's explanation of the review decision.
    review_notes = models.TextField(blank=True, max_length=1500)
    # Set the creation time automatically when the row is first saved.
    created_at = models.DateTimeField(auto_now_add=True)
    # Refresh this timestamp whenever the row is saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Group the options Django reads for this model or form.
    class Meta:
        # Choose the default order in which Django returns these records.
        ordering = ["starts_at"]
        # Add database rules that must still hold if a view makes a mistake.
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gt=0), name="event_capacity_positive")]

    # Validate these related fields together and report errors through Django.
    def clean(self):
        # ModelForm calls this; the write service also calls full_clean under a lock.
        errors = {}
        # Check the event date ordering or whether its start time has already passed.
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            # Attach this validation explanation to the specific field that needs correction.
            errors["ends_at"] = "The event must end after it starts."
        # Check the event's registration policy or registration date ordering.
        if self.registration_opens_at and self.registration_closes_at:
            # Check the event's registration policy or registration date ordering.
            if self.registration_closes_at <= self.registration_opens_at:
                # Attach this validation explanation to the specific field that needs correction.
                errors["registration_closes_at"] = "Registration must close after it opens."
        # Check the event date ordering or whether its start time has already passed.
        if self.registration_closes_at and self.starts_at and self.registration_closes_at > self.starts_at:
            # Attach this validation explanation to the specific field that needs correction.
            errors["registration_closes_at"] = "Registration must close by the event start time."
        # Reject or handle a capacity value that would break the current seat limit.
        if not self.capacity:
            # Attach this validation explanation to the specific field that needs correction.
            errors["capacity"] = "Capacity must be at least one."
        # Raise the collected model errors instead of saving invalid date or capacity values.
        if errors:
            # Stop the invalid operation and report this specific explanation to its caller.
            raise ValidationError(errors)

    # Allow this calculated value to be read like an ordinary object attribute.
    @property
    # Define remaining_seats for the related workflow below.
    def remaining_seats(self):
        # Subtract stored reservations from capacity and never display a negative seat count.
        return max(0, self.capacity - self.rsvps.count())

    # Allow this calculated value to be read like an ordinary object attribute.
    @property
    # Define registration_is_open for the related workflow below.
    def registration_is_open(self):
        # Read the current timezone-aware time for the date/window checks below.
        now = timezone.now()
        # Return this prepared value to the code that called the function.
        return self.status == self.Status.PUBLISHED and self.registration_opens_at <= now < self.registration_closes_at and now < self.starts_at

    # Prepare the normalized fields before letting Django save this model.
    def save(self, *args, **kwargs):
        # URLs also contain the numeric ID, so the readable slug need not be unique.
        if not self.slug:
            # Turn the title into a URL-friendly slug, falling back to event if no letters remain.
            self.slug = slugify(self.title) or "event"
        # Let Django perform the normal database save after our normalization.
        super().save(*args, **kwargs)

    # Give Django a short readable label for this object.
    def __str__(self):
        # Return this prepared value to the code that called the function.
        return self.title
