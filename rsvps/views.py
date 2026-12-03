"""Public registration plus ownership-protected RSVP management pages."""
# Generate or read UUID references for RSVP records and form attempts.
import uuid
# Build a QR image in memory before returning it as a download.
from io import BytesIO

# Turn the RSVP UUID into a downloadable QR image.
import qrcode
# Use Django's saved messages to explain the result on the next page.
from django.contrib import messages
# Require a signed-in account before protected account pages run.
from django.contrib.auth.decorators import login_required
# Reuse Django's login/logout pages or redirect visitors to sign-in.
from django.contrib.auth.views import redirect_to_login
# Sign form-attempt data so a browser cannot silently change its event or session.
from django.core import signing
# Raise readable validation or permission errors through Django.
from django.core.exceptions import ValidationError
# Return HTTP pages/files and use the appropriate not-found response.
from django.http import Http404, HttpResponse
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import get_object_or_404, redirect, render
# Build a page address from its named URL instead of hard-coding a path.
from django.urls import reverse
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone
# Compare secrets safely or derive a secret using Django's keyed HMAC helper.
from django.utils.crypto import salted_hmac

# Bring in the project's Event definitions used by this file.
from events.models import Event
# Bring in the project's rate_limit definitions used by this file.
from portal.helpers import rate_limit
# Bring in the project's RSVPForm definitions used by this file.
from rsvps.forms import RSVPForm
# Bring in the project's RSVP definitions used by this file.
from rsvps.models import RSVP
# Bring in the project's authorize_rsvp, create_rsvp, delete_rsvp, update_rsvp definitions used by this file.
from rsvps.services import authorize_rsvp, create_rsvp, delete_rsvp, update_rsvp


# Choose the account or secret-protected guest address for an RSVP action.
def private_url(rsvp, token=None, action="detail"):
    # Use account ownership when this RSVP is linked to a registered user.
    if rsvp.attendee_user_id:
        # Build the named account route; the target view will require the matching logged-in owner.
        return reverse(f"rsvp_{action}", args=[rsvp.pk])
    # Build the named guest route using both the RSVP reference and separate private secret.
    return reverse(f"guest_{action}", args=[rsvp.pk, token])


