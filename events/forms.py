                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's form tools, which allow us to create forms
# and check the information entered by organizers.
from django import forms

# Pulls in our Event and EventCategory models, which give us
# access to event details and the different event categories.
from events.models import Event, EventCategory

#######################################################################################################################
#######################################################################################################################


# Sets up a form that allows organizers to create and update events
# without allowing them to change the event's owner or approval status.
class EventForm(forms.ModelForm):

    # Holds the settings for our event form.
    class Meta:

        # Connects the form to our Event model, which allows us
        # to save event information to the database.
        model = Event

        # Lists the event details that organizers are allowed to change.
        fields = [

            # Basic event details, such as the event's name, category,
            # location, description, starting and ending times.
            "title", "category", "description", "venue", "starts_at", "ends_at",

            # Allows organizers to choose when registration opens,
            # when it closes and how many people can register.
            "registration_opens_at", "registration_closes_at", "capacity",

            # Allows organizers to decide whether guests can register,
            # what contact information is required and whether attendees
            # can download a QR confirmation after registering.
            "registration_access", "collect_email", "collect_whatsapp_number", "qr_confirmation_enabled",
        ]

        # Displays the event description as a larger text box
        # with five visible rows, giving organizers more room to type.
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}

    # Runs whenever the event form is created, allowing us
    # to customize its fields before displaying it to the organizer.
    def __init__(self, *args, **kwargs):

        # Sets up Django's existing form before we make our own changes.
        super().__init__(*args, **kwargs)

        # Pulls all active event categories from the database,
        # such as sports, workshops and seminars.
        categories = EventCategory.objects.filter(is_active=True)

        # Checks if we are editing an existing event by checking
        # whether the event already has a unique ID (primary key).
        if self.instance.pk:

            # Includes the event's current category alongside all active
            # categories, even if its current category has been disabled.
            # The | combines the two sets of categories.
            categories = EventCategory.objects.filter(pk=self.instance.category_id) | categories

        # Limits the category options to the categories pulled above.
        # distinct() makes sure the same category does not appear twice.
        self.fields["category"].queryset = categories.distinct()

        # Goes through each of the event's date and time fields,
        # so we can apply the same settings to all four fields.
        for name in ["starts_at", "ends_at", "registration_opens_at", "registration_closes_at"]:

            # Gives the organizer a date and time picker instead of
            # having to manually type the date and time.
            # Uses the year-month-day and hour:minute format.
            self.fields[name].widget = forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})

            # Tells Django which date and time format to accept
            # when the organizer submits the form.
            self.fields[name].input_formats = ["%Y-%m-%dT%H:%M"]

            # Lets the organizer know that the dates and times
            # should be entered using Guyana's local time.
            self.fields[name].help_text = "Guyana time (UTC−4)."

        # Gives the email option a clearer name, letting the organizer
        # know that enabling it makes email mandatory for registration.
        self.fields["collect_email"].label = "Collect and require email"

        # Lets the organizer know that enabling this option
        # makes a WhatsApp number mandatory for registration.
        self.fields["collect_whatsapp_number"].label = "Collect and require WhatsApp number"

        # Gives the organizer the option to allow attendees
        # to download a QR confirmation after registering for an event.
        self.fields["qr_confirmation_enabled"].label = "Enable downloadable QR confirmation"


# Sets up a form that allows administrators to create new event
# categories or update existing ones.
class CategoryForm(forms.ModelForm):

    # Holds the settings for our category form.
    class Meta:

        # Connects the form to our EventCategory model, which allows
        # us to save category information to the database.
        model = EventCategory

        # Lists the information administrators can enter or change,
        # including the category's name, description and whether
        # it is active or disabled.
        fields = ["name", "description", "is_active"]

        # Displays the category description as a larger text box
        # with three visible rows, giving administrators more room to type.
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}