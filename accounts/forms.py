
                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Django's built-in form tools, which allow us to create forms, collect information from users and check if it is valid.
from django import forms

# Gives us access to Django's existing account creation form, which handles password confirmation and validation for us.
from django.contrib.auth.forms import UserCreationForm

# Pulls in our User and OrganizerRequest models, which allow us to work with user accounts and requests for organizer access.
from accounts.models import OrganizerRequest, User

# Pulls in our normalize_phone function, which checks and formats phone numbers into a consistent international format.
from rsvps.validation import normalize_phone

##########################################################################################################################
##########################################################################################################################


# Creates our sign-up form using Django's existing UserCreationForm,so we don't have to write our own password validation from scratch.
class SignUpForm(UserCreationForm):

    # Holds the settings for our sign-up form.
    class Meta:

        # Connects the form to our User model, which allows us to save the user's account details in the database.
        model = User

        # Lists the information we want to collect when a user creates an account on our Events Portal.
        fields = ["first_name", "last_name", "email", "phone"]

    # Runs whenever a new instance of the sign-up form is created.*args and **kwargs allow us to pass additional information to the form.
    def __init__(self, *args, **kwargs):

        # Sets up Django's existing form before we make our own changes.
        super().__init__(*args, **kwargs)

        # Makes sure the user enters their first name.
        self.fields["first_name"].required = True

        # Makes sure the user enters their last name.
        self.fields["last_name"].required = True

        # Makes sure the user provides a phone number.
        self.fields["phone"].required = True

        # Shows the user an example of how to enter their phone number.
        self.fields["phone"].help_text = "Include your country code, for example +5926001234."

    # Checks the email entered by the user before creating their account.
    def clean_email(self):

        # Pulls the email from the validated form data, removes any spaces at the beginning or end and converts it to lowercase.
        email = self.cleaned_data["email"].strip().lower()

        # Searches the User table to see if another account is already using the same email address.
        if User.objects.filter(email=email).exists():

            # Displays an error and prevents the user from signing up with an email address that is already being used.
            raise forms.ValidationError("An account already uses this email address.")

        # Passes back the formatted email once it has been checked.
        return email

    # Checks and formats the phone number entered by the user.
    def clean_phone(self):

        # Passes the phone number to our normalize_phone function,which checks and converts it into a consistent format.
        return normalize_phone(self.cleaned_data["phone"])


# Creates a form that allows registered users to update their personal information on our Events Portal.
class ProfileForm(forms.ModelForm):

    # Holds the settings for our profile form.
    class Meta:

        # Connects the form to our User model, which allows us to update the user's information in the database.
        model = User

        # Lists the information users are allowed to change. Email and password are not included in this form.
        fields = ["first_name", "last_name", "phone"]

    # Runs whenever a new instance of the profile form is created.
    def __init__(self, *args, **kwargs):

        # Sets up Django's existing form before we customize it.
        super().__init__(*args, **kwargs)

        # Goes through each field in the profile form, such as first name, last name and phone number.
        for field in self.fields.values():

            # Makes sure none of these fields can be left empty.
            field.required = True

    # Checks the phone number whenever the user updates their profile.
    def clean_phone(self):

        # Uses the same phone number formatting function as our sign-up form to keep phone numbers consistent.
        return normalize_phone(self.cleaned_data["phone"])


# Creates a form for registered users who want access to create and manage events as organizers.
class OrganizerRequestForm(forms.ModelForm):

    # Holds the settings for the organizer request form.
    class Meta:

        # Connects the form to the OrganizerRequest model,where requests for organizer access are stored.
        model = OrganizerRequest

        # Only allows the user to enter their reason for wanting to become an organizer, not their approval status.
        fields = ["reason"]

        # Displays the reason field as a larger text box with four visible rows, giving the user more room to type.
        widgets = {"reason": forms.Textarea(attrs={"rows": 4})}


# Creates a review form that administrators can use to approve or reject organizer requests and new event submissions.
class ReviewForm(forms.Form):

    # Gives the administrator two options to choose from: approve or reject.
    decision = forms.ChoiceField(choices=[("approve", "Approve"), ("reject", "Reject")])

    # Provides a text box for the administrator to leave comments allows up to 1500 characters and displays three rows.The comments are optional unless the request is rejected.
    notes = forms.CharField(required=False, max_length=1500, widget=forms.Textarea(attrs={"rows": 3}))

    # Checks the administrator's decision and notes together to make sure the required information was provided.
    def clean(self):

        # Pulls the form information that Django has already checked.
        data = super().clean()

        # Checks if the administrator selected reject without providing a reason for the rejection.
        if data.get("decision") == "reject" and not data.get("notes"):

            # Displays an error beside the notes field, asking the administrator to explain why the request was rejected.
            self.add_error("notes", "Explain the reason for rejection.")

        # Passes back the checked form information so it can be used to process the administrator's decision.
        return data