# Display the event's conditional RSVP form and handle a signed form attempt.
def register(request, event_id):
    # Check the short public-registration rate limit before displaying or accepting this form.
    limited = rate_limit(request, "registration")
    # Return a temporary rate-limit response after too many requests in this window.
    if limited is not None:
        # Stop processing and return the HTTP 429 response prepared by the rate limiter.
        return limited
    # Load the requested permitted record, or return a not-found page if it does not exist.
    event = get_object_or_404(Event, pk=event_id, status=Event.Status.PUBLISHED)
    # Check the current login and access requirements before continuing this branch.
    if event.registration_access == Event.Access.LOGIN and not request.user.is_authenticated:
        # Send the visitor to login and keep this page as the return address.
        return redirect_to_login(request.get_full_path())
    # A signed per-form key binds this attempt to the event and current session.
    if not request.session.session_key:
        # Give this browser a server-side session before signing its form attempt.
        request.session.create()
    # Only process a submitted POST; a normal GET just displays this page.
    if request.method == "POST":
        # Read or create the signed form-attempt value used to stop accidental duplicate submits.
        submission = request.POST.get("submission", "")
    # Use this alternative when the preceding condition did not apply.
    else:
        # Read or create the signed form-attempt value used to stop accidental duplicate submits.
        submission = signing.dumps({"id": str(uuid.uuid4()), "event": event.pk, "session": request.session.session_key}, salt="rsvp-form")
    # Prefill the form's hidden signed attempt key without collecting any extra contact data.
    initial = {"submission": submission}
    # Check the current login and access requirements before continuing this branch.
    if request.user.is_authenticated:
        # Offer profile values as a prefill; the conditional form still removes disabled contact fields.
        initial.update({"attendee_name": request.user.get_full_name(), "email_snapshot": request.user.email, "whatsapp_e164": request.user.phone})
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = RSVPForm(request.POST or None, event=event, initial=initial)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Verify the form signature and its two-hour expiry before trusting its contents.
            attempt = signing.loads(submission, salt="rsvp-form", max_age=7200)
            # Reject a signed form bound to a different event or browser session.
            if attempt["event"] != event.pk or attempt["session"] != request.session.session_key:
                # Reject the signed form because its event or browser session does not match.
                raise signing.BadSignature
            # Read the signed attempt's ID as a UUID, rejecting malformed values.
            submission_key = uuid.UUID(attempt["id"])
            # Keep only recent consumed form references in this browser's session.
            # This is replay protection, not a record of cancelled registrations.
            now = timezone.now().timestamp()
            # Read the recent used form references from this browser's session.
            attempts = request.session.get("rsvp_attempts", {})
            # Keep only used-form references from the last two hours; do not store cancellation history.
            attempts = {key: value for key, value in attempts.items() if now - value["time"] < 7200}
            # Check whether this browser has already used this exact form attempt.
            previous = attempts.get(str(submission_key))
            # Reject replay of an already-used form if its earlier reservation has since been deleted.
            if previous and not RSVP.objects.filter(pk=previous["rsvp"]).exists():
                # Stop the invalid operation and report this specific explanation to its caller.
                raise ValidationError("That form was already used. Reload the page for a fresh registration.")
            # HMAC produces a secret without persisting a raw guest token in a session.
            guest_token = salted_hmac("guest-management", request.session.session_key + str(submission_key), algorithm="sha256").hexdigest()
            # Allocate one seat and create the RSVP inside the event's database transaction.
            rsvp = create_rsvp(event.pk, request.user, form.cleaned_data, submission_key, guest_token)
            # Remember the successful form's RSVP reference and time, without saving its raw secret.
            attempts[str(submission_key)] = {"rsvp": str(rsvp.pk), "time": now}
            # Save the recent form references; this map contains no raw guest secret.
            request.session["rsvp_attempts"] = attempts
            # Save a success message for the page displayed after this action.
            messages.success(request, "Your RSVP is confirmed. No email or WhatsApp delivery is promised.")
            # Send the browser to private_url(rsvp, guest_token) after processing the request.
            return redirect(private_url(rsvp, guest_token))
        # Treat an expired, tampered or malformed form key as an unusable form attempt.
        except (signing.BadSignature, KeyError, ValueError):
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error(None, "This form expired. Reload the page to start a fresh registration.")
        # Show the service validation problem through the form or page message.
        except ValidationError as error:
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error(None, error)
    # Render the Django template 'rsvps/register.html' with this view's page data.
    return render(request, "rsvps/register.html", {"event": event, "form": form})


# Require a signed-in user before Django runs this view.
@login_required
# Display only registrations belonging to the signed-in account.
def my_rsvps(request):
    # Deleted RSVPs have no history row to display here.
    rows = request.user.rsvps.select_related("event", "event__category")
    # Render the Django template 'rsvps/list.html' with this view's page data.
    return render(request, "rsvps/list.html", {"rsvps": rows})


# Load the RSVP and verify the supplied account or guest credential.
def get_owned_rsvp(request, pk, token):
    # Load this RSVP and its event before performing the ownership check below.
    rsvp = get_object_or_404(RSVP.objects.select_related("event"), pk=pk)
    # Verify RSVP ownership before using or changing its private details.
    authorize_rsvp(request.user, rsvp, token)
    # Return the existing or newly saved RSVP to the calling view.
    return rsvp


