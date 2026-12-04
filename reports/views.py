                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Python's CSV tools, which allow us to export event
# registration information into files that can be opened in Excel.
import csv

# Pulls in Python's logging tools, which allow us to keep track
# of activities such as users downloading registration reports.
import logging

# Count allows us to calculate totals, such as the number of RSVPs.
# Q allows us to combine different search and filtering conditions.
from django.db.models import Count, Q

# Allows us to send HTTP responses back to the user's browser,
# including downloadable CSV files.
from django.http import HttpResponse

# Allows us to pull information from the database, return a 404
# error if the information cannot be found and display HTML pages.
from django.shortcuts import get_object_or_404, render

# Gives us access to organizer requests submitted by registered users.
from accounts.models import OrganizerRequest

# Gives us access to the events and event categories
# stored in our database.
from events.models import Event, EventCategory

# Pulls in our function that checks whether a user owns
# an event or has staff access to manage it.
from events.services import check_event_owner

# Pulls in our existing event filtering function so we can
# reuse the same search, category and date filters in our reports.
from events.views import filtered_events

# Pulls in our access checks, which restrict certain pages
# to approved organizers and administrators.
from portal.helpers import administrator_required, organizer_required

# Gives us access to the RSVP information stored in our database.
from rsvps.models import RSVP

# Sets up a logger specifically for RSVP exports.
# This allows us to keep track of who downloads registration
# reports and how many registrations were exported.
logger = logging.getLogger("rsvps.exports")


############################################ Event Access for Reports #########################################################
###############################################################################################################################

# Determines which events a user is allowed to access
# when viewing reports or exporting registration information.
def authorized_events(user):

    # Pulls the events from the database along with their
    # categories and organizers.
    # select_related() helps reduce the number of separate
    # database requests needed to access this information.
    queryset = Event.objects.select_related("category", "organizer")

    # Checks if the user does not have staff access.
    if not user.is_staff:

        # Only keeps events that belong to the user.
        # This prevents regular organizers from accessing
        # reports for events belonging to other organizers.
        queryset = queryset.filter(organizer=user)

    # Passes back the events the user is allowed to access.
    # Administrators can access all events, while regular
    # organizers can only access their own.
    return queryset


############################################ Reporting Dashboard ##############################################################
###############################################################################################################################

# Makes sure only approved organizers and administrators
# can access the reporting dashboard.
@organizer_required

# Displays event statistics, including the number of registrations,
# remaining seats, event capacity and registration sources.
def dashboard(request):

    # Pulls the events the logged-in user is allowed to access
    # and applies their selected search, category and date filters.
    events = filtered_events(request, authorized_events(request.user))

    # Pulls the event status selected by the user from the URL.
    # Uses an empty string if no status was selected.
    status = request.GET.get("status", "")

    # Checks if the selected status is one of our existing
    # event statuses, such as published, pending or cancelled.
    if status in Event.Status.values:

        # Only keeps events matching the selected status.
        events = events.filter(status=status)

    # Pulls the ID of the event selected by the user.
    # Uses an empty string if no particular event was selected.
    event_id = request.GET.get("event", "")

    # Checks if the event ID contains only digits,
    # since our events are identified using numerical IDs.
    if event_id.isdigit():

        # Only keeps the selected event if it is among
        # the events the user is already allowed to access.
        events = events.filter(pk=event_id)

    # Adds extra information to each event by calculating
    # its total registrations, guest registrations and
    # registrations made through user accounts.
    events = events.annotate(

        # Counts the total number of existing RSVPs for each event.
        rsvp_total=Count("rsvps"),

        # Counts only RSVPs made by guests who registered
        # without logging into an account.
        guest_total=Count("rsvps", filter=Q(rsvps__registration_source="GUEST")),

        # Counts only RSVPs made by users who registered
        # through their accounts.
        account_total=Count("rsvps", filter=Q(rsvps__registration_source="ACCOUNT")),
    )

    # Converts the events pulled from the database into a Python list
    # so we can work with them and calculate additional information.
    rows = list(events)

    # Goes through each event in our filtered list.
    for event in rows:

        # Calculates how many seats are still available by subtracting
        # the number of RSVPs from the event's maximum capacity.
        # For example, if capacity is 100 and 75 people registered,
        # there are 25 seats remaining.
        # max(0, ...) prevents a negative number from being displayed.
        event.seats_left = max(0, event.capacity - event.rsvp_total)

        # Calculates the percentage of the event's capacity
        # that has already been reserved.
        # For example, 75 registrations out of 100 seats gives us 75%.
        # round(..., 1) rounds the percentage to one decimal place.
        # This measures registrations rather than actual attendance.
        event.occupancy = round(event.rsvp_total / event.capacity * 100, 1)

    # Makes a copy of the filters currently selected by the user.
    # This allows us to use the same filters when downloading a CSV.
    export_query = request.GET.copy()

    # Displays our reporting dashboard and passes the information
    # needed to show the event statistics and filtering options.
    return render(request, "reports/dashboard.html", {

        # Passes the filtered list of events and adds together
        # the number of RSVPs across all events in that list.
        "events": rows, "total_rsvps": sum(event.rsvp_total for event in rows),

        # Adds together the maximum capacity of all filtered events.
        # For example, events with capacities of 100 and 50
        # would have a combined capacity of 150.
        "total_capacity": sum(event.capacity for event in rows),

        # Adds together the number of guest registrations
        # across all filtered events.
        "guest_total": sum(event.guest_total for event in rows),

        # Passes all event categories and available event statuses
        # to the page so users can select them when filtering reports.
        "categories": EventCategory.objects.all(), "statuses": Event.Status.choices,

        # Converts the selected filters into a format that can be
        # included in the CSV download URL.
        # This allows the downloaded report to use the same filters
        # as the reporting dashboard.
        "export_query": export_query.urlencode(),
    })


