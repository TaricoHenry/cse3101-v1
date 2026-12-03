"""Simple administrator CRUD for users and event categories."""
from django import forms
from django.contrib import messages
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import User
from accounts.forms import SignUpForm
from events.forms import CategoryForm
from events.models import EventCategory
from portal.helpers import administrator_required


class UserEditForm(forms.ModelForm):
    # Privileged role flags and passwords are never accepted by this form.
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "is_active"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("An account already uses this email.")
        return email


@administrator_required
def users(request):
    rows = User.objects.all().order_by("email")
    search = request.GET.get("q", "").strip()[:150]
    if search:
        rows = rows.filter(email__icontains=search)
    return render(request, "accounts/users.html", {"users": rows})


@administrator_required
def user_create(request):
    # Reuse signup validation, but keep the administrator signed in as themselves.
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Attendee account created.")
        return redirect("manage_users")
    return render(request, "form.html", {"title": "Create attendee account", "form": form, "button": "Create account"})


@administrator_required
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = UserEditForm(request.POST or None, instance=user)
    if request.method == "POST" and form.is_valid():
        if user.is_staff and not form.cleaned_data["is_active"]:
            form.add_error("is_active", "Administrator accounts cannot be disabled here.")
        else:
            form.save()
            messages.success(request, "Account updated.")
            return redirect("manage_users")
    return render(request, "form.html", {"title": "Update account", "form": form, "button": "Save account"})


@administrator_required
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        if user.is_staff:
            messages.error(request, "Administrator accounts cannot be deleted here.")
        else:
            try:
                user.delete()
                messages.success(request, "Unused account deleted.")
            except ProtectedError:
                messages.error(request, "This account has related records. Disable it instead of deleting it.")
        return redirect("manage_users")
    return render(request, "confirm.html", {"title": "Delete this unused account?", "description": user.email, "button": "Delete account", "back_url": reverse("manage_users")})


@administrator_required
def categories(request):
    return render(request, "events/categories.html", {"categories": EventCategory.objects.all()})


@administrator_required
def category_edit(request, pk=None):
    category = get_object_or_404(EventCategory, pk=pk) if pk else None
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category saved.")
        return redirect("manage_categories")
    return render(request, "form.html", {"title": "Update category" if category else "Create category", "form": form, "button": "Save category"})


@administrator_required
def category_delete(request, pk):
    category = get_object_or_404(EventCategory, pk=pk)
    if request.method == "POST":
        try:
            category.delete()
            messages.success(request, "Unused category deleted.")
        except ProtectedError:
            messages.error(request, "Events use this category. Deactivate it or reassign those events first.")
        return redirect("manage_categories")
    return render(request, "confirm.html", {"title": "Delete this unused category?", "description": category.name, "button": "Delete category", "back_url": reverse("manage_categories")})
