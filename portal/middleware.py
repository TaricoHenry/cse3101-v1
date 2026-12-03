"""Small privacy helpers for pages containing private RSVP data."""
import logging
import re


class PrivateLinkFilter(logging.Filter):
    # Replace the secret portion of a guest URL before logging the message.
    def filter(self, record):
        message = record.getMessage()
        record.msg = re.sub(r"(/rsvps/guest/[0-9a-f-]+/)[^/\s?]+", r"\1[private]", message)
        record.args = ()
        return True


class PrivatePageMiddleware:
    # Django gives us the next handler when it starts the middleware.
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Keep private links and signed-in pages out of caches/search indexes.
        if request.path.startswith(("/rsvps/", "/accounts/", "/organizer/", "/manage/", "/reports/")):
            response["Cache-Control"] = "no-store, private"
            # Keep private URLs off other sites while retaining same-origin CSRF checks.
            response["Referrer-Policy"] = "same-origin"
            response["X-Robots-Tag"] = "noindex, nofollow"
        return response
