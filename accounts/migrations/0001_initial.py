                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################
# Pulls Django's database modelling tools to help with database schema management by .
import django.db.models.deletion

# Prevents Django from using naive datetimes in the database, that can give us errors when comparing or calculating time values across different time zones/Countries.
# For reference https://docs.djangoproject.com/en/6.1/topics/i18n/timezones/
import django.utils.timezone


# pulls Django's configuration from the settings.py file, which givesus access to the custom User model and allows us to establish relationships between user accounts and their organizer requests.
from django.conf import settings

# pulls in Django's migrations and models, which allow us to create and modify the database schema, define the fields and establish relationships between tables such as User,OrganizerRequest, Event and RSVP.
from django.db import migrations, models

##########################################################################################################################
##########################################################################################################################


# Defines the initial database schema for the accounts app, including the User and OrganizerRequest tables, their fields ( ETC. email, password, status), relationships and constraints such as unique email addresses.
class Migration(migrations.Migration):

#Indicates to Django that this is the first database setup process for the accounts. This is responsible for setting up the tables User and OrganizerRequest tables.
    initial = True

# Tells Django which database setup process need to run before this one.
    dependencies = [
        # Makes sure Django's built-in authentication tables for groups and permissions are already set up, since our custom Usermodel relies on them to manage user access and privileges.
        ("auth", "0012_alter_user_first_name_max_length"),
    ]


