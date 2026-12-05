                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's error handling tools, which allow us to stop
# users from performing actions they are not allowed to do
# or from submitting information that does not meet our requirements.
from django.core.exceptions import PermissionDenied, ValidationError

# Allows us to group database operations together, making sure
# the changes are either all saved or reversed if something goes wrong.
from django.db import transaction

# Gives us access to the current date and time, which we use
# to check event dates and keep track of when events are reviewed.
from django.utils import timezone

# Pulls in our Event model, which gives us access to the
# events stored in our database.
from events.models import Event

#######################################################################################################################
#######################################################################################################################


########################################### Event Ownership ###########################################################
#######################################################################################################################


# Checks whether the user is allowed to manage the selected event.
def check_event_owner(user, event):

    # Checks if the user does not have staff access and
    # their ID does not match the ID of the event's organizer.
    # This allows staff members to manage events while restricting
    # regular organizers to their own events.
    if not user.is_staff and event.organizer_id != user.pk:

        # Stops the user from managing an event that does not
        # belong to them and returns a 403 access denied error.
        raise PermissionDenied("You can only manage your own events.")


########################################### Saving Event Details ######################################################
#######################################################################################################################


# Groups the database operations in this function together,
# allowing us to temporarily lock the event while making changes.
@transaction.atomic

# Handles the creation of new events and updates to existing events.
# event_id is optional since a new event does not have an ID as yet.
def save_event(user, cleaned_data, event_id=None):

    # Checks if an event ID was provided, which tells us
    # whether we are updating an existing event.
    if event_id:

        # Pulls the event from the database using its unique ID
        # and temporarily locks it while we make changes.
        # This helps prevent conflicting updates from happening
        # at the same time.
        event = Event.objects.select_for_update().get(pk=event_id)

        # Makes sure the user is allowed to manage this event.
        check_event_owner(user, event)

        # Checks if the event is waiting to be reviewed
        # or has already been cancelled.
        if event.status in [Event.Status.PENDING, Event.Status.CANCELLED]:

            # Stops the organizer from editing an event
            # that is pending approval or has been cancelled.
            raise ValidationError("Pending or cancelled events cannot be edited.")

    # If no event ID was provided, we are creating a new event.
    else:

        # Sets up a new event and assigns the logged-in user
        # as the organizer responsible for it.
        event = Event(organizer=user)

    # Goes through each field and its value from the validated
    # event form, such as title, venue, description and capacity.
    for field, value in cleaned_data.items():

        # Uses setattr to assign each value to its corresponding
        # event field instead of updating each field individually.
        # For example, if the field is title, it updates event.title.
        setattr(event, field, value)

    # Runs Django's model validation along with our own checks,
    # such as making sure the event ends after it starts
    # and registration closes by the event's starting time.
    event.full_clean()

    # Checks if we are updating an existing event and whether
    # its new capacity is lower than the number of existing RSVPs.
    if event.pk and event.capacity < event.rsvps.count():

        # Prevents the organizer from reducing the event's capacity
        # below the number of people who have already registered.
        # For example, if 80 people registered, the capacity
        # cannot be reduced to 50.
        raise ValidationError("Capacity cannot be lower than the existing RSVP count.")

    # Saves the new event or updated event details to the database.
    event.save()

    # Passes back the saved event so it can be used elsewhere
    # in our Events Portal.
    return event


########################################### Submitting Events #########################################################
#######################################################################################################################

# Keeps the database operations together and allows us to
# temporarily lock the event while submitting it for approval.
@transaction.atomic

# Allows organizers to submit their draft or previously
# rejected events for an administrator to review.
def submit_event(user, event_id):

    # Pulls the event from the database using its ID and
    # temporarily locks it while we process the submission.
    event = Event.objects.select_for_update().get(pk=event_id)

    # Makes sure the user is allowed to manage this event.
    check_event_owner(user, event)

    # Checks if the event is neither a draft nor a previously
    # rejected event.
    if event.status not in [Event.Status.DRAFT, Event.Status.REJECTED]:

        # Stops events that are already pending, published
        # or cancelled from being submitted for approval.
        raise ValidationError("Only a draft or rejected event can be submitted.")

    # Compares the event's starting time with the current
    # date and time to see if the event has already started.
    if event.starts_at <= timezone.now():

        # Prevents the organizer from submitting an event
        # that is already scheduled to have started.
        raise ValidationError("Choose a future event start time before submitting.")

    # Checks the event's information again before allowing
    # it to be submitted for approval.
    event.full_clean()

    # Changes the event's status to pending, letting us know
    # that it is now waiting for an administrator to review it.
    event.status = Event.Status.PENDING

    # Clears any previous review notes, such as the reason
    # why an earlier submission was rejected.
    event.review_notes = ""

    # Saves the event's new status and clears its previous
    # review notes in the database.
    event.save()


