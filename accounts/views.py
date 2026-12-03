"""Account pages and the administrator's organizer-access review."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.forms import OrganizerRequestForm, ProfileForm, ReviewForm, SignUpForm
from accounts.models import OrganizerRequest, User
from portal.helpers import administrator_required, rate_limit


def signup(request):
    # Basic rate limiting also covers repeated account-creation requests.
    limited = rate_limit(request, "signup", limit=30)
    if limited is not None:
        return limited
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready.")
        return redirect("catalog")
    return render(request, "form.html", {"form": form, "title": "Create your account", "button": "Create account"})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def organizer_request(request):
    form = OrganizerRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        # Lock the user so two simultaneous requests cannot both become pending.
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if user.is_organizer:
                messages.info(request, "You already have organizer access.")
                return redirect("organizer_events")
            if user.organizer_requests.filter(status=OrganizerRequest.Status.PENDING).exists():
                form.add_error(None, "You already have a pending request.")
            else:
                application = form.save(commit=False)
                application.requester = user
                application.save()
                messages.success(request, "Your organizer request has been submitted.")
                return redirect("organizer_request")
    return render(request, "accounts/organizer_request.html", {
        "form": form, "applications": request.user.organizer_requests.all(),
    })


@administrator_required
def review_organizer(request, pk):
    application = get_object_or_404(OrganizerRequest, pk=pk)
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                # Match the lock order used by the request-creation page.
                user = User.objects.select_for_update().get(pk=application.requester_id)
                application = OrganizerRequest.objects.select_for_update().get(pk=pk)
                if application.status != OrganizerRequest.Status.PENDING:
                    raise ValidationError("This request has already been reviewed.")
                approved = form.cleaned_data["decision"] == "approve"
                application.status = OrganizerRequest.Status.APPROVED if approved else OrganizerRequest.Status.REJECTED
                application.reviewer = request.user
                application.review_notes = form.cleaned_data["notes"]
                application.reviewed_at = timezone.now()
                application.save()
                if approved:
                    group, unused = Group.objects.get_or_create(name="Organizers")
                    user.groups.add(group)
            messages.success(request, "Organizer request reviewed.")
            return redirect("admin_dashboard")
        except ValidationError as error:
            form.add_error(None, error)
    return render(request, "form.html", {
        "title": f"Review organizer request: {application.requester.get_full_name()}",
        "description": application.reason, "form": form, "button": "Save decision",
    })