############################################ Event Registrants ##############################################################
###############################################################################################################################


# Makes sure only approved organizers and administrators
# can access the registrants page.
@organizer_required

# Displays the people who have registered for a particular event.
# pk is the unique numerical ID of the selected event.
def registrants(request, pk):

    # Pulls the selected event from the database using its ID.
    # Returns a 404 error if the event cannot be found.
    event = get_object_or_404(Event, pk=pk)

    # Makes sure the event belongs to the logged-in organizer
    # or that the user has staff access before allowing them
    # to view the registration information.
    check_event_owner(request.user, event)

    # Pulls all existing RSVPs connected to the selected event.
    rows = event.rsvps.all()

    # Pulls the search term entered by the user.
    # Removes spaces from the beginning and end of the search term
    # and limits it to 150 characters.
    search = request.GET.get("q", "").strip()[:150]

    # Checks if the user entered something in the search bar.
    if search:

        # Searches the event's RSVPs for names or email addresses
        # containing the search term, regardless of letter case.
        # The | symbol means OR, so either the attendee's name
        # or their collected email address can match the search.
        rows = rows.filter(Q(attendee_name__icontains=search) | Q(email_snapshot__icontains=search))

    # Displays the registrants page along with the selected
    # event and the registration information matching the search.
    return render(request, "reports/registrants.html", {"event": event, "rsvps": rows})


############################################ CSV Security #####################################################################
###############################################################################################################################
# Helps protect our CSV files against CSV injection.
# CSV injection occurs when information entered by a user
# is interpreted as a formula instead of ordinary text
# when the file is opened in spreadsheet software.
def csv_value(value):

    # Converts the value into text before we export it.
    # If the value is None, we use an empty string instead
    # of displaying the word "None" in the spreadsheet.
    text = "" if value is None else str(value)

    # Checks whether the text begins with characters that
    # spreadsheet software may interpret as a formula.
    # lstrip() removes leading spaces for this check so they
    # cannot easily be used to hide a formula.
    # Also checks for tabs, carriage returns and newlines
    # at the beginning of the original text.
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):

        # Adds an apostrophe to the beginning of the value
        # to help spreadsheet software treat it as ordinary text
        # instead of trying to execute it as a formula.
        text = "'" + text

    # Passes back the prepared text so it can be written
    # into our CSV file.
    return text


############################################ Exporting Registration Reports ###################################################
###############################################################################################################################

# Makes sure only approved organizers and administrators
# can download registration reports.
@organizer_required

