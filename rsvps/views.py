# Zakariya Bacchus
# Summary: Views for public/account RSVP registration, My RSVPs, and ownership-protected management (detail, edit, delete, QR PNG).
# Note: Uses signed form attempts + session replay tracking to prevent double-booking, derives guest tokens via salted_hmac, and encodes only the UUID in QR codes.
"""Public registration plus ownership-protected RSVP management pages."""
import uuid
from io import BytesIO

import qrcode
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core import signing
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac

from events.models import Event
from portal.helpers import rate_limit
from rsvps.forms import RSVPForm
from rsvps.models import RSVP
from rsvps.services import check_rsvp_auth, del_rsvp_booking, edit_rsvp_info, save_new_rsvp


# Build the right management URL: account route for logged-in RSVPs, or token-protected guest route
def get_priv_url(rsvp, token=None, action="detail"):
    if rsvp.attendee_user_id:
        return reverse(f"rsvp_{action}", args=[rsvp.pk])
    return reverse(f"guest_{action}", args=[rsvp.pk, token])


# Handle GET (show conditional RSVP form) and POST (validate signed attempt, book seat, redirect to confirmation)
def rsvp_reg_page(request, event_id):
    # Rate-limit registration requests to slow down spam/bot floods
    limited = rate_limit(request, "registration")
    if limited is not None:
        return limited
    # Only published events can accept RSVPs
    event = get_object_or_404(Event, pk=event_id, status=Event.Status.PUBLISHED)
    # Bounce anonymous visitors to login if the event is marked login-required
    if event.registration_access == Event.Access.LOGIN and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    # Ensure the browser has a session key so we can bind the signed form attempt to it
    if not request.session.session_key:
        request.session.create()
    # On POST, read the existing signed attempt token from the form; on GET, mint a fresh one
    if request.method == "POST":
        submission = request.POST.get("submission", "")
    else:
        submission = signing.dumps({"id": str(uuid.uuid4()), "event": event.pk, "session": request.session.session_key}, salt="rsvp-form")
    initial = {"submission": submission}
    # Prefill name/email/phone for signed-in users (RSVPForm will still strip disabled fields)
    if request.user.is_authenticated:
        initial.update({"attendee_name": request.user.get_full_name(), "email_snapshot": request.user.email, "whatsapp_e164": request.user.phone})
    form = RSVPForm(request.POST or None, event=event, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            # Verify signature, 2-hour expiry, matching event, and matching browser session
            attempt = signing.loads(submission, salt="rsvp-form", max_age=7200)
            if attempt["event"] != event.pk or attempt["session"] != request.session.session_key:
                raise signing.BadSignature
            submission_key = uuid.UUID(attempt["id"])
            # Track recent form attempts in session (replay protection only, not cancellation history)
            now = timezone.now().timestamp()
            attempts = request.session.get("rsvp_attempts", {})
            attempts = {key: value for key, value in attempts.items() if now - value["time"] < 7200}
            previous = attempts.get(str(submission_key))
            # If the earlier RSVP from this form was deleted, block reusing the old consumed form
            if previous and not RSVP.objects.filter(pk=previous["rsvp"]).exists():
                raise ValidationError("That form was already used. Reload the page for a fresh registration.")
            # Derive the guest management secret deterministically from session + submission_key without storing raw tokens in session
            guest_token = salted_hmac("guest-management", request.session.session_key + str(submission_key), algorithm="sha256").hexdigest()
            # Pass the current site address so emailed management links are absolute URLs.
            rsvp = save_new_rsvp(event.pk, request.user, form.cleaned_data, submission_key, guest_token, site_url=request.build_absolute_uri("/"))
            # Save only the RSVP UUID and timestamp (never the raw secret) in the session map
            attempts[str(submission_key)] = {"rsvp": str(rsvp.pk), "time": now}
            request.session["rsvp_attempts"] = attempts
            messages.success(request, "Your RSVP is confirmed.")
            return redirect(get_priv_url(rsvp, guest_token))
        except (signing.BadSignature, KeyError, ValueError):
            form.add_error(None, "This form expired. Reload the page to start a fresh registration.")
        except ValidationError as error:
            form.add_error(None, error)
    return render(request, "rsvps/register.html", {"event": event, "form": form})


# List all currently stored RSVPs belonging to the signed-in account
@login_required
def user_rsvp_list(request):
    rows = request.user.rsvps.select_related("event", "event__category")
    return render(request, "rsvps/list.html", {"rsvps": rows})


# Load an RSVP with its Event and run the ownership/token check before returning it
def load_user_rsvp(request, pk, token):
    rsvp = get_object_or_404(RSVP.objects.select_related("event"), pk=pk)
    check_rsvp_auth(request.user, rsvp, token)
    return rsvp


# Shared management handler for viewing confirmation, editing details, deleting (with GET confirmation), and QR PNGs
def rsvp_mgmt_page(request, pk, token=None, action="detail"):
    # Rate-limit private management endpoints to block brute-force token guessing
    limited = rate_limit(request, "guest-management", limit=80)
    if limited is not None:
        return limited
    # Account RSVP routes require sign-in; knowing a UUID alone never grants access
    if token is None and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    rsvp = load_user_rsvp(request, pk, token)
    detail_url = get_priv_url(rsvp, token)
    # Serve the UUID-only QR code PNG inline (for preview) or as a file download
    if action == "qr":
        if not rsvp.event.qr_confirmation_enabled:
            raise Http404("QR confirmation is disabled for this event.")
        output = BytesIO()
        # Encode only the public RSVP UUID so scanning the QR never exposes the guest management secret
        qrcode.make(str(rsvp.pk)).save(output, format="PNG")
        response = HttpResponse(output.getvalue(), content_type="image/png")
        disposition = "inline" if request.GET.get("inline") == "1" else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="ug-rsvp-{rsvp.pk}.png"'
        return response
    # Hard-delete only after POST confirmation; GET just shows confirm.html
    if action == "delete":
        if request.method == "POST":
            del_rsvp_booking(request.user, rsvp.pk, token)
            messages.success(request, "Your RSVP was permanently deleted and its seat released.")
            return redirect("my_rsvps" if request.user.is_authenticated else "catalog")
        return render(request, "confirm.html", {
            "title": "Permanently delete this RSVP?",
            "description": "This removes your reservation, private link and QR reference. Registering later creates a new RSVP if seats are available.",
            "button": "Delete my RSVP", "back_url": detail_url,
        })
    # Edit name and whichever contact fields were originally collected on this RSVP
    if action == "edit":
        initial = {"attendee_name": rsvp.attendee_name, "email_snapshot": rsvp.email_snapshot, "whatsapp_e164": rsvp.whatsapp_e164, "whatsapp_checkbox_submitted": rsvp.whatsapp_checkbox_submitted}
        form = RSVPForm(request.POST or None, event=rsvp.event, rsvp=rsvp, initial=initial)
        if request.method == "POST" and form.is_valid():
            try:
                edit_rsvp_info(request.user, rsvp.pk, form.cleaned_data, token)
                messages.success(request, "Your RSVP details were updated.")
                return redirect(detail_url)
            except ValidationError as error:
                form.add_error(None, error)
        return render(request, "form.html", {"title": "Update your RSVP", "form": form, "button": "Save RSVP details"})
    # Default action ("detail"): show the confirmation card, action links, and guest private URL if applicable
    return render(request, "rsvps/detail.html", {
        "rsvp": rsvp, "is_guest": not rsvp.attendee_user_id,
        "management_url": request.build_absolute_uri(detail_url),
        "edit_url": get_priv_url(rsvp, token, "edit"),
        "delete_url": get_priv_url(rsvp, token, "delete"),
        "qr_url": get_priv_url(rsvp, token, "qr"),
    })
