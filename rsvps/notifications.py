"""An optional demonstration HTTP hook, not a live messaging service."""
import logging
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from django.conf import settings

logger = logging.getLogger(__name__)


def notify_registration(rsvp_id):
    # Import here to keep model imports simple during Django startup.
    from rsvps.models import RSVP

    if not settings.NOTIFICATION_URL:
        return "unconfigured"
    rsvp = RSVP.objects.select_related("event").filter(pk=rsvp_id).first()
    if rsvp is None:
        return "missing"
    # The demonstration hook uses collected email only. WhatsApp sending is disabled.
    if not rsvp.email_snapshot:
        return "ineligible"
    payload = {
        "kind": "rsvp_confirmation_demo",
        "event_id": rsvp.event_id,
        "rsvp_id": str(rsvp.pk),
        "email": rsvp.email_snapshot,
    }
    headers = {}
    if settings.NOTIFICATION_API_KEY:
        headers["Authorization"] = f"Bearer {settings.NOTIFICATION_API_KEY}"
    try:
        headers["Content-Type"] = "application/json"
        request = Request(settings.NOTIFICATION_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urlopen(request, timeout=5) as response:
            response.read(1024)
        return "accepted"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        # Do not log destinations, request bodies, credentials or private links.
        logger.warning("Optional notification hook failed; the RSVP remains confirmed.")
        return "failed"
