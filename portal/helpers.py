"""Shared checks used by more than one app."""
# Hash private guest tokens and rate-limit address keys.
import hashlib
# Preserve a view's name and metadata when wrapping it with a permission check.
from functools import wraps

# Keep the local rate-limit counters in Django's cache.
from django.core.cache import cache
# Raise readable validation or permission errors through Django.
from django.core.exceptions import PermissionDenied
# Return HTTP pages/files and use the appropriate not-found response.
from django.http import HttpResponse


# Wrap a view with a server-side organizer permission check.
def organizer_required(view):
    # A missing link in the menu is not permission control; check on the server.
    @wraps(view)
    # Check the user before calling the original protected view.
    def wrapped(request, *args, **kwargs):
        # Check the current login and access requirements before continuing this branch.
        if not request.user.is_authenticated or not request.user.is_organizer:
            # Stop this request with HTTP 403 because the required permission or secret is missing.
            raise PermissionDenied("Approved organizer access is required.")
        # Return this prepared value to the code that called the function.
        return view(request, *args, **kwargs)
    # Return the permission-checking function in place of the original view.
    return wrapped


# Wrap a view with a server-side administrator permission check.
def administrator_required(view):
    # Staff status can only be granted through authorized administration.
    @wraps(view)
    # Check the user before calling the original protected view.
    def wrapped(request, *args, **kwargs):
        # Check the current login and access requirements before continuing this branch.
        if not request.user.is_authenticated or not request.user.is_staff:
            # Stop this request with HTTP 403 because the required permission or secret is missing.
            raise PermissionDenied("Administrator access is required.")
        # Return this prepared value to the code that called the function.
        return view(request, *args, **kwargs)
    # Return the permission-checking function in place of the original view.
    return wrapped


# Count requests in a short cache window and reject excessive requests.
def rate_limit(request, area, limit=40, seconds=300):
    # Use the direct address; blindly trusting forwarded headers permits spoofing.
    address = request.META.get("REMOTE_ADDR", "unknown")
    # Hash the address before using it in a temporary rate-limit cache key.
    address_hash = hashlib.sha256(address.encode()).hexdigest()
    # Keep separate request counters for each route area and client address.
    key = f"rate:{area}:{address_hash}"
    # Start a fresh request window only when this address/route key does not already exist.
    if cache.add(key, 1, timeout=seconds):
        # Return no blocking response so the request can continue normally.
        return None
    # Handle the expected failure below so an invalid request gets a useful response.
    try:
        # Increase the existing request count for this short time window.
        count = cache.incr(key)
    # Handle this expected exception and show the useful fallback instead of continuing the failed operation.
    except ValueError:
        # Restart the counter if it expired before it could be incremented.
        cache.set(key, 1, timeout=seconds)
        # Treat this request as the first one in the new counter window.
        count = 1
    # Return a temporary rate-limit response after too many requests in this window.
    if count > limit:
        # Prepare the HTTP response and its appropriate content type.
        response = HttpResponse("Too many requests. Please wait a few minutes and try again.", status=429)
        # Tell the browser how long it should wait before trying again.
        response["Retry-After"] = str(seconds)
        # Return the completed HTTP page/file response to the browser.
        return response
    # Return no blocking response so the request can continue normally.
    return None
