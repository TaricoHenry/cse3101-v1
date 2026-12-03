"""Event/category records with simple validation and protected relationships."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class EventCategory(models.Model):
    # Referenced categories cannot be deleted while an event still uses them.
    name = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True, max_length=1000)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Event categories"

    def __str__(self):
        return self.name


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING = "PENDING", "Pending review"
        PUBLISHED = "PUBLISHED", "Published"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    class Access(models.TextChoices):
        PUBLIC = "PUBLIC_GUEST_ALLOWED", "Guests welcome"
        LOGIN = "LOGIN_REQUIRED", "Login required"

    # These foreign keys use PROTECT to prevent accidental loss of records.
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organized_events")
    category = models.ForeignKey(EventCategory, on_delete=models.PROTECT, related_name="events")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, blank=True)
    description = models.TextField(max_length=10000)
    venue = models.CharField(max_length=200)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField()
    registration_opens_at = models.DateTimeField()
    registration_closes_at = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    registration_access = models.CharField(max_length=25, choices=Access.choices, default=Access.PUBLIC)
    collect_email = models.BooleanField(default=True)
    collect_whatsapp_number = models.BooleanField(default=True)
    qr_confirmation_enabled = models.BooleanField(default=False)
    initial_reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_events")
    initial_reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True, max_length=1500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at"]
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gt=0), name="event_capacity_positive")]

    def clean(self):
        # ModelForm calls this; the write service also calls full_clean under a lock.
        errors = {}
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            errors["ends_at"] = "The event must end after it starts."
        if self.registration_opens_at and self.registration_closes_at:
            if self.registration_closes_at <= self.registration_opens_at:
                errors["registration_closes_at"] = "Registration must close after it opens."
        if self.registration_closes_at and self.starts_at and self.registration_closes_at > self.starts_at:
            errors["registration_closes_at"] = "Registration must close by the event start time."
        if not self.capacity:
            errors["capacity"] = "Capacity must be at least one."
        if errors:
            raise ValidationError(errors)

    @property
    def remaining_seats(self):
        return max(0, self.capacity - self.rsvps.count())

    @property
    def registration_is_open(self):
        now = timezone.now()
        return self.status == self.Status.PUBLISHED and self.registration_opens_at <= now < self.registration_closes_at and now < self.starts_at

    def save(self, *args, **kwargs):
        # URLs also contain the numeric ID, so the readable slug need not be unique.
        if not self.slug:
            self.slug = slugify(self.title) or "event"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
