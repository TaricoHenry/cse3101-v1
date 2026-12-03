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
from rsvps.services import authorize_rsvp, create_rsvp, delete_rsvp, update_rsvp


def private_url(rsvp, token=None, action="detail"):
    # Account URLs need login; guest URLs need the separate capability secret.
    if rsvp.attendee_user_id:
        return reverse(f"rsvp_{action}", args=[rsvp.pk])
    return reverse(f"guest_{action}", args=[rsvp.pk, token])


def register(request, event_id):
    limited = rate_limit(request, "registration")
    if limited is not None:
        return limited
    event = get_object_or_404(Event, pk=event_id, status=Event.Status.PUBLISHED)
    if event.registration_access == Event.Access.LOGIN and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    # A signed per-form key binds this attempt to the event and current session.
    if not request.session.session_key:
        request.session.create()
    if request.method == "POST":
        submission = request.POST.get("submission", "")
    else:
        submission = signing.dumps({"id": str(uuid.uuid4()), "event": event.pk, "session": request.session.session_key}, salt="rsvp-form")
    initial = {"submission": submission}
    if request.user.is_authenticated:
        initial.update({"attendee_name": request.user.get_full_name(), "email_snapshot": request.user.email, "whatsapp_e164": request.user.phone})
    form = RSVPForm(request.POST or None, event=event, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            attempt = signing.loads(submission, salt="rsvp-form", max_age=7200)
            if attempt["event"] != event.pk or attempt["session"] != request.session.session_key:
                raise signing.BadSignature
            submission_key = uuid.UUID(attempt["id"])
            # Keep only recent consumed form references in this browser's session.
            # This is replay protection, not a record of cancelled registrations.
            now = timezone.now().timestamp()
            attempts = request.session.get("rsvp_attempts", {})
            attempts = {key: value for key, value in attempts.items() if now - value["time"] < 7200}
            previous = attempts.get(str(submission_key))
            if previous and not RSVP.objects.filter(pk=previous["rsvp"]).exists():
                raise ValidationError("That form was already used. Reload the page for a fresh registration.")
            # HMAC produces a secret without persisting a raw guest token in a session.
            guest_token = salted_hmac("guest-management", request.session.session_key + str(submission_key), algorithm="sha256").hexdigest()
            rsvp = create_rsvp(event.pk, request.user, form.cleaned_data, submission_key, guest_token)
            attempts[str(submission_key)] = {"rsvp": str(rsvp.pk), "time": now}
            request.session["rsvp_attempts"] = attempts
            messages.success(request, "Your RSVP is confirmed. No email or WhatsApp delivery is promised.")
            return redirect(private_url(rsvp, guest_token))
        except (signing.BadSignature, KeyError, ValueError):
            form.add_error(None, "This form expired. Reload the page to start a fresh registration.")
        except ValidationError as error:
            form.add_error(None, error)
    return render(request, "rsvps/register.html", {"event": event, "form": form})


@login_required
def my_rsvps(request):
    # Deleted RSVPs have no history row to display here.
    rows = request.user.rsvps.select_related("event", "event__category")
    return render(request, "rsvps/list.html", {"rsvps": rows})


def get_owned_rsvp(request, pk, token):
    # Limit all guest management routes, including guesses at private links.
    rsvp = get_object_or_404(RSVP.objects.select_related("event"), pk=pk)
    authorize_rsvp(request.user, rsvp, token)
    return rsvp


def manage(request, pk, token=None, action="detail"):
    limited = rate_limit(request, "guest-management", limit=80)
    if limited is not None:
        return limited
    # Account links redirect to sign-in; guessing a UUID never grants access.
    if token is None and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    rsvp = get_owned_rsvp(request, pk, token)
    detail_url = private_url(rsvp, token)
    if action == "qr":
        if not rsvp.event.qr_confirmation_enabled:
            raise Http404("QR confirmation is disabled for this event.")
        output = BytesIO()
        # The image encodes exactly the RSVP UUID, without any private secret.
        qrcode.make(str(rsvp.pk)).save(output, format="PNG")
        response = HttpResponse(output.getvalue(), content_type="image/png")
        disposition = "inline" if request.GET.get("inline") == "1" else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="ug-rsvp-{rsvp.pk}.png"'
        return response
    if action == "delete":
        if request.method == "POST":
            delete_rsvp(request.user, rsvp.pk, token)
            messages.success(request, "Your RSVP was permanently deleted and its seat released.")
            return redirect("my_rsvps" if request.user.is_authenticated else "catalog")
        return render(request, "confirm.html", {
            "title": "Permanently delete this RSVP?",
            "description": "This removes your reservation, private link and QR reference. Registering later creates a new RSVP if seats are available.",
            "button": "Delete my RSVP", "back_url": detail_url,
        })
    if action == "edit":
        initial = {"attendee_name": rsvp.attendee_name, "email_snapshot": rsvp.email_snapshot, "whatsapp_e164": rsvp.whatsapp_e164, "whatsapp_checkbox_submitted": rsvp.whatsapp_checkbox_submitted}
        form = RSVPForm(request.POST or None, event=rsvp.event, rsvp=rsvp, initial=initial)
        if request.method == "POST" and form.is_valid():
            try:
                update_rsvp(request.user, rsvp.pk, form.cleaned_data, token)
                messages.success(request, "Your RSVP details were updated.")
                return redirect(detail_url)
            except ValidationError as error:
                form.add_error(None, error)
        return render(request, "form.html", {"title": "Update your RSVP", "form": form, "button": "Save RSVP details"})
    return render(request, "rsvps/detail.html", {
        "rsvp": rsvp, "is_guest": not rsvp.attendee_user_id,
        "management_url": request.build_absolute_uri(detail_url),
        "edit_url": private_url(rsvp, token, "edit"),
        "delete_url": private_url(rsvp, token, "delete"),
        "qr_url": private_url(rsvp, token, "qr"),
    })
