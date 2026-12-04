
                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Django's messaging tools, which allow us to let users
# know whether an action was successful or if something went wrong.
from django.contrib import messages

# Allows us to automatically log users into their accounts
# after they have successfully signed up.
from django.contrib.auth import login

# Allows us to restrict certain pages to users who are logged in.
from django.contrib.auth.decorators import login_required

# Gives us access to Django's groups, which allow us to manage
# what users are allowed to do, such as creating events as organizers.
from django.contrib.auth.models import Group

# Allows us to raise an error when an action does not meet
# the requirements of our system.
from django.core.exceptions import ValidationError

# Allows us to carry out several database operations together,
# making sure they either all succeed or are all reversed if one fails.
from django.db import transaction

# Pulls in Django's shortcuts, which allow us to find information
# in the database, send users to another page and display HTML pages.
from django.shortcuts import get_object_or_404, redirect, render

# Allows us to get the current date and time, which we use
# to keep track of when organizer requests are reviewed.
from django.utils import timezone

# Pulls in our existing forms for requesting organizer access,
# updating profiles, reviewing requests and creating accounts.
from accounts.forms import OrganizerRequestForm, ProfileForm, ReviewForm, SignUpForm

# Pulls in our models, which give us access to registered
# user accounts and their organizer requests.
from accounts.models import OrganizerRequest, User

# Pulls in our own functions, which allow us to restrict pages
# to administrators and limit how often someone can make requests.
from portal.helpers import administrator_required, rate_limit

#######################################################################################################################
#######################################################################################################################

# Handles the process of creating a new account on our Events Portal.
def signup(request):

    # Uses our rate_limit function to limit repeated sign-up requests to 30 within the time period set by the function.
    # This helps prevent someone from flooding our system with requests.
    limited = rate_limit(request, "signup", limit=30)

    # Checks if the person has exceeded the allowed number of requests.
    if limited is not None:

        # Stops the sign-up process and returns a response telling the person that they have made too many requests.
        return limited

    # Sets up our sign-up form using the information entered by the user, or displays an empty form if nothing was submitted.
    form = SignUpForm(request.POST or None)

    # Checks if the user submitted the form and if all the information entered passes the form's validation checks.
    if request.method == "POST" and form.is_valid():

        # Saves the user's account details to the database and passes back the newly created account.
        user = form.save()

        # Automatically logs the user into their new account,so they don't have to go to the login page after signing up.
        login(request, user)

        # Lets the user know that their account was successfully created.
        messages.success(request, "Your account is ready.")

        # Sends the user to our Events Portal catalog,where they can browse available events.
        return redirect("catalog")

    # Displays the sign-up form along with the page title and the text we want to show on the submit button.
    return render(request, "form.html", {"form": form, "title": "Create your account", "button": "Create account"})


# Makes sure the user is logged in before accessing their profile.
@login_required

# Allows users to view and update their own account details.
def profile(request):

    # Pulls the logged-in user's existing information into our profile form and accepts any changes they have submitted.request.user makes sure we are working with their own account.
    form = ProfileForm(request.POST or None, instance=request.user)

    # Checks if the user submitted the form and if the updated information is valid.
    if request.method == "POST" and form.is_valid():

        # Saves the user's updated profile details to the database,such as their first name, last name and phone number.
        form.save()

        # Lets the user know that their profile was successfully updated.
        messages.success(request, "Your profile has been updated.")

        # Sends the user back to their profile page.
        return redirect("profile")

    # Displays the profile page with the user's information and any errors that need to be corrected.
    return render(request, "accounts/profile.html", {"form": form})


# Makes sure the user is logged in before requesting organizer access.
@login_required