############################################ Reviewing Events #########################################################
#######################################################################################################################

# Keeps the review operations together and temporarily
# locks the event while the administrator makes a decision.
@transaction.atomic

# Allows administrators to approve or reject events that
# organizers have submitted for publication.
def review_event(user, event_id, decision, notes):

    # Checks if the user does not have staff access.
    if not user.is_staff:

        # Stops users without staff access from approving
        # or rejecting events.
        raise PermissionDenied

    # Pulls the submitted event from the database and temporarily
    # locks it to prevent conflicting review decisions.
    event = Event.objects.select_for_update().get(pk=event_id)

    # Checks if the event is no longer waiting to be reviewed.
    if event.status != Event.Status.PENDING:

        # Prevents an administrator from reviewing an event
        # that is no longer pending.
        raise ValidationError("This event is no longer awaiting review.")

    # Checks if the administrator is trying to approve
    # an event whose starting time has already passed or been reached.
    if decision == "approve" and event.starts_at <= timezone.now():

        # Prevents an event from being published if it
        # has already started.
        raise ValidationError("An event that has already started cannot be published.")

    # Changes the event's status to published if the administrator
    # selected approve, otherwise changes it to rejected.
    # Published events can be displayed on our public Events Portal.
    event.status = Event.Status.PUBLISHED if decision == "approve" else Event.Status.REJECTED

    # Keeps track of which administrator reviewed the event.
    event.initial_reviewer = user

    # Stores the current date and time to keep track of
    # when the administrator made their decision.
    event.initial_reviewed_at = timezone.now()

    # Stores the administrator's comments explaining their decision.
    event.review_notes = notes

    # Saves the event's approval status, reviewing administrator,
    # review date and comments to the database.
    event.save()


############################################ Canceling Events #########################################################
#######################################################################################################################

# Keeps the database operations together and temporarily
# locks the event while its status is being changed.
@transaction.atomic

# Allows an event to be cancelled without deleting the event
# or removing the RSVPs of people who already registered.
def cancel_event(user, event_id):

    # Pulls the event from the database using its ID and
    # temporarily locks it while we process the cancellation.
    event = Event.objects.select_for_update().get(pk=event_id)

    # Makes sure the user is allowed to manage this event.
    check_event_owner(user, event)

    # Checks if the event has not been published.
    if event.status != Event.Status.PUBLISHED:

        # Prevents draft, pending, rejected or already
        # cancelled events from being cancelled through this function.
        raise ValidationError("Only a published event can be cancelled.")

    # Changes the event's status to cancelled without deleting
    # the event or its existing RSVPs.
    # This stops new registrations while allowing us to keep
    # the information of those who already registered.
    event.status = Event.Status.CANCELLED

    # Saves the event's cancelled status to the database.
    event.save()


############################################ Deleting Draft Events ####################################################
#######################################################################################################################

# Keeps the database checks and deletion together,
# allowing us to lock the event until the operation is finished.
@transaction.atomic

# Allows an unused draft event to be permanently removed
# from our database.
def delete_draft(user, event_id):

    # Pulls the event from the database using its ID and
    # temporarily locks it while we check if it can be deleted.
    event = Event.objects.select_for_update().get(pk=event_id)

    # Makes sure the user is allowed to manage this event.
    check_event_owner(user, event)

    # Checks if the event is not a draft or if there are
    # people who have already registered for it.
    # exists() checks whether the event has any RSVPs.S
    if event.status != Event.Status.DRAFT or event.rsvps.exists():

        # Prevents the event from being permanently deleted
        # unless it is a draft with no existing registrations.
        raise ValidationError("Only an unused draft can be permanently deleted.")

    # Permanently removes the draft event from the database
    # after it has passed all the checks above.
    event.delete()