                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in our Django project settings, which give us access to
# the custom User model when connecting events to their organizers.
from django.conf import settings

# Allows us to raise errors when the information entered
# by the organizer does not meet our requirements.
from django.core.exceptions import ValidationError

# Pulls in Django's model tools, which allow us to define
# our database tables, their fields and relationships.
from django.db import models

# Gives us access to the current date and time, which we use
# when checking if an event is still accepting registrations.
from django.utils import timezone

# Allows us to turn event titles into readable URLs.
# For example, "UG Sports Day" becomes "ug-sports-day".
from django.utils.text import slugify

#######################################################################################################################
#######################################################################################################################

########################################### Event Categories #########################################################
#######################################################################################################################
# Sets up our EventCategory model, which allows us to group
# events under categories such as sports, workshops and seminars.
class EventCategory(models.Model):

    # Stores the category's name and allows up to 80 characters.
    # unique=True prevents two categories from having the same name.
    name = models.CharField(max_length=80, unique=True)

    # Stores a brief description of the category, allowing up to
    # 1000 characters during validation. This can be left empty.
    description = models.TextField(blank=True, max_length=1000)

    # Keeps track of whether a category is active or disabled,
    # allowing us to disable it without having to delete it.
    # Categories are active by default.
    is_active = models.BooleanField(default=True)

    # Automatically stores the date and time when the category is created.
    created_at = models.DateTimeField(auto_now_add=True)

    # Keeps track of when the category's information was last saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Holds additional settings for our EventCategory model.
    class Meta:

        # Arranges the categories alphabetically by their names.
        ordering = ["name"]

        # Tells Django what to call multiple event categories.
        verbose_name_plural = "Event categories"

    # Allows us to control how the category is displayed as text.
    def __str__(self):

        # Displays the category's actual name instead of
        # something like "EventCategory object (1)".
        return self.name


########################################### Event Model #########################################################
#######################################################################################################################

# Sets up our Event model, which stores event details, approval
# statuses, registration requirements and other event settings.
class Event(models.Model):

    # Lists the different statuses an event can have.
    # The first value is stored in the database, while the
    # second is displayed to the user.
    class Status(models.TextChoices):

        # The organizer is still working on the event and
        # has not submitted it for approval as yet.
        DRAFT = "DRAFT", "Draft"

        # The event is waiting to be reviewed by an administrator.
        PENDING = "PENDING", "Pending review"

        # The event has been approved and made available
        # for the public to view on our Events Portal.
        PUBLISHED = "PUBLISHED", "Published"

        # The administrator has turned down the event submission.
        REJECTED = "REJECTED", "Rejected"

        # The event has been called off and will no longer
        # accept new registrations.
        CANCELLED = "CANCELLED", "Cancelled"

    # Lists the different ways people can register for an event.
    class Access(models.TextChoices):

        # Allows people to register without having to log in
        # or create an account on our Events Portal.
        PUBLIC = "PUBLIC_GUEST_ALLOWED", "Guests welcome"

        # Requires people to log into an account before registering.
        LOGIN = "LOGIN_REQUIRED", "Login required"

    # Connects the event to the organizer who owns it.
    # PROTECT prevents the organizer's account from being deleted
    # through Django while they still have events linked to it.
    # related_name allows us to pull all events belonging to an organizer.
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organized_events")

    # Connects the event to a category, such as sports or seminars.
    # PROTECT prevents a category from being deleted while an event
    # is still using it.
    # related_name allows us to pull all events under that category.
    category = models.ForeignKey(EventCategory, on_delete=models.PROTECT, related_name="events")

    # Stores the event's title, allowing up to 180 characters.
    title = models.CharField(max_length=180)

    # Stores a URL-friendly version of the event's title,
    # such as "ug-career-fair".
    # Allows up to 200 characters and can initially be left empty.
    slug = models.SlugField(max_length=200, blank=True)

    # Stores information explaining what the event is about,
    # allowing up to 10000 characters during validation.
    description = models.TextField(max_length=10000)

    # Stores where the event will take place, such as the
    # UG Turkeyen Campus. Allows up to 200 characters.
    venue = models.CharField(max_length=200)

    # Stores the date and time when the event begins.
    # db_index=True helps us find events by their starting times faster.
    starts_at = models.DateTimeField(db_index=True)

    # Stores the date and time when the event ends.
    ends_at = models.DateTimeField()

    # Stores the date and time when people can start registering.
    registration_opens_at = models.DateTimeField()

    # Stores the date and time when people can no longer register.
    registration_closes_at = models.DateTimeField()

    # Stores the maximum number of people allowed to register.
    # Uses whole numbers starting from zero, but our additional
    # checks below make sure the capacity is at least one.
    capacity = models.PositiveIntegerField()

    # Keeps track of the event's current status, such as draft,
    # pending, published, rejected or cancelled.
    # Newly created events are set to draft by default.
    # db_index=True helps us find events based on their status faster.
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)

    # Allows the organizer to decide whether guests can register
    # or if users must log in first.
    # Guests are allowed to register by default.
    registration_access = models.CharField(max_length=25, choices=Access.choices, default=Access.PUBLIC)

    # Allows the organizer to decide whether people must provide
    # their email address when registering for an event.
    # This option is turned on by default.
    collect_email = models.BooleanField(default=True)

    # Allows the organizer to decide whether people must provide
    # their WhatsApp number when registering for an event.
    # This option is turned on by default.
    collect_whatsapp_number = models.BooleanField(default=True)

    # Allows the organizer to decide whether attendees can
    # view and download a QR confirmation after registering.
    # This option is turned off by default.
    qr_confirmation_enabled = models.BooleanField(default=False)

    # Keeps track of which administrator initially approved
    # or rejected the event.
    # SET_NULL allows us to keep the event if the administrator's
    # account is deleted, while removing their connection to it.
    # The field can remain empty until the event is reviewed.
    # related_name allows us to pull all events reviewed by that user.
    initial_reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_events")

    # Keeps track of when the administrator initially reviewed the event.
    # Can remain empty if the event has not been reviewed as yet.
    initial_reviewed_at = models.DateTimeField(null=True, blank=True)

    # Stores any comments made by the administrator explaining
    # their decision to approve or reject the event.
    # Allows up to 1500 characters during validation and can be left empty.
    review_notes = models.TextField(blank=True, max_length=1500)

    # Automatically stores the date and time when the event is created.
    created_at = models.DateTimeField(auto_now_add=True)

    # Keeps track of when the event's information was last saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Holds additional settings and rules for our Event model.
    class Meta:

        # Arranges events based on when they are scheduled to begin,
        # from the earliest to the latest.
        ordering = ["starts_at"]

        # Adds a rule to the database that makes sure an event's
        # capacity is greater than zero.
        # The "gt" stands for greater than.
        # event_capacity_positive is the name given to this rule.
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gt=0), name="event_capacity_positive")]