# Allows registered users to submit a request to become an organizer which would allow them to create and manage their own events.
def organizer_request(request):

    # Sets up our organizer request form, which collects the user's reason for wanting to become an organizer.
    form = OrganizerRequestForm(request.POST or None)

    # Checks if the user submitted the form and if the information entered is valid.
    if request.method == "POST" and form.is_valid():

        # Groups the database operations together to help prevent the same user from creating two pending requests at once.
        with transaction.atomic():

            # Pulls the logged-in user's account from the database using their unique ID and temporarily locks it.
            # This makes other operations trying to lock the same account wait until this transaction is finished.
            user = User.objects.select_for_update().get(pk=request.user.pk)

            # Checks if the user already has organizer access.
            if user.is_organizer:

                # Lets the user know they are already an organizer,so there is no need to submit another request.
                messages.info(request, "You already have organizer access.")

                # Sends the user to the page where organizers can view and manage their events.
                return redirect("organizer_events")

            # Checks the user's existing organizer requests to see if they already have one waiting to be reviewed.
            if user.organizer_requests.filter(status=OrganizerRequest.Status.PENDING).exists():

                # Adds an error to the form to prevent the user from submitting another request while one is pending.Note (None means the error applies to the entire form).
                form.add_error(None, "You already have a pending request.")

            # If the user does not have a pending request we can go ahead and create a new one.
            else:

                # Creates the organizer request without saving it to the database as yet, since we still need to connect it to the user who submitted it.
                application = form.save(commit=False)

                # Connects the request to the logged-in user's account allowing us to keep track of who submitted it.
                application.requester = user

                # Saves the organizer request to the database.Note (The request starts with a pending status by default).
                application.save()

                # Lets the user know their request was successfully submitted.
                messages.success(request, "Your organizer request has been submitted.")

                # Sends the user back to the organizer request page.
                return redirect("organizer_request")

    # Displays the organizer request page along with the form and the requests previously submitted by the logged-in user.
    return render(request, "accounts/organizer_request.html", {
        # Passes the form and the user's own request history,allowing them to keep track of their request statuses.
        "form": form, "applications": request.user.organizer_requests.all(),
    })


@administrator_required
# Let an administrator approve or reject a pending organizer request.
def review_organizer(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    application = get_object_or_404(OrganizerRequest, pk=pk)
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = ReviewForm(request.POST or None)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Keep these database writes together: either commit all of them or roll them back.
            with transaction.atomic():
                # Match the lock order used by the request-creation page.
                user = User.objects.select_for_update().get(pk=application.requester_id)
                # Lock and load this database record until the surrounding transaction ends.
                application = OrganizerRequest.objects.select_for_update().get(pk=pk)
                # Check that this record is in the correct workflow state for the requested action.
                if application.status != OrganizerRequest.Status.PENDING:
                    # Stop the invalid operation and report this specific explanation to its caller.
                    raise ValidationError("This request has already been reviewed.")
                # Read whether the validated administrator decision was approval.
                approved = form.cleaned_data["decision"] == "approve"
                # Record the request's status for this reviewed decision.
                application.status = OrganizerRequest.Status.APPROVED if approved else OrganizerRequest.Status.REJECTED
                # Record the request's reviewer for this reviewed decision.
                application.reviewer = request.user
                # Record the request's review notes for this reviewed decision.
                application.review_notes = form.cleaned_data["notes"]
                # Record the request's reviewed at for this reviewed decision.
                application.reviewed_at = timezone.now()
                # Save the organizer request and its current review state.
                application.save()
                # Grant organizer group membership only when the administrator approved the request.
                if approved:
                    # Reuse the existing matching record or create it once if it is missing.
                    group, unused = Group.objects.get_or_create(name="Organizers")
                    # Grant organizer membership through Django's group relation.
                    user.groups.add(group)
            # Save a success message for the page displayed after this action.
            messages.success(request, "Organizer request reviewed.")
            # Send the browser to 'admin_dashboard' after processing the request.
            return redirect("admin_dashboard")
        # Show the service validation problem through the form or page message.
        except ValidationError as error:
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error(None, error)
    # Render the Django template 'form.html' with this view's page data.
    return render(request, "form.html", {
        # Pass this confirmation or form page's heading to the shared template.
        "title": f"Review organizer request: {application.requester.get_full_name()}",
        # Pass the explanation of this action to the shared confirmation/form template.
        "description": application.reason, "form": form, "button": "Save decision",
    })
