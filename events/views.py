                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's messaging tools, which allow us to let users
# know whether an action was successful or if something went wrong.
from django.contrib import messages

# Allows us to raise errors when an action or information
# entered by a user does not meet our requirements.
from django.core.exceptions import ValidationError

# Allows us to split the events into multiple pages instead
# of displaying all the events on one page.
from django.core.paginator import Paginator

# Count allows us to count information such as the number of RSVPs.
# Q allows us to combine different search and filtering conditions.
from django.db.models import Count, Q

# Gives us access to Django's shortcuts for pulling information
# from the database, redirecting users and displaying HTML pages.
from django.shortcuts import get_object_or_404, redirect, render

# Allows us to get a page's URL using its assigned name
# instead of having to type out the entire URL.
from django.urls import reverse

# Allows us to convert dates entered as text into date values,
# which we can use when filtering events by date.
from django.utils.dateparse import parse_date

# Pulls in our review form, which allows administrators
# to approve or reject events and provide an explanation.
from accounts.forms import ReviewForm

# Pulls in our event form, which organizers use to
# create and update their events.
from events.forms import EventForm

# Gives us access to our events and event categories
# stored in the database.
from events.models import Event, EventCategory

# Pulls in our existing functions for saving, submitting,
# reviewing, cancelling and deleting events, as well as
# checking whether an event belongs to a particular user.
from events.services import cancel_event, check_event_owner, delete_draft, review_event, save_event, submit_event

# Pulls in our functions that restrict certain pages
# to administrators and approved organizers.
from portal.helpers import administrator_required, organizer_required


############################################ Filtering Events #########################################################
#######################################################################################################################

# Allows users to narrow down the events displayed based on
# what they search for, the category and the event dates.
def filtered_events(request, queryset):

    # Pulls the search term from the URL using "q", removes spaces
    # from the beginning and end and limits it to 150 characters.
    # Uses an empty string if nothing was entered.
    search = request.GET.get("q", "").strip()[:150]

    # Pulls the ID of the category selected by the user.
    # Uses an empty string if no category was selected.
    category = request.GET.get("category", "")

    # Attempts to read the starting date entered by the user.
    try:

        # Converts the "from" date into a date value.
        # For example, "2026-12-04" represents December 4, 2026.
        date_from = parse_date(request.GET.get("from", ""))

    # Catches the error if an invalid calendar date was entered.
    except ValueError:

        # Ignores the starting date filter if the date is invalid.
        date_from = None

    # Attempts to read the ending date entered by the user.
    try:

        # Converts the "to" date into a date value.
        date_to = parse_date(request.GET.get("to", ""))

    # Catches the error if an invalid calendar date was entered.
    except ValueError:

        # Ignores the ending date filter if the date is invalid.
        date_to = None

    # Checks if the user entered something in the search bar.
    if search:

        # Searches for events containing the search term in their
        # title, description or venue, regardless of letter case.
        # The | symbol means OR, so only one of these fields
        # needs to contain the search term.
        queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(venue__icontains=search))

    # Makes sure the category selected contains only digits,
    # since we use numerical IDs to identify our categories.
    if category.isdigit():

        # Only keeps events that belong to the selected category.
        queryset = queryset.filter(category_id=category)

    # Checks if a valid starting date was provided.
    if date_from:

        # Only keeps events starting on or after the selected date.
        # gte stands for greater than or equal to.
        queryset = queryset.filter(starts_at__date__gte=date_from)

    # Checks if a valid ending date was provided.
    if date_to:

        # Only keeps events starting on or before the selected date.
        # lte stands for less than or equal to.
        queryset = queryset.filter(starts_at__date__lte=date_to)

    # Passes back the events that match the user's selected filters.
    return queryset


############################################ Public Event Catalog #####################################################
#######################################################################################################################

# Displays the published events that visitors can browse
# on our Events Portal without having to log in.
def catalog(request):

    # Pulls only published events from the database, along with
    # their categories and organizers.
    # select_related helps us avoid making separate database
    # requests for each event's category and organizer.
    # annotate adds the total number of RSVPs to each event.
    queryset = Event.objects.filter(status=Event.Status.PUBLISHED).select_related("category", "organizer").annotate(rsvp_total=Count("rsvps"))

    # Applies the user's search and filtering options, then arranges
    # the events from the earliest starting date to the latest.
    # Uses the event's ID to sort events with the same starting time.
    queryset = filtered_events(request, queryset).order_by("starts_at", "pk")

    # Splits the events into pages containing up to nine events each.
    # Pulls the page number from the URL to determine which page to show.
    # get_page also handles missing or invalid page numbers.
    page = Paginator(queryset, 9).get_page(request.GET.get("page"))

    # Displays our event catalog page and passes the information
    # needed to show the events and filtering options.
    return render(request, "events/catalog.html", {

        # Passes the current page of events and the active categories
        # that users can select when filtering events.
        "page_obj": page, "categories": EventCategory.objects.filter(is_active=True),

        # Counts all published events on our portal without including
        # drafts, pending, rejected or cancelled events.
        "published_count": Event.objects.filter(status=Event.Status.PUBLISHED).count(),
    })