############################################ Event Validation #########################################################
#######################################################################################################################

    # Checks the information entered by the organizer to make sure
    # the event dates, registration dates and capacity make sense.
    def clean(self):

        # Sets up an empty dictionary to hold any errors we come across
        # while checking the event's information.
        errors = {}

        # Checks if the starting and ending times were provided
        # and if the event ends before or at the same time it starts.
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:

            # Adds an error telling the organizer that the event
            # must end after it begins.
            errors["ends_at"] = "The event must end after it starts."

        # Checks if both registration dates were provided.
        if self.registration_opens_at and self.registration_closes_at:

            # Checks if registration closes before or at
            # the same time it opens.
            if self.registration_closes_at <= self.registration_opens_at:

                # Adds an error telling the organizer that
                # registration must close after it opens.
                errors["registration_closes_at"] = "Registration must close after it opens."

        # Checks if registration is set to close after the event starts.
        if self.registration_closes_at and self.starts_at and self.registration_closes_at > self.starts_at:

            # Adds an error telling the organizer that registration
            # must close by the time the event begins.
            errors["registration_closes_at"] = "Registration must close by the event start time."

        # Checks if the event's capacity is zero or has no value.
        if not self.capacity:

            # Adds an error telling the organizer that the event
            # must have room for at least one person.
            errors["capacity"] = "Capacity must be at least one."

        # Checks if we found any errors while validating the event.
        if errors:

            # Passes all the errors to Django, allowing the organizer
            # to see what information needs to be corrected.
            raise ValidationError(errors)


########################################### Remaining Seats ###########################################################
#######################################################################################################################

    # Allows us to access the number of available seats by using
    # event.remaining_seats without having to use parentheses.
    @property

    # Calculates how many more people can register for the event.
    def remaining_seats(self):

        # Counts how many RSVPs the event currently has and
        # subtracts that number from the event's capacity.
        # For example, if the capacity is 100 and 75 people have
        # registered, there are 25 seats remaining.
        # max(0, ...) prevents us from returning a negative number.
        return max(0, self.capacity - self.rsvps.count())


########################################### Registration Status #######################################################
#######################################################################################################################

    # Allows us to check if registration is open by using
    # event.registration_is_open without needing parentheses.
    @property

    # Checks whether the event is currently within its registration period.
    def registration_is_open(self):

        # Pulls the current date and time so we can compare it
        # with the event's starting time and registration period.
        now = timezone.now()

        # Returns True if the event has been published, registration
        # has already opened, registration has not closed and
        # the event has not started as yet.
        # Returns False if any of these conditions are not met.
        return self.status == self.Status.PUBLISHED and self.registration_opens_at <= now < self.registration_closes_at and now < self.starts_at


########################################### Saving Event Details ######################################################
#######################################################################################################################

    # Runs when we save an event through Django, allowing us
    # to generate its slug before saving it to the database.
    def save(self, *args, **kwargs):

        # Checks if the event already has a slug.
        # If it does, we keep the existing one.
        if not self.slug:

            # Converts the event's title into a URL-friendly format.
            # For example, "UG Sports Day" becomes "ug-sports-day".
            # If a usable slug cannot be generated, we use "event" instead.
            self.slug = slugify(self.title) or "event"

        # Uses Django's existing save function to save
        # the event's information to the database.
        super().save(*args, **kwargs)

    # Allows us to control how the event is displayed as text.
    def __str__(self):

        # Displays the event's actual title instead of
        # something like "Event object (1)".
        return self.title