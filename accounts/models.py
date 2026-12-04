

                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Django's existing user model and account management tools,
# which allow us to customize how users are created and managed
# without having to build everything from scratch.
from django.contrib.auth.models import AbstractUser, BaseUserManager

# Pulls in Django's model tools, which allow us to set up
# database tables, their fields and relationships.
from django.db import models

##########################################################################################################################
##########################################################################################################################

############################################ User Manager ################################################################
##########################################################################################################################

# Sets up our own UserManager using Django's BaseUserManager,
# which allows us to control how regular users and superusers
# are created on our Events Portal.
class UserManager(BaseUserManager):

    # Handles the creation of regular user accounts using their
    # email, password and additional details such as their
    # name and phone number.
    def create_user(self, email, password=None, **extra_fields):

        # Checks if an email address was provided.
        if not email:

            # Stops the account from being created and raises
            # an error if no email address was provided.
            raise ValueError("An email address is required.")

        # Sets up the user's account by removing spaces from
        # the beginning and end of their email and converting
        # it to lowercase.
        # extra_fields holds their additional account details.
        user = self.model(email=email.strip().lower(), **extra_fields)

        # Uses Django's hashing system to protect the user's
        # password instead of storing the actual password
        # in the database.
        user.set_password(password)

        # Saves the user's account details to the database.
        # self._db identifies the database assigned to our
        # UserManager, or allows Django to choose the database
        # if none was explicitly assigned.
        user.save(using=self._db)

        # Passes back the newly created user account.
        return user

    # Handles the creation of superuser accounts when we
    # run Django's createsuperuser command.
    def create_superuser(self, email, password=None, **extra_fields):

        # Gives the superuser staff access by default,
        # allowing them to access Django's admin dashboard
        # once their account is active.
        extra_fields.setdefault("is_staff", True)

        # Gives the superuser full Django privileges by default.
        extra_fields.setdefault("is_superuser", True)

        # Checks whether either staff or superuser access
        # has been disabled.
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:

            # Stops the superuser account from being created
            # if either of the required privileges is missing.
            raise ValueError("A superuser must have staff and superuser access.")

        # Reuses our create_user function to set up the
        # superuser's account, hash their password and
        # save their account details to the database.
        return self.create_user(email, password, **extra_fields)


############################################ Custom User Model ########################################################
#######################################################################################################################

# Sets up our custom User model using Django's AbstractUser,
# which already provides fields such as first name, last name,
# password, groups and account privileges.
class User(AbstractUser):

    # Removes Django's usual username field since we want
    # users to log in using their email addresses instead.
    username = None

    # Stores the user's email address and makes sure that
    # no two accounts can use the same email address.
    email = models.EmailField(unique=True)

    # Stores the user's phone number as text, allowing us
    # to keep symbols such as the + in +592.
    # Allows up to 16 characters and can be left empty.
    phone = models.CharField(max_length=16, blank=True)

    # Keeps track of the date and time when the user's
    # account details were last saved through Django.
    updated_at = models.DateTimeField(auto_now=True)

    # Connects our UserManager to the User model, allowing
    # us to use our own create_user and create_superuser functions.
    objects = UserManager()

    # Tells Django to use the user's email address instead
    # of a username to identify their account when logging in.
    USERNAME_FIELD = "email"

    # Tells Django to also ask for the user's first and last
    # name when running the createsuperuser command.
    REQUIRED_FIELDS = ["first_name", "last_name"]

    # Allows us to check if a user is an organizer by simply
    # using user.is_organizer without needing parentheses.
    @property

    # Checks whether the user has organizer access.
    def is_organizer(self):

        # Returns True if the user has staff access or
        # belongs to the Organizers group.
        # exists() checks whether the user belongs to that group.
        # Returns False if neither condition is met.
        return self.is_staff or self.groups.filter(name="Organizers").exists()

    # Runs whenever a user account is saved through Django,
    # allowing us to format the email before saving it.
    def save(self, *args, **kwargs):

        # Removes spaces from the beginning and end of
        # the user's email and converts it to lowercase.
        # For example, " Student@UG.edu.gy " becomes
        # "student@ug.edu.gy".
        self.email = self.email.strip().lower()

        # Passes the account details to Django's existing
        # save function, which saves them to the database.
        super().save(*args, **kwargs)

    # Determines how the user's account is displayed as text
    # in places such as Django's admin dashboard.
    def __str__(self):

        # Displays the user's email address instead of
        # a generic name such as "User object (1)".
        return self.email


############################################ Organizer Request ########################################################
#######################################################################################################################

# Sets up our OrganizerRequest model, which stores requests
# from registered users who want to create and manage events.
# It also keeps track of the administrator's decision.
class OrganizerRequest(models.Model):

    # Lists the different statuses an organizer request can have.
    # The first value is stored in the database, while the
    # second is the readable name displayed to users.
    class Status(models.TextChoices):

        # Indicates that the request is still waiting
        # to be reviewed by an administrator.
        PENDING = "PENDING", "Pending"

        # Indicates that the administrator has accepted
        # the user's request to become an organizer.
        APPROVED = "APPROVED", "Approved"

        # Indicates that the administrator has turned
        # down the user's request to become an organizer.
        REJECTED = "REJECTED", "Rejected"

    # Links the organizer request to the user who submitted it.
    # PROTECT prevents the user's account from being deleted
    # through Django while their organizer request still exists.
    # related_name allows us to pull all requests submitted
    # by a particular user using user.organizer_requests.
    requester = models.ForeignKey(User, on_delete=models.PROTECT, related_name="organizer_requests")

    # Stores the user's reason for wanting to become an organizer.
    # Allows up to 1500 characters during validation.
    reason = models.TextField(max_length=1500)

    # Keeps track of whether the request is pending,
    # approved or rejected.
    # Newly submitted requests are set to pending by default.
    # Allows the stored status to contain up to 10 characters.
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)

    # Links the organizer request to the administrator who reviewed it.
    # SET_NULL allows us to keep the request even if the
    # administrator's account is deleted.
    # null=True allows the field to be empty in the database.
    # blank=True allows the field to be left empty during validation.
    # This is necessary since a new request has not been reviewed as yet.
    # related_name allows us to pull all requests reviewed
    # by a particular administrator using user.reviewed_requests.
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_requests")

    # Stores any comments made by the administrator explaining
    # their decision to approve or reject the request.
    # Allows up to 1500 characters during validation
    # and can be left empty.
    review_notes = models.TextField(blank=True, max_length=1500)

    # Keeps track of the date and time when the administrator
    # reviewed the request.
    # Can remain empty if the request is still pending.
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Automatically stores the date and time when the
    # organizer request is first saved to the database.
    created_at = models.DateTimeField(auto_now_add=True)

    # Automatically updates the date and time whenever
    # the organizer request is saved through Django.
    updated_at = models.DateTimeField(auto_now=True)

    # Holds additional settings for our OrganizerRequest model.
    class Meta:

        # Arranges organizer requests from newest to oldest,
        # allowing administrators to see the latest requests first.
        # The minus sign (-) tells Django to use descending order.
        ordering = ["-created_at"]