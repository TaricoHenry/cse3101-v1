"""Small privacy helpers for pages containing private RSVP data."""
# Write useful application messages without exposing private data.
import logging
# Match the phone or private-link text patterns used below.
import re


# Keep private management capabilities out of console logs.
class PrivateLinkFilter(logging.Filter):
    # Replace the secret portion of a guest URL before logging the message.
    def filter(self, record):
        # Format the pending log entry before removing any private guest secret.
        message = record.getMessage()
        # Replace the guest-management secret in each logged URL with the word private.
        record.msg = re.sub(r"(/rsvps/guest/[0-9a-f-]+/)[^/\s?]+", r"\1[private]", message)
        # Clear the old formatting arguments because the message was already formatted.
        record.args = ()
        # Allow the log record to be written after its private URL has been redacted.
        return True


# Add private-page caching, indexing and referrer protections.
class PrivatePageMiddleware:
    # Django gives us the next handler when it starts the middleware.
    def __init__(self, get_response):
        # Keep the next request handler so the middleware can call it later.
        self.get_response = get_response

    # Process the request and add privacy headers to its response.
    def __call__(self, request):
        # Let the next Django handler build the response before adding privacy headers.
        response = self.get_response(request)
        # Keep private links and signed-in pages out of caches/search indexes.
        if request.path.startswith(("/rsvps/", "/accounts/", "/organizer/", "/manage/", "/reports/")):
            # Set this response header to control downloads, caching or private-page exposure.
            response["Cache-Control"] = "no-store, private"
            # Keep private URLs off other sites while retaining same-origin CSRF checks.
            response["Referrer-Policy"] = "same-origin"
            # Set this response header to control downloads, caching or private-page exposure.
            response["X-Robots-Tag"] = "noindex, nofollow"
        # Return the completed HTTP page/file response to the browser.
        return response
