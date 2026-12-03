"""Friendly messages for common cross-cutting browser errors."""
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import render


# Show a plain error page when Django cannot verify a submitted form.
def csrf_failure(request, reason=""):
    # Never show internal CSRF diagnostics or a private URL in the page body.
    return render(request, "csrf_failure.html", status=403)