############################################ Viewing Event Details #####################################################
#######################################################################################################################


# Displays the details of a particular event based on
# what the user is allowed to see.
# pk is the event's unique ID, while slug is the readable
# part of the event's URL.
def event_detail(request, pk, slug):

    # Pulls the events along with their categories and organizers,
    # reducing the number of separate database requests needed.
    queryset = Event.objects.select_related("category", "organizer")

    # Checks whether the visitor is not logged in or does not
    # have staff access.
    # Staff members are not restricted by the filters below.
    if not request.user.is_authenticated or not request.user.is_staff:

        # Checks if the user is logged in and has organizer access.
        if request.user.is_authenticated and request.user.is_organizer:

            # Allows organizers to view all published events
            # as well as their own events, regardless of their status.
            # This allows them to preview their drafts before submission.
            queryset = queryset.filter(Q(status=Event.Status.PUBLISHED) | Q(organizer=request.user))

        # If the visitor is not an organizer or staff member,
        # they should only be able to view published events.
        else:

            # Removes events that have not been published
            # or have already been cancelled from the available options.
            queryset = queryset.filter(status=Event.Status.PUBLISHED)

    # Finds the event using its unique ID from the allowed events.
    # Returns a 404 error if the event cannot be found or
    # the visitor is not allowed to view it.
    event = get_object_or_404(queryset, pk=pk)

    # Passes the selected event to our detail.html page,
    # which displays the event's information to the visitor.
    return render(request, "events/detail.html", {"event": event})


############################################ Organizer Event List #####################################################
#######################################################################################################################

# Makes sure only approved organizers and administrators
# can access this page.
@organizer_required

# Displays the events that the logged-in organizer
# or administrator is allowed to manage.
def organizer_events(request):

    # Pulls the events along with their categories and adds
    # the total number of RSVPs for each event.
    queryset = Event.objects.select_related("category").annotate(rsvp_total=Count("rsvps"))

    # Checks if the logged-in user does not have staff access.
    if not request.user.is_staff:

        # Only pulls events belonging to the logged-in organizer.
        # Staff members can view events belonging to all organizers.
        queryset = queryset.filter(organizer=request.user)

    # Applies any search terms, categories or date filters
    # selected by the organizer or administrator.
    events = filtered_events(request, queryset)

    # Displays the organizer's event management page,
    # along with their allowed events and all event categories.
    return render(request, "events/organizer_list.html", {"events": events, "categories": EventCategory.objects.all()})


############################################ Creating and Editing Events ##############################################
#######################################################################################################################
# Makes sure only approved organizers and administrators
# can access the event creation and editing page.
@organizer_required

# Allows organizers to create new events or update existing ones.
# pk is optional since a new event does not have an ID as yet.
def event_edit(request, pk=None):

    # Pulls an existing event from the database if an ID was provided.
    # Returns a 404 error if it cannot be found.
    # If no ID was provided, we are creating a new event.
    event = get_object_or_404(Event, pk=pk) if pk else None

    # Checks whether we are working with an existing event.
    if event:

        # Makes sure the event belongs to the logged-in organizer
        # or that the user has staff access.
        check_event_owner(request.user, event)

    # Sets up our event form using the existing event details
    # or information submitted for a new event.
    form = EventForm(request.POST or None, instance=event)

    # Checks if the organizer submitted the form and
    # whether the information entered is valid.
    if request.method == "POST" and form.is_valid():

        # Attempts to save the event while allowing us
        # to handle any errors that may occur.
        try:

            # Passes the validated form information to our save_event
            # function, which handles ownership checks, event validation
            # and makes sure the capacity is not below the RSVP count.
            event = save_event(request.user, form.cleaned_data, pk)

            # Lets the organizer know that their event was saved.
            # If the event is already published, changes take effect
            # immediately without needing administrator approval again.
            # Otherwise, displays a message about previewing the draft.
            messages.success(request, "Event saved. Published edits take effect immediately." if event.status == Event.Status.PUBLISHED else "Draft saved. Preview it before submitting for approval.")

            # Sends the organizer to the management page
            # for the event that was just saved.
            return redirect("organizer_event", pk=event.pk)

        # Catches any validation errors raised by our save_event function.
        except ValidationError as error:

            # Combines the error messages into one piece of text
            # and adds them to the form so the organizer can see
            # what needs to be corrected.
            # None means the error applies to the entire form.
            form.add_error(None, " ".join(error.messages))

    # Displays the event form along with the event's information
    # and any errors that need to be corrected.
    return render(request, "events/form.html", {"form": form, "event": event})


############################################# Managing Individual Events ##############################################
#######################################################################################################################

# Makes sure only approved organizers and administrators
# can access this page.
@organizer_required

