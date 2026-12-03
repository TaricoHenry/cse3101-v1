"""Account pages and the administrator's organizer-access review."""
# Use Django's saved messages to explain the result on the next page.
from django.contrib import messages
# Start a Django-authenticated session after signup succeeds.
from django.contrib.auth import login
# Require a signed-in account before protected account pages run.
from django.contrib.auth.decorators import login_required
# Reuse Django user/group support instead of storing editable role strings.
from django.contrib.auth.models import Group
# Raise readable validation or permission errors through Django.
from django.core.exceptions import ValidationError
# Use Django transactions to keep related database checks and writes together.
from django.db import transaction
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import get_object_or_404, redirect, render
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone

# Bring in the project's OrganizerRequestForm, ProfileForm, ReviewForm, SignUpForm definitions used by this file.
from accounts.forms import OrganizerRequestForm, ProfileForm, ReviewForm, SignUpForm
# Bring in the project's OrganizerRequest, User definitions used by this file.
from accounts.models import OrganizerRequest, User
# Bring in the project's administrator_required, rate_limit definitions used by this file.
from portal.helpers import administrator_required, rate_limit


# Display signup and create an account only after a valid form submission.
def signup(request):
    # Basic rate limiting also covers repeated account-creation requests.
    limited = rate_limit(request, "signup", limit=30)
    # Return a temporary rate-limit response after too many requests in this window.
    if limited is not None:
        # Stop processing and return the HTTP 429 response prepared by the rate limiter.
        return limited
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = SignUpForm(request.POST or None)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Create the account from the validated signup form.
        user = form.save()
        # Start a Django login session for the newly created account.
        login(request, user)
        # Save a success message for the page displayed after this action.
        messages.success(request, "Your account is ready.")
        # Send the browser to 'catalog' after processing the request.
        return redirect("catalog")
    # Render the Django template 'form.html' with this view's page data.
    return render(request, "form.html", {"form": form, "title": "Create your account", "button": "Create account"})


# Require a signed-in user before Django runs this view.
@login_required
# Display and update the signed-in user's own profile.
def profile(request):
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = ProfileForm(request.POST or None, instance=request.user)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Save the fields that have passed Django's form validation.
        form.save()
        # Save a success message for the page displayed after this action.
        messages.success(request, "Your profile has been updated.")
        # Send the browser to 'profile' after processing the request.
        return redirect("profile")
    # Render the Django template 'accounts/profile.html' with this view's page data.
    return render(request, "accounts/profile.html", {"form": form})


# Require a signed-in user before Django runs this view.
@login_required
# Let a registered user ask an administrator for organizer access.
def organizer_request(request):
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = OrganizerRequestForm(request.POST or None)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Lock the user so two simultaneous requests cannot both become pending.
        with transaction.atomic():
            # Lock and load this database record until the surrounding transaction ends.
            user = User.objects.select_for_update().get(pk=request.user.pk)
            # Check whether this account already has approved organizer access.
            if user.is_organizer:
                # Save a info message for the page displayed after this action.
                messages.info(request, "You already have organizer access.")
                # Send the browser to 'organizer_events' after processing the request.
                return redirect("organizer_events")
            # Check for an existing matching record before creating or changing anything.
            if user.organizer_requests.filter(status=OrganizerRequest.Status.PENDING).exists():
                # Attach this explanation to the form so the visitor can correct the submission.
                form.add_error(None, "You already have a pending request.")
            # Use this alternative when the preceding condition did not apply.
            else:
                # Build the request object without saving until its owner has been assigned.
                application = form.save(commit=False)
                # Assign the request to the server-verified current account.
                application.requester = user
                # Save the organizer request and its current review state.
                application.save()
                # Save a success message for the page displayed after this action.
                messages.success(request, "Your organizer request has been submitted.")
                # Send the browser to 'organizer_request' after processing the request.
                return redirect("organizer_request")
    # Render the Django template 'accounts/organizer_request.html' with this view's page data.
    return render(request, "accounts/organizer_request.html", {
        # Pass the request form and only this account's organizer-request history to the template.
        "form": form, "applications": request.user.organizer_requests.all(),
    })


# Require administrator access before running this page.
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