# Allows users to download registration information as a CSV file.
# Organizers can only export information for their own events,
# while administrators can export information across all events.
def export_csv(request):

    # Pulls the events the user is allowed to access and
    # applies their selected search, category and date filters.
    events = filtered_events(request, authorized_events(request.user))

    # Pulls the ID of the event selected for the CSV export.
    # Uses an empty string if no particular event was selected.
    event_id = request.GET.get("event", "")

    # Checks if the selected event ID contains only digits.
    if event_id.isdigit():

        # Makes sure the selected event exists within the events
        # the user is already allowed to access and has filtered.
        # Returns a 404 error if the event cannot be found.
        # This helps prevent organizers from downloading another
        # organizer's registration information by changing the URL.
        get_object_or_404(events, pk=event_id)

        # Only keeps the selected event for the CSV export.
        events = events.filter(pk=event_id)

    # Pulls the event status selected by the user.
    status = request.GET.get("status", "")

    # Checks if the selected status matches one of our
    # existing event status options.
    if status in Event.Status.values:

        # Only keeps events matching the selected status.
        events = events.filter(status=status)

    # Pulls all RSVPs belonging to the events that passed
    # our access checks and filtering requirements.
    # select_related("event") gives us access to the related
    # event information without making separate database requests
    # for each RSVP.
    rows = RSVP.objects.filter(event__in=events).select_related("event")

    # Creates an HTTP response containing CSV information
    # rather than an ordinary HTML page.
    # UTF-8 allows us to include different text characters.
    response = HttpResponse(content_type="text/csv; charset=utf-8")

    # Tells the browser to download the response as a file
    # instead of simply displaying its contents on the page.
    # Sets the downloaded file's name to ug-event-registrations.csv.
    response["Content-Disposition"] = 'attachment; filename="ug-event-registrations.csv"'

    # Adds a UTF-8 marker at the beginning of the CSV file.
    # This helps spreadsheet applications such as Microsoft Excel
    # recognize the correct text encoding.
    response.write("\ufeff")

    # Sets up Python's CSV writer, which allows us to write
    # information into the downloadable response while properly
    # handling commas, quotation marks and other special characters.
    writer = csv.writer(response)

    # Writes the column headings for our registration report.
    # WhatsApp numbers and private guest management tokens
    # are intentionally excluded to protect private information.
    writer.writerow(["Event ID", "Event", "Event status", "RSVP UUID", "Full name", "Collected email", "Source", "Registered at (UTC)"])

    # Sets up a counter starting at zero so we can keep track
    # of how many registrations are included in the CSV file.
    count = 0

    # Goes through each RSVP belonging to the selected events.
    # iterator() allows us to process the registrations without
    # keeping the entire queryset of RSVP objects in memory.
    for rsvp in rows.iterator():

        # Writes each attendee's registration information
        # as a separate row in the CSV file.
        # Passes every value through our csv_value() function
        # to help protect the spreadsheet against CSV injection.
        writer.writerow([csv_value(value) for value in [

            # Includes the event's ID, title, current status
            # and the reservation's unique UUID.
            # The UUID identifies the RSVP but does not contain
            # the separate private guest management token.
            rsvp.event_id, rsvp.event.title, rsvp.event.status, rsvp.pk,

            # Includes the attendee's full name, collected email,
            # registration source and the date and time they registered.
            # registration_source tells us whether they registered
            # as a guest or through an account.
            # isoformat() converts the registration date and time
            # into a standard text format.
            rsvp.attendee_name, rsvp.email_snapshot, rsvp.registration_source, rsvp.registered_at.isoformat(),
        ]])

        # Increases the counter by one after writing each
        # registration to the CSV file.
        count += 1

    # Writes a message to our application logs containing
    # the ID of the user who downloaded the report and
    # the total number of registrations exported.
    # We do not include attendee names, contact information
    # or private guest tokens in this log message.
    logger.info("CSV export by user ID %s: %s registration rows.", request.user.pk, count)

    # Sends the completed CSV response back to the browser
    # so the user can download the registration report.
    return response


############################################# Administration Dashboard ########################################################
###############################################################################################################################

# Makes sure only administrators can access this dashboard.
@administrator_required

# Displays an overview of our Events Portal, including
# event statistics, registration totals and requests
# waiting for administrator approval.
def admin_dashboard(request):

    # Displays our administrator dashboard and passes
    # the information needed to show the different statistics
    # and items waiting to be reviewed.
    return render(request, "reports/admin.html", {

        # Counts the total number of events and existing RSVPs
        # stored in our database.
        # These are registration figures, not actual attendance figures.
        "event_total": Event.objects.count(), "rsvp_total": RSVP.objects.count(),

        # Pulls all events that are waiting to be approved
        # or rejected by an administrator.
        # Also pulls the organizer connected to each event.
        "pending_events": Event.objects.filter(status=Event.Status.PENDING).select_related("organizer"),

        # Pulls all organizer requests that are still waiting
        # for an administrator to approve or reject them.
        # Also pulls the account of the user who submitted each request.
        "pending_requests": OrganizerRequest.objects.filter(status=OrganizerRequest.Status.PENDING).select_related("requester"),

        # Counts how many events and RSVPs belong to each category.
        # distinct=True prevents an event from being counted
        # multiple times when it has multiple RSVPs.
        # For example, one sports event with 50 RSVPs should
        # count as one event and 50 registrations.
        "category_counts": EventCategory.objects.annotate(event_total=Count("events", distinct=True), rsvp_total=Count("events__rsvps")),

        # Groups all events according to their current status
        # and counts how many events belong to each group.
        # For example, 5 published, 3 pending and 2 draft events.
        # order_by("status") arranges the results by status.
        "status_counts": Event.objects.values("status").annotate(total=Count("pk")).order_by("status"),
    })