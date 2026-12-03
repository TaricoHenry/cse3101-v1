"""Friendly messages for common cross-cutting browser errors."""
from django.shortcuts import render


def csrf_failure(request, reason=""):
    # Never show internal CSRF diagnostics or a private URL in the page body.
    return render(request, "csrf_failure.html", status=403)