#Holds the instructions Django needs to set up ourUser and OrganizerRequest tables in the database.
    operations = [
        # Create this model's database table as part of the initial migration.
        migrations.CreateModel(
            
            # Names the model User, which stores registered user accounts.
            name="User",

            # Defines the information stored in the User table, such as ID, email, password and phone number.
            fields=[
                (
                    #Stores the unique identification number for each user.
                    "id",

                    # Uses a large integer field that automatically generates a new ID for each user, such as 1, 2, 3, etc.
                    models.BigAutoField(
                        #Indicates that this field was automatically created by Django and does not need to be manually set by the user.
                        auto_created=True,

                        # Makes the ID the primary key, which allows us to uniquely identify each user in the database.
                        primary_key=True,

                        # Excludes the ID from regular data serialization, since Django handles the primary key separately.
                        serialize=False,

                        # Sets the human-readable name of this field to "ID" which can be displayed in Django forms and admin.
                        
                        verbose_name="ID",

                    ),
                ),
                # Stores the user's password in a hashed form rather than plain text, so their actual password is not exposed.
                ("password", models.CharField(max_length=128, verbose_name="password")),
                (
                    # Keeps track of when the user last logged into the portal.
                    "last_login",

                    # Allows us to store both the date and time.
                    models.DateTimeField(

                        # Allows this field to remain empty if the user has not logged into their account as yet.
                        blank=True, null=True, verbose_name="last login"
                    ),
                ),
                (
                    # Tells us whether the user has admin privileges which gives an active user access to all Django permissions.
                    "is_superuser",

                    # Stores either True or False.
                    models.BooleanField(
                        
                        # Makes sure regular users are not given admin privileges by default.
                        default=False,

                        #Explains what having admin status means.
                
                        help_text="Designates that this user has all permissions without explicitly assigning them.",

                        # Give this migrated field its readable label in Django forms and admin.
                        verbose_name="superuser status",
                    ),
                ),
                (
                    # Stores the person's first name.
                    "first_name",

                    # Allows us to store short pieces of text.
                    models.CharField(

                        # Allows up to 150 characters and lets the field remain empty during form validation.
                        blank=True, max_length=150, verbose_name="first name"
                    ),
                ),
                (
                    # Store the person's last name.
                    "last_name",
                    # Allows us to store short pieces of text.
                    models.CharField(
                        # Allows up to 150 characters and lets the field remain empty during form validation.
                        blank=True, max_length=150, verbose_name="last name"
                    ),
                ),
                (
                    # Tells us whether the user has staff status which allows an active user to access Django admin.
                    "is_staff",
                    
                    # Stores the user's staff status as True or False.
                    models.BooleanField(

                        # Regular users are not given staff access by default.
                        default=False,

                        # Explains what the staff status is used for.
                        help_text="Designates whether the user can log into this admin site.",

                        # Gives the field a readable name in Django admin.
                        verbose_name="staff status",
                    ),
                ),
                (
                    # Tells us whether the user's account is active or disabled.
                    "is_active",

                    # Allows us to represent the account status using True or False.
                    models.BooleanField(

                        # Makes newly created accounts active by default.
                        default=True,

                        # Explains how we can disable an account.
                        help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.",

                        # Give this migrated field its readable label in Django forms and admin.
                        verbose_name="active",
                    ),
                ),
                (
                    # Keeps track of when the user joined our Events Portal.
                    "date_joined",

                    # Allows us to store both the date and time.
                    models.DateTimeField(

                        # Pulls the current date and time from Django if no joining date was provided.
                        default=django.utils.timezone.now, verbose_name="date joined"
                    ),
                ),

                # Stores the user's email address, allowing up to 254 characters and preventing duplicate email addresses.
                ("email", models.EmailField(max_length=254, unique=True)),

                # Stores the user's phone number as text so we can keep symbols such as the + in +592. Note (This field is optional and is set up to 16 characters).
                ("phone", models.CharField(blank=True, max_length=16)),

                # Automatically updates the date and time whenever the user's information is saved normally through Django.
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    # Keeps track of which permission groups the user belongs to such as an "event organizer group".
                    "groups",

                    # Allows a user to belong to multiple groups and each group to have multiple users.
                    models.ManyToManyField(
                        
                        # Allows users to have accounts without being assigned to a permission group.
                        blank=True,

                        # Gives a brief explanation to users about which groups they belong to and their permissions.
                        help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.",

                        # Allows us to pull all the users who belong to a particular group using group.user_set.
                        related_name="user_set",

                        # Allows us to search for groups based on the users who belong to them.
                        related_query_name="user",

                        #Links our User model to Django's built-in Group model.
                        to="auth.group",

                        # Gives the field a readable name.
                        verbose_name="groups",
                    ),
                ),
                (
                    # Keeps track of permissions given directly to a user rather than through a group.
                    "user_permissions",

                    # Allows a user to have multiple permissions and a permission to be given to multiple users.
                    models.ManyToManyField(

                        # Allows users to have accounts without being given individual permissions.
                        blank=True,

                        # Explains that these permissions are assigned directly to the user.
                        help_text="Specific permissions for this user.",

                        # Allows us to pull all users who have been given a particular permission.
                        related_name="user_set",

                        # Allows us to search for permissions on the users they are assigned to.
                        related_query_name="user",

                        # Links our User model to Django's built-in Permission model.
                        to="auth.permission",

                        # Gives the field a readable name.
                        verbose_name="user permissions",
                    ),
                ),
            ],
            # Holds additional settings for our User model.
            options={

                # Tells Django what to call a single user.
                "verbose_name": "user",

                # Tells Django what to call multiple users.
                "verbose_name_plural": "users",

                # Enables this to become a model with its own database table rather than just a template for other models.
                "abstract": False,
            },
        ),
        # Sets up another model to store requests from users who wants permission to create and manage events.
        migrations.CreateModel(

            # Names this model OrganizerRequest..
            name="OrganizerRequest",

            # Lists the information we want to store for each request.
            fields=[
                (
                    # Gives each organizer request its own ID.
                    "id",

                    # Automatically generates a numerical ID for each request.
                    models.BigAutoField(

                        # Tells Django to handle the ID separately
                        auto_created=True,

                        # Makes the ID the primary key, which allows us to identify each request separately.
                        primary_key=True,

                        # Tells Django to handle the ID separately when converting the model's data into another format.
                        serialize=False,

                        # Gives the field a readable name of "ID".
                        verbose_name="ID",
                    ),
                ),
                # Stores the user's reason for wanting to become an event organizer, with a limit of 1500 characters during form validation.
                ("reason", models.TextField(max_length=1500)),
                (
                    # Keeps track of whether the user's request is pending, approved or rejected.
                    "status",

                     # Stores the status as a short piece of text.
                    models.CharField(

                        # Lists the different statuses that can be selected when dealing with an organizer request.
                        choices=[

                            # The request is still waiting to be reviewed.
                            ("PENDING", "Pending"),

                            # The administrator has accepted the request.
                            ("APPROVED", "Approved"),

                            # The administrator has turned down the request.
                            ("REJECTED", "Rejected"),
                        ],

                        # Sets newly submitted requests to pending by default,
                        # since they have not been reviewed as yet.
                        default="PENDING",

                        # Allows the status to contain up to 10 characters.
                        max_length=10,
                    ),
                ),

                # Stores any comments the administrator makes when reviewing the request. This field can be left empty.
                ("review_notes", models.TextField(blank=True, max_length=1500)),

                # Keeps track of when the administrator reviewed the request This can remain empty while the request is pending.
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),

                # Automatically saves the date and time when the organizer request is first added to the database.
                ("created_at", models.DateTimeField(auto_now_add=True)),

                # Updates the date and time whenever changes to the organizer request are saved normally through Django.
                ("updated_at", models.DateTimeField(auto_now=True)),

                (
                    # Keeps track of which user submitted the organizer request.
                    "requester",

                    # Connects the OrganizerRequest table to the User table, which allows us to identify who submitted the request.
                    models.ForeignKey(

                        # Prevents the user's account from being deleted through Django while their organizer request still exists.
                        on_delete=django.db.models.deletion.PROTECT,

                        # Allows us to pull all organizer requests submitted by a particular user.
                        related_name="organizer_requests",

                        # Uses the custom User model specified in our project's settings.py file.
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    # Keeps track of which administrator reviewed the request.
                    "reviewer",

                    # Connects the organizer request to the User table, which allows us to identify who reviewed it.
                    models.ForeignKey(

                        # Allows the field to be left empty in forms if no administrator has reviewed the request as yet.
                        blank=True,

                        # Allows the database to store no reviewer while the request is waiting to be reviewed.
                        null=True,

                        # If the administrator's account is deleted, removes their connection to the request without deleting the request itself.
                        on_delete=django.db.models.deletion.SET_NULL,

                        # Allows us to pull all the requests thata particular administrator has reviewed.
                        related_name="reviewed_requests",

                        # Uses the custom User model specified in our project's settings.py file.
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],

            # Holds additional settings for the OrganizerRequest model.
            options={

                # Arranges organizer requests from newest to oldest, which allows us to see the most recent requests first. The minus sign (-) puts them in descending order.
                "ordering": ["-created_at"],
            },
        ),
    ]