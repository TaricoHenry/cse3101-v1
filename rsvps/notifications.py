"""An optional demonstration HTTP hook, not a live messaging service."""
# Write useful application messages without exposing private data.
import logging
# Encode the limited notification payload as JSON.
import json
# Catch HTTP and connection errors from the optional notification hook.
from urllib.error import HTTPError, URLError
# Send the optional HTTP POST using Python's built-in HTTP tools.
from urllib.request import Request, urlopen
# Read the shared Django settings, including the selected user model.
from django.conf import settings

# Use this module's logger for safe hook-failure messages.
logger = logging.getLogger(__name__)


# Call the optional demonstration endpoint without undoing a confirmed RSVP.
def notify_registration(rsvp_id):
    # Import here to keep model imports simple during Django startup.
    from rsvps.models import RSVP

    # Skip the HTTP hook when no demonstration endpoint has been configured.
    if not settings.NOTIFICATION_URL:
        # Report that the hook was skipped because no endpoint was configured.
        return "unconfigured"
    # Keep the requested RSVP record for the current authorized operation.
    rsvp = RSVP.objects.select_related("event").filter(pk=rsvp_id).first()
    # Stop if this RSVP was removed before the after-commit callback ran.
    if rsvp is None:
        # Report that there is no longer an RSVP for this callback reference.
        return "missing"
    # Skip the email-based demonstration hook when this RSVP did not collect an email.
    if not rsvp.email_snapshot:
        # Skip a reservation with no collected email destination for this demonstration hook.
        return "ineligible"
    # Build only the notification data required by the configured demonstration endpoint.
    payload = {
        # Identify this limited HTTP payload as a demonstration RSVP confirmation.
        "kind": "rsvp_confirmation_demo",
        # Include the event reference needed by the configured endpoint.
        "event_id": rsvp.event_id,
        # Include the RSVP UUID reference, never the private guest-management secret.
        "rsvp_id": str(rsvp.pk),
        # Include only the email actually captured on this RSVP as the demonstration destination.
        "email": rsvp.email_snapshot,
    }
    # Prepare request headers without putting credentials in the payload or logs.
    headers = {}
    # Add endpoint authorization only when a credential was configured.
    if settings.NOTIFICATION_API_KEY:
        # Set the endpoint's authorization or JSON header without displaying it.
        headers["Authorization"] = f"Bearer {settings.NOTIFICATION_API_KEY}"
    # Handle the expected failure below so an invalid request gets a useful response.
    try:
        # Set the endpoint's authorization or JSON header without displaying it.
        headers["Content-Type"] = "application/json"
        # Build the JSON POST request for the optional endpoint.
        request = Request(settings.NOTIFICATION_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
        # Open the demonstration HTTP response with a timeout and close it after reading.
        with urlopen(request, timeout=5) as response:
            # Read at most a small response body; no persistent delivery record is created.
            response.read(1024)
        # Report that the HTTP endpoint accepted the request, without claiming message delivery.
        return "accepted"
    # Handle an endpoint failure or timeout without touching the already committed RSVP.
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        # Do not log destinations, request bodies, credentials or private links.
        logger.warning("Optional notification hook failed; the RSVP remains confirmed.")
        # Report the hook failure while leaving the committed RSVP intact.
        return "failed"
