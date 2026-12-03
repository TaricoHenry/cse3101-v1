
                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################


from django.contrib.auth.models import AbstractUser, BaseUserManager
# Use Django model classes to describe tables and relationships in Python.
from django.db import models


# Provide the account-creation methods used by Django.
class UserManager(BaseUserManager):
    # All account creation paths use lowercase, trimmed email identities.
    def create_user(self, email, password=None, **extra_fields):
        # Reject account creation when an email address was not supplied.
        if not email:
            # Stop rather than continuing with invalid account or setup values.
            raise ValueError("An email address is required.")
        # Keep the account object for the current authorized operation.
        user = self.model(email=email.strip().lower(), **extra_fields)
        # Hash the supplied password using Django's password hasher.
        user.set_password(password)
        # Save the account to the database selected by this manager.
        user.save(using=self._db)
        # Return the saved account to Django's account-creation caller.
        return user

    # Django's createsuperuser command calls this method.
    def create_superuser(self, email, password=None, **extra_fields):
        # Set staff access by default for createsuperuser.
        extra_fields.setdefault("is_staff", True)
        # Set full administrator access by default for createsuperuser.
        extra_fields.setdefault("is_superuser", True)
        # Reject createsuperuser options that would omit either required administrator flag.
        if not extra_fields["is_staff"] or not extra_fields["is_superuser"]:
            # Stop rather than continuing with invalid account or setup values.
            raise ValueError("A superuser must have staff and superuser access.")
        # Reuse the normal hashing and save steps after validating administrator flags.
        return self.create_user(email, password, **extra_fields)


# Extend Django's user with email login and the project's profile fields.
class User(AbstractUser):
    # Email replaces Django's usual username field.
    username = None
    # Store the account email; the unique rule prevents two accounts using it.
    email = models.EmailField(unique=True)
    # Store the account phone number as text so its leading + is retained.
    phone = models.CharField(max_length=16, blank=True)
    # Refresh this timestamp whenever the row is saved.
    updated_at = models.DateTimeField(auto_now=True)
    # Use our manager whenever Django creates or looks up User objects.
    objects = UserManager()
    # Tell Django that email is the login identity.
    USERNAME_FIELD = "email"
    # Ask createsuperuser for these extra personal fields.
    REQUIRED_FIELDS = ["first_name", "last_name"]

    # Allow this calculated value to be read like an ordinary object attribute.
    @property
    # Check whether this user has staff access or belongs to the Organizers group.
    def is_organizer(self):
        # Groups control organizer access; forms never accept a role string.
        return self.is_staff or self.groups.filter(name="Organizers").exists()

    # Prepare the normalized fields before letting Django save this model.
    def save(self, *args, **kwargs):
        # Trim spaces and store the login email consistently in lowercase.
        self.email = self.email.strip().lower()
        # Let Django perform the normal database save after our normalization.
        super().save(*args, **kwargs)

    # Give Django a short readable label for this object.
    def __str__(self):
        # Use the account email as its readable Django label.
        return self.email


# Store an account's request and the administrator's review decision.
class OrganizerRequest(models.Model):
    # A rejected user may make a fresh request; services block duplicate pending requests.
    class Status(models.TextChoices):
        # Pair the stored PENDING value with its readable label for Django forms and pages.
        PENDING = "PENDING", "Pending"
        # Pair the stored APPROVED value with its readable label for Django forms and pages.
        APPROVED = "APPROVED", "Approved"
        # Pair the stored REJECTED value with its readable label for Django forms and pages.
        REJECTED = "REJECTED", "Rejected"

    # Link this organizer request to the account that submitted it.
    requester = models.ForeignKey(User, on_delete=models.PROTECT, related_name="organizer_requests")
    # Store the explanation for requesting organizer access.
    reason = models.TextField(max_length=1500)
    # Store the current workflow state using the defined status choices.
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    # Remember which administrator reviewed the organizer request.
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_requests")
    # Store the administrator's explanation of the review decision.
    review_notes = models.TextField(blank=True, max_length=1500)
    # Record when the administrator reviewed this organizer request.
    reviewed_at = models.DateTimeField(null=True, blank=True)
    # Set the creation time automatically when the row is first saved.
    created_at = models.DateTimeField(auto_now_add=True)
    # Refresh this timestamp whenever the row is saved.
    updated_at = models.DateTimeField(auto_now=True)

    # Group the options Django reads for this model or form.
    class Meta:
        # Choose the default order in which Django returns these records.
        ordering = ["-created_at"]
