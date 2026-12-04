                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's deletion rules, which allow us to control
# what happens when information linked to an event is deleted.
# For example, preventing a category from being deleted
# while an event is still using it.
import django.db.models.deletion

# Pulls in our Django project settings, which give us access
# to our custom User model.
from django.conf import settings

# Pulls in Django's tools for creating and updating
# database tables, fields and relationships.
from django.db import migrations, models

##########################################################################################################################
##########################################################################################################################

########################################### Initial database setup #########################################################
############################################################################################################################
# Contains the instructions Django uses to create the initial
# EventCategory and Event tables in our database.
class Migration(migrations.Migration):

    # Tells Django that this is the first migration for our events app.
    initial = True

    # Lists the migrations that must be completed before
    # Django can create the tables in this file.
    dependencies = [

        # Makes sure our User table is created first since
        # our events need to be linked to organizers and administrators.
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    # Contains the different database operations Django
    # carries out when we run the migrate command.
    operations = [

########################################### Event category table ###########################################################
############################################################################################################################
        # Creates the EventCategory model and its database table.
        migrations.CreateModel(

            # Sets the name of the model being created.
            name="EventCategory",

            # Lists the different fields that will make up
            # our EventCategory table.
            fields=[
                (
                    # Gives each event category its own unique ID.
                    "id",

                    # Creates an ID field that automatically generates
                    # a new whole number for each category.
                    models.BigAutoField(

                        # Indicates that Django automatically created this field.
                        auto_created=True,

                        # Makes this field the main identifier
                        # for each category in the database.
                        primary_key=True,

                        # Tells Django not to include this field as an
                        # ordinary field when serializing the category's data.
                        serialize=False,

                        # Sets the readable name of this field to ID.
                        verbose_name="ID",
                    ),
                ),

                # Stores the category's name, allowing up to 80 characters.
                # unique=True makes sure no two categories have the same name.
                ("name", models.CharField(max_length=80, unique=True)),

                # Stores a description explaining what the category is about.
                # Allows up to 1000 characters during validation
                # and can be left empty.
                ("description", models.TextField(blank=True, max_length=1000)),

                # Keeps track of whether the category is active or disabled.
                # Newly created categories are active by default.
                ("is_active", models.BooleanField(default=True)),

                # Automatically stores the date and time when
                # the category is first added to the database.
                ("created_at", models.DateTimeField(auto_now_add=True)),

                # Keeps track of when the category's information
                # was last saved through Django.
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],

            # Holds additional settings for our EventCategory model.
            options={

                # Tells Django what to call multiple event categories.
                "verbose_name_plural": "Event categories",

                # Arranges the categories alphabetically by their names.
                "ordering": ["name"],
            },
        ),

########################################### Event Table ####################################################################
############################################################################################################################

        # Creates the Event model and its database table,
        # which stores the details of events on our Events Portal.
        migrations.CreateModel(

            # Sets the name of the model being created.
            name="Event",

            # Lists the different fields that will make up
            # our Event table.
            fields=[
                (
                    # Gives each event its own unique ID.
                    "id",

                    # Creates an ID field that automatically generates
                    # a new whole number for each event.
                    models.BigAutoField(

                        # Indicates that Django automatically created this field.
                        auto_created=True,

                        # Makes this field the main identifier
                        # for each event in the database.
                        primary_key=True,

                        # Tells Django not to include this field as an
                        # ordinary field when serializing the event's data.
                        serialize=False,

                        # Sets the readable name of this field to ID.
                        verbose_name="ID",
                    ),
                ),

                # Stores the event's title, allowing up to 180 characters.
                ("title", models.CharField(max_length=180)),

                # Stores a URL-friendly version of the event's title.
                # For example, "UG Sports Day" becomes "ug-sports-day".
                # Allows up to 200 characters and can initially be left empty.
                ("slug", models.SlugField(blank=True, max_length=200)),

                # Stores information explaining what the event is about,
                # allowing up to 10000 characters during validation.
                ("description", models.TextField(max_length=10000)),

                # Stores where the event will take place.
                # Allows up to 200 characters.
                ("venue", models.CharField(max_length=200)),

                # Stores the date and time when the event begins.
                # db_index=True helps the database find and filter
                # events based on their starting times faster.
                ("starts_at", models.DateTimeField(db_index=True)),

                # Stores the date and time when the event ends.
                ("ends_at", models.DateTimeField()),

                # Stores the date and time when people can
                # start registering for the event.
                ("registration_opens_at", models.DateTimeField()),

                # Stores the date and time when registration closes
                # and people can no longer register for the event.
                ("registration_closes_at", models.DateTimeField()),

                # Stores the maximum number of people allowed
                # to register for the event.
                # Uses whole numbers starting from zero, but our
                # database rule below requires at least one.
                ("capacity", models.PositiveIntegerField()),

                (
                    # Keeps track of the event's current status.
                    "status",

                    # Sets up the status field as text.
                    models.CharField(

                        # Lists the different statuses an event can have.
                        # The first value is stored in the database,
                        # while the second is the readable name
                        # displayed to the user.
                        choices=[

                            # The organizer is still working on the event
                            # and has not submitted it for approval as yet.
                            ("DRAFT", "Draft"),

                            # The event has been submitted and is
                            # waiting to be reviewed by an administrator.
                            ("PENDING", "Pending review"),

                            # The event has been approved and made
                            # available for users to view.
                            ("PUBLISHED", "Published"),

                            # The administrator has turned down
                            # the event submission.
                            ("REJECTED", "Rejected"),

                            # The event has been called off and
                            # will no longer accept new registrations.
                            ("CANCELLED", "Cancelled"),
                        ],

                        # Helps the database find events based
                        # on their current status faster.
                        db_index=True,

                        # Makes newly created events drafts by default.
                        default="DRAFT",

                        # Allows the stored status to contain
                        # up to 10 characters.
                        max_length=10,
                    ),
                ),
                (
                    # Keeps track of whether guests can register
                    # or whether users must log in first.
                    "registration_access",

                    # Sets up the registration access field as text.
                    models.CharField(

                        # Lists the two ways people can register for events.
                        choices=[

                            # Allows people to register without having
                            # to log in or create an account.
                            ("PUBLIC_GUEST_ALLOWED", "Guests welcome"),

                            # Requires people to log into their
                            # accounts before registering.
                            ("LOGIN_REQUIRED", "Login required"),
                        ],

                        # Allows guests to register by default.
                        default="PUBLIC_GUEST_ALLOWED",

                        # Allows the stored registration access value
                        # to contain up to 25 characters.
                        max_length=25,
                    ),
                ),

                # Allows the organizer to decide whether users
                # must provide their email address when registering.
                # This option is turned on by default.
                ("collect_email", models.BooleanField(default=True)),

                # Allows the organizer to decide whether users
                # must provide their WhatsApp number when registering.
                # This option is turned on by default.
                ("collect_whatsapp_number", models.BooleanField(default=True)),

                # Allows the organizer to decide whether attendees
                # can view and download a QR confirmation.
                # This option is turned off by default.
                ("qr_confirmation_enabled", models.BooleanField(default=False)),

                # Keeps track of when the administrator initially
                # reviewed the event.
                # Can remain empty if the event has not been reviewed.
                ("initial_reviewed_at", models.DateTimeField(blank=True, null=True)),

                # Stores any comments made by the administrator
                # explaining their decision to approve or reject the event.
                # Allows up to 1500 characters during validation
                # and can be left empty.
                ("review_notes", models.TextField(blank=True, max_length=1500)),

                # Automatically stores the date and time when
                # the event is first added to the database.
                ("created_at", models.DateTimeField(auto_now_add=True)),

                # Keeps track of the date and time when
                # the event's information was last saved.
                ("updated_at", models.DateTimeField(auto_now=True)),

########################################### Event Relationships ############################################################
############################################################################################################################

                (
                    # Keeps track of which administrator initially
                    # approved or rejected the event.
                    "initial_reviewer",

                    # Creates a relationship between the event
                    # and the administrator's user account.
                    models.ForeignKey(

                        # Allows this field to be left empty
                        # during validation.
                        blank=True,

                        # Allows this field to have no value in
                        # the database if the event has not been reviewed.
                        null=True,

                        # SET_NULL allows us to keep the event even
                        # if the reviewing administrator's account is deleted.
                        # Only the connection to that administrator is removed.
                        on_delete=django.db.models.deletion.SET_NULL,

                        # Allows us to pull all events reviewed
                        # by a particular administrator using
                        # user.reviewed_events.
                        related_name="reviewed_events",

                        # Tells Django that this field is connected
                        # to our project's User model.
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    # Keeps track of the organizer who owns the event.
                    "organizer",

                    # Creates a relationship between the event
                    # and the organizer's user account.
                    models.ForeignKey(

                        # PROTECT prevents the organizer's account
                        # from being deleted through Django while
                        # an event is still linked to it.
                        on_delete=django.db.models.deletion.PROTECT,

                        # Allows us to pull all events belonging
                        # to a particular organizer using
                        # user.organized_events.
                        related_name="organized_events",

                        # Tells Django that this field is connected
                        # to our project's User model.
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    # Keeps track of the category the event belongs to,
                    # such as sports, workshops or seminars.
                    "category",

                    # Creates a relationship between the event
                    # and its event category.
                    models.ForeignKey(

                        # PROTECT prevents a category from being
                        # deleted through Django while an existing
                        # event is still using it.
                        on_delete=django.db.models.deletion.PROTECT,

                        # Allows us to pull all events belonging
                        # to a particular category using category.events.
                        related_name="events",

                        # Tells Django that this field is connected
                        # to the EventCategory model in our events app.
                        to="events.eventcategory",
                    ),
                ),
            ],

            # Holds additional settings and database rules
            # for our Event model.
            options={

                # Arranges events by their starting dates and times,
                # from the earliest to the latest.
                "ordering": ["starts_at"],

                # Lists additional rules that our database
                # must enforce when event information is saved.
                "constraints": [

                    # Creates a database rule that checks whether
                    # the event's capacity meets our requirements.
                    models.CheckConstraint(

                        # Makes sure the event's capacity is greater
                        # than zero.
                        # "gt" stands for greater than.
                        # This prevents events from having a capacity
                        # of zero or a negative number.
                        condition=models.Q(("capacity__gt", 0)),

                        # Gives this database rule a unique name,
                        # allowing Django to identify it.
                        name="event_capacity_positive",
                    )
                ],
            },
        ),
    ]