# Handle authorized RSVP details, editing, deletion and QR downloads.
def manage(request, pk, token=None, action="detail"):
    # Limit repeated private-management requests, including guesses at secret URLs.
    limited = rate_limit(request, "guest-management", limit=80)
    # Return a temporary rate-limit response after too many requests in this window.
    if limited is not None:
        # Stop processing and return the HTTP 429 response prepared by the rate limiter.
        return limited
    # Account links redirect to sign-in; guessing a UUID never grants access.
    if token is None and not request.user.is_authenticated:
        # Send the visitor to login and keep this page as the return address.
        return redirect_to_login(request.get_full_path())
    # Keep the requested RSVP record for the current authorized operation.
    rsvp = get_owned_rsvp(request, pk, token)
    # Build the current RSVP's correctly protected confirmation address.
    detail_url = private_url(rsvp, token)
    # Select the requested qr action without changing the other workflows.
    if action == "qr":
        # Only generate a QR when this event has QR confirmation enabled.
        if not rsvp.event.qr_confirmation_enabled:
            # Return HTTP 404 because the requested resource is unavailable.
            raise Http404("QR confirmation is disabled for this event.")
        # Create an in-memory file for the QR PNG image.
        output = BytesIO()
        # The image encodes exactly the RSVP UUID, without any private secret.
        qrcode.make(str(rsvp.pk)).save(output, format="PNG")
        # Return the generated bytes with the correct PNG content type.
        response = HttpResponse(output.getvalue(), content_type="image/png")
        # Choose an inline image preview or a downloadable image attachment.
        disposition = "inline" if request.GET.get("inline") == "1" else "attachment"
        # Set this response header to control downloads, caching or private-page exposure.
        response["Content-Disposition"] = f'{disposition}; filename="ug-rsvp-{rsvp.pk}.png"'
        # Return the completed HTTP page/file response to the browser.
        return response
    # Select the requested delete action without changing the other workflows.
    if action == "delete":
        # Only process a submitted POST; a normal GET just displays this page.
        if request.method == "POST":
            # Delete an authorized RSVP and release its seat inside the event transaction.
            delete_rsvp(request.user, rsvp.pk, token)
            # Save a success message for the page displayed after this action.
            messages.success(request, "Your RSVP was permanently deleted and its seat released.")
            # Send the browser to 'my_rsvps' if request.user.is_authenticated else 'catalog' after processing the request.
            return redirect("my_rsvps" if request.user.is_authenticated else "catalog")
        # Render the Django template 'confirm.html' with this view's page data.
        return render(request, "confirm.html", {
            # Pass this confirmation or form page's heading to the shared template.
            "title": "Permanently delete this RSVP?",
            # Pass the explanation of this action to the shared confirmation/form template.
            "description": "This removes your reservation, private link and QR reference. Registering later creates a new RSVP if seats are available.",
            # Pass the deletion button label and the safe return link to the confirmation page.
            "button": "Delete my RSVP", "back_url": detail_url,
        })
    # Select the requested edit action without changing the other workflows.
    if action == "edit":
        # Prefill the edit form with this RSVP's stored name, contact snapshots and preference.
        initial = {"attendee_name": rsvp.attendee_name, "email_snapshot": rsvp.email_snapshot, "whatsapp_e164": rsvp.whatsapp_e164, "whatsapp_checkbox_submitted": rsvp.whatsapp_checkbox_submitted}
        # Build the form using submitted POST values, or leave it unbound for a normal GET.
        form = RSVPForm(request.POST or None, event=rsvp.event, rsvp=rsvp, initial=initial)
        # Process this POST only after Django confirms the submitted form is valid.
        if request.method == "POST" and form.is_valid():
            # Handle the expected failure below so an invalid request gets a useful response.
            try:
                # Update an authorized RSVP without changing its original captured field set.
                update_rsvp(request.user, rsvp.pk, form.cleaned_data, token)
                # Save a success message for the page displayed after this action.
                messages.success(request, "Your RSVP details were updated.")
                # Send the browser to detail_url after processing the request.
                return redirect(detail_url)
            # Show the service validation problem through the form or page message.
            except ValidationError as error:
                # Attach this explanation to the form so the visitor can correct the submission.
                form.add_error(None, error)
        # Render the Django template 'form.html' with this view's page data.
        return render(request, "form.html", {"title": "Update your RSVP", "form": form, "button": "Save RSVP details"})
    # Render the Django template 'rsvps/detail.html' with this view's page data.
    return render(request, "rsvps/detail.html", {
        # Pass the authorized RSVP and whether this confirmation needs guest-link instructions.
        "rsvp": rsvp, "is_guest": not rsvp.attendee_user_id,
        # Build this authorized guest's complete private management URL for copying.
        "management_url": request.build_absolute_uri(detail_url),
        # Build the correctly protected address for editing this RSVP.
        "edit_url": private_url(rsvp, token, "edit"),
        # Build the protected address of this RSVP's deletion confirmation.
        "delete_url": private_url(rsvp, token, "delete"),
        # Build the protected address for this RSVP's QR preview or download.
        "qr_url": private_url(rsvp, token, "qr"),
    })
