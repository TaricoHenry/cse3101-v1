# Zakariya Bacchus
# Summary: Send an optional Brevo confirmation email after a new RSVP commits.
# Note: Only the owner's confirmation email receives their management link; QR codes stay UUID-only.
"""Send confirmation emails only when Brevo credentials and a sender are configured."""
# Log only a generic failure message so contact details and credentials stay private.
import logging
# Encode Brevo's request body using Python's built-in JSON support.
import json
# Encode the QR image in the format Brevo expects for an email attachment.
from base64 import b64encode
# Build the PNG in memory without saving a file on the server.
from io import BytesIO
# Catch provider rejections and connection failures without undoing a booking.
from urllib.error import HTTPError, URLError
# Make the HTTPS request without adding an email SDK or another dependency.
from urllib.request import Request, urlopen
# Reuse the QR library already installed for the portal's QR downloads.
import qrcode
# Read the sender and API key from the project's private environment settings.
from django.conf import settings
# Format event times in the portal's configured Guyana timezone.
from django.utils import timezone

# Use the project's existing filtered logging configuration.
logger = logging.getLogger(__name__)

# Keep the API key directed to Brevo's fixed transactional-email endpoint.
BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


# The existing service calls this only after a new RSVP has committed successfully.
def send_rsvp_hook(rsvp_id, management_url=""):
    # Import here to avoid circular imports during Django startup.
    from rsvps.models import RSVP

    # Leave email disabled until both the API key and verified sender are supplied.
    if not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL:
        # Missing email configuration must never prevent normal registration.
        return "unconfigured"
    # Load the saved booking and event together; the booking may already be deleted.
    rsvp = RSVP.objects.select_related("event").filter(pk=rsvp_id).first()
    # Do not send a confirmation for a booking that no longer exists.
    if rsvp is None:
        return "missing"
    # Use only the email actually collected for this RSVP, including guest bookings.
    if not rsvp.email_snapshot:
        # Name-only and WhatsApp-only RSVPs keep their on-screen confirmation.
        return "ineligible"

    # Display the event start time in the same timezone used by the portal.
    start = timezone.localtime(rsvp.event.starts_at, timezone.get_default_timezone()).strftime("%d %B %Y at %I:%M %p")
    # Send plain text so the message needs no Brevo template or external images.
    content = (
        # Confirm the booking without making any physical-attendance claim.
        "Your RSVP is confirmed.\n\n"
        # Include the public event information needed to plan the visit.
        f"Event: {rsvp.event.title}\n"
        f"Starts: {start} ({settings.TIME_ZONE})\n"
        f"Venue: {rsvp.event.venue}\n"
        # The UUID is a reference only, not a private management credential.
        f"RSVP reference: {rsvp.pk}\n\n"
    )
    # New browser registrations supply the existing owner-only management link.
    if management_url:
        # Include a clickable absolute URL in the plain-text confirmation.
        content += f"Manage reservation:\n{management_url}\n\n"
        # Account bookings still require the same owner to sign in.
        if rsvp.attendee_user_id:
            # The email link does not bypass account ownership checks.
            content += "Sign in with the account used for this reservation."
        else:
            # Make clear that a guest link grants access to edit or cancel this booking.
            content += "Keep this link private. Anyone with it can manage your reservation."
    else:
        # Preserve the existing guidance for callers without a browser site address.
        content += "Account bookings can be managed in My RSVPs. Guests should keep the private management link shown after registration."
    # Use Brevo's required sender, recipient, subject and message-body fields.
    payload = {
        # This address must be configured as a sender in the user's Brevo account.
        "sender": {"email": settings.BREVO_SENDER_EMAIL, "name": settings.BREVO_SENDER_NAME},
        # Send one confirmation to this RSVP's collected address only.
        "to": [{"email": rsvp.email_snapshot}],
        # Keep the subject recognizable when the attendee checks their inbox.
        "subject": f"RSVP confirmed: {rsvp.event.title}",
        # Deliver the approved management link only to this RSVP's collected email.
        "textContent": content,
    }
    # Authenticate with Brevo's API-key header, rather than a Bearer or SMTP password.
    headers = {"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json", "Accept": "application/json"}
    # Keep the request short and do not retry automatically or hold a database lock.
    try:
        # Respect the event's existing QR switch; other confirmations stay text-only.
        if rsvp.event.qr_confirmation_enabled:
            # Hold this booking's QR image in a temporary memory buffer.
            output = BytesIO()
            # Encode only the RSVP UUID, matching the portal's existing QR download.
            qrcode.make(str(rsvp.pk)).save(output, format="PNG")
            # Attach the PNG directly so no public file URL or private guest link is needed.
            payload["attachment"] = [{
                # Brevo requires base64 text for an attachment provided as file content.
                "content": b64encode(output.getvalue()).decode("ascii"),
                # Use the same recognizable filename as the portal's QR download.
                "name": f"ug-rsvp-{rsvp.pk}.png",
            }]
        # Encode Unicode event names safely as UTF-8 JSON.
        request = Request(BREVO_API_URL, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        # A timeout or provider rejection is caught below after the RSVP is committed.
        with urlopen(request, timeout=5) as response:
            # Discard the response instead of logging addresses or provider details.
            response.read(1024)
        # Accepted by Brevo does not guarantee delivery to the recipient's inbox.
        return "accepted"
    # Handle failed authentication, rate limits, timeouts and connection errors safely.
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        # Do not expose the request, API key, recipient or provider response in logs.
        logger.warning("Brevo confirmation email failed; the RSVP remains confirmed.")
        # Leave the committed booking intact even if no email was accepted.
        return "failed"
