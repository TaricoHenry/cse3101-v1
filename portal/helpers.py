"""Shared checks used by more than one app."""
import hashlib
from functools import wraps

from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse


def organizer_required(view):
    # A missing link in the menu is not permission control; check on the server.
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_organizer:
            raise PermissionDenied("Approved organizer access is required.")
        return view(request, *args, **kwargs)
    return wrapped


def administrator_required(view):
    # Staff status can only be granted through authorized administration.
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            raise PermissionDenied("Administrator access is required.")
        return view(request, *args, **kwargs)
    return wrapped


def rate_limit(request, area, limit=40, seconds=300):
    # Use the direct address; blindly trusting forwarded headers permits spoofing.
    address = request.META.get("REMOTE_ADDR", "unknown")
    address_hash = hashlib.sha256(address.encode()).hexdigest()
    key = f"rate:{area}:{address_hash}"
    if cache.add(key, 1, timeout=seconds):
        return None
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=seconds)
        count = 1
    if count > limit:
        response = HttpResponse("Too many requests. Please wait a few minutes and try again.", status=429)
        response["Retry-After"] = str(seconds)
        return response
    return None
