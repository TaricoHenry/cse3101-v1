# Zakariya Bacchus
# Summary: Optional HTTP webhook called after an RSVP commits to notify a demo endpoint when NOTIFICATION_URL is set.
# Note: Disabled by default, never sends private guest tokens or WhatsApp numbers, and never rolls back a confirmed RSVP if the request fails.
"""An optional demonstration HTTP hook, not a live messaging service."""
import logging
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from django.conf import settings

logger = logging.getLogger(__name__)


# Fires via transaction.on_commit after a new RSVP is saved (skipped unless NOTIFICATION_URL is configured)
def send_rsvp_hook(rsvp_id):
    # Imported inside the function to avoid circular import issues during Django startup
    from rsvps.models import RSVP

    # Do nothing when the demo webhook URL is empty (default local setup)
    if not settings.NOTIFICATION_URL:
        return "unconfigured"
    # Look up the RSVP; it might be missing if deleted before the post-commit callback ran
    rsvp = RSVP.objects.select_related("event").filter(pk=rsvp_id).first()
    if rsvp is None:
        return "missing"
    # Only email-collecting RSVPs are eligible for this demo hook
    if not rsvp.email_snapshot:
        return "ineligible"
    # Keep the payload minimal: event ID, public RSVP UUID, and collected email only (never the private guest token)
    payload = {
        "kind": "rsvp_confirmation_demo",
        "event_id": rsvp.event_id,
        "rsvp_id": str(rsvp.pk),
        "email": rsvp.email_snapshot,
    }
    # Add Bearer auth header only if NOTIFICATION_API_KEY was set in .env
    headers = {}
    if settings.NOTIFICATION_API_KEY:
        headers["Authorization"] = f"Bearer {settings.NOTIFICATION_API_KEY}"
    # Post the JSON payload with a short 5s timeout; any network/HTTP error is caught and logged safely
    try:
        headers["Content-Type"] = "application/json"
        request = Request(settings.NOTIFICATION_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urlopen(request, timeout=5) as response:
            # Drain up to 1 KB of the response body cleanly without storing delivery logs
            response.read(1024)
        return "accepted"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        # Log only a generic warning so emails, tokens, and API keys never end up in logs
        logger.warning("Optional notification hook failed; the RSVP remains confirmed.")
        return "failed"