# Displays the management page for a particular event,
# allowing organizers to manage and preview their event settings.
def organizer_event(request, pk):

    # Finds the event using its unique ID.
    # Returns a 404 error if the event cannot be found.
    event = get_object_or_404(Event, pk=pk)

    # Makes sure the user owns the event or has staff access
    # before displaying its management page.
    check_event_owner(request.user, event)

    # Passes the event to our manage.html page,
    # where the organizer can manage their event.
    return render(request, "events/manage.html", {"event": event})


############################################# Event Actions ###########################################################
#######################################################################################################################

# Makes sure only approved organizers and administrators
# can access these event management actions.
@organizer_required

# Handles submitting events for approval, cancelling published
# events and permanently deleting unused drafts.
# action tells us which of these operations the user selected.
def event_action(request, pk, action):

    # Pulls the selected event from the database using its ID.
    # Returns a 404 error if the event does not exist.
    event = get_object_or_404(Event, pk=pk)

    # Makes sure the event belongs to the logged-in organizer
    # or that the user has staff access.
    check_event_owner(request.user, event)

    # Sets up a dictionary containing the information we want
    # to display on the confirmation page for each action.
    # Each action has a heading, description and button label.
    descriptions = {

        # Displays this message when an organizer wants to
        # submit an event for administrator approval.
        "submit": ("Submit for initial approval?", "An administrator will review this event before its first publication.", "Submit event"),

        # Displays this message when an organizer wants to
        # cancel a published event.
        # Existing RSVPs are kept, but no new registrations are allowed.
        "cancel": ("Cancel this event?", "Existing RSVPs will be retained. New registrations will be blocked.", "Cancel event"),

        # Displays this message when an organizer wants to
        # permanently delete an unused draft event.
        "delete": ("Permanently delete this draft?", "Only unused drafts can be deleted. This cannot be undone.", "Delete draft"),
    }

    # Pulls the heading, description and button label from
    # the dictionary based on the action selected by the user.
    title, description, button = descriptions[action]

    # Makes sure the selected action is only carried out
    # when the user submits the confirmation form.
    # Simply opening the page does not carry out the action.
    if request.method == "POST":

        # Attempts to carry out the selected action while
        # allowing us to handle any validation errors.
        try:

            # Checks if the organizer selected the submit option.
            if action == "submit":

                # Uses our submit_event function to send a draft
                # or previously rejected event for administrator approval.
                submit_event(request.user, pk)

            # Checks if the organizer selected the cancel option.
            elif action == "cancel":

                # Uses our cancel_event function to cancel the event
                # without deleting the event or its existing RSVPs.
                cancel_event(request.user, pk)

            # If the other two options were not selected,
            # the remaining supported action is deletion.
            else:

                # Uses our delete_draft function to permanently
                # remove an unused draft event from the database.
                delete_draft(request.user, pk)

            # Lets the user know that the selected action
            # was successfully completed.
            messages.success(request, "Event action completed.")

            # Sends the user back to the event management list.
            return redirect("organizer_events")

        # Catches any validation errors raised while
        # carrying out the selected action.
        except ValidationError as error:

            # Combines the error messages and lets the user
            # know why the action could not be completed.
            messages.error(request, " ".join(error.messages))

            # Sends the user back to the management page
            # for the event they were trying to change.
            return redirect("organizer_event", pk=pk)

    # Displays the confirmation page with the appropriate heading,
    # description and button based on the selected action.
    # reverse gets the event management page's URL,
    # allowing the user to go back without carrying out the action.
    return render(request, "confirm.html", {"title": title, "description": description, "button": button, "back_url": reverse("organizer_event", args=[pk])})


############################################## Administrator Event Review #############################################
#######################################################################################################################

# Makes sure only administrators can access the event review page.
@administrator_required

# Allows administrators to review events submitted by organizers
# and decide whether they should be published or rejected.
def event_review(request, pk):

    # Pulls the event being reviewed from the database using its ID.
    # Returns a 404 error if the event cannot be found.
    event = get_object_or_404(Event, pk=pk)

    # Sets up our review form, which allows the administrator
    # to select approve or reject and enter their comments.
    form = ReviewForm(request.POST or None)

    # Checks if the administrator submitted their decision
    # and whether the information entered is valid.
    if request.method == "POST" and form.is_valid():

        # Attempts to process the administrator's decision
        # while allowing us to handle any validation errors.
        try:

            # Passes the administrator's account, event ID,
            # decision and review notes to our review_event function.
            # This function handles the approval or rejection
            # and saves the review details to the database.
            review_event(request.user, pk, form.cleaned_data["decision"], form.cleaned_data["notes"])

            # Lets the administrator know that their decision was saved.
            messages.success(request, "Event review saved.")

            # Sends the administrator back to their dashboard.
            return redirect("admin_dashboard")

        # Catches any validation errors raised by our
        # review_event function.
        except ValidationError as error:

            # Adds the error to the form so the administrator
            # can see why the review could not be completed.
            form.add_error(None, error)

    # Displays the event review page along with the event's
    # information, the review form and any validation errors.
    return render(request, "events/review.html", {"event": event, "form": form})