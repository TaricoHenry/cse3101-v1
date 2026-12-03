"""Simple administrator CRUD for users and event categories."""
# Use Django's form fields and validation support.
from django import forms
# Use Django's saved messages to explain the result on the next page.
from django.contrib import messages
# Handle protected relationships that prevent unsafe deletion.
from django.db.models.deletion import ProtectedError
# Render templates, redirect after saves and return 404 for missing records.
from django.shortcuts import get_object_or_404, redirect, render
# Build a page address from its named URL instead of hard-coding a path.
from django.urls import reverse

# Bring in the project's User definitions used by this file.
from accounts.models import User
# Bring in the project's SignUpForm definitions used by this file.
from accounts.forms import SignUpForm
# Bring in the project's CategoryForm definitions used by this file.
from events.forms import CategoryForm
# Bring in the project's EventCategory definitions used by this file.
from events.models import EventCategory
# Bring in the project's administrator_required definitions used by this file.
from portal.helpers import administrator_required


# Keep role flags and passwords out of ordinary account administration.
class UserEditForm(forms.ModelForm):
    # Privileged role flags and passwords are never accepted by this form.
    class Meta:
        # Tell this ModelForm which database model it edits.
        model = User
        # List the permitted form fields or columns explicitly.
        fields = ["first_name", "last_name", "email", "is_active"]

    # Normalize the email and check that another account does not already use it.
    def clean_email(self):
        # Trim spaces and lowercase this submitted email before checking account uniqueness.
        email = self.cleaned_data["email"].strip().lower()
        # Check for an existing matching record before creating or changing anything.
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            # Stop the invalid operation and report this specific explanation to its caller.
            raise forms.ValidationError("An account already uses this email.")
        # Return the normalized email after its uniqueness check.
        return email


# Require administrator access before running this page.
@administrator_required
# Display the administrator's searchable account list.
def users(request):
    # Narrow or order the database queryset before it is displayed or counted.
    rows = User.objects.all().order_by("email")
    # Trim the search phrase and limit its length before querying.
    search = request.GET.get("q", "").strip()[:150]
    # Apply a text filter only when the visitor supplied a search phrase.
    if search:
        # Narrow or order the database queryset before it is displayed or counted.
        rows = rows.filter(email__icontains=search)
    # Render the Django template 'accounts/users.html' with this view's page data.
    return render(request, "accounts/users.html", {"users": rows})


# Require administrator access before running this page.
@administrator_required
# Create an attendee account without replacing the administrator's session.
def user_create(request):
    # Reuse signup validation, but keep the administrator signed in as themselves.
    form = SignUpForm(request.POST or None)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Save the fields that have passed Django's form validation.
        form.save()
        # Save a success message for the page displayed after this action.
        messages.success(request, "Attendee account created.")
        # Send the browser to 'manage_users' after processing the request.
        return redirect("manage_users")
    # Render the Django template 'form.html' with this view's page data.
    return render(request, "form.html", {"title": "Create attendee account", "form": form, "button": "Create account"})


# Require administrator access before running this page.
@administrator_required
# Update the allowed account fields on the administrator's form.
def user_edit(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    user = get_object_or_404(User, pk=pk)
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = UserEditForm(request.POST or None, instance=user)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Check administrator access before exposing or changing protected data.
        if user.is_staff and not form.cleaned_data["is_active"]:
            # Attach this explanation to the form so the visitor can correct the submission.
            form.add_error("is_active", "Administrator accounts cannot be disabled here.")
        # Use this alternative when the preceding condition did not apply.
        else:
            # Save the fields that have passed Django's form validation.
            form.save()
            # Save a success message for the page displayed after this action.
            messages.success(request, "Account updated.")
            # Send the browser to 'manage_users' after processing the request.
            return redirect("manage_users")
    # Render the Django template 'form.html' with this view's page data.
    return render(request, "form.html", {"title": "Update account", "form": form, "button": "Save account"})


# Require administrator access before running this page.
@administrator_required
# Confirm and delete only an unused, non-administrator account.
def user_delete(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    user = get_object_or_404(User, pk=pk)
    # Only process a submitted POST; a normal GET just displays this page.
    if request.method == "POST":
        # Check administrator access before exposing or changing protected data.
        if user.is_staff:
            # Save a error message for the page displayed after this action.
            messages.error(request, "Administrator accounts cannot be deleted here.")
        # Use this alternative when the preceding condition did not apply.
        else:
            # Handle the expected failure below so an invalid request gets a useful response.
            try:
                # Attempt to delete this unused account; related protected records block deletion.
                user.delete()
                # Save a success message for the page displayed after this action.
                messages.success(request, "Unused account deleted.")
            # Keep the referenced record and explain why it cannot be safely deleted.
            except ProtectedError:
                # Save a error message for the page displayed after this action.
                messages.error(request, "This account has related records. Disable it instead of deleting it.")
        # Send the browser to 'manage_users' after processing the request.
        return redirect("manage_users")
    # Render the Django template 'confirm.html' with this view's page data.
    return render(request, "confirm.html", {"title": "Delete this unused account?", "description": user.email, "button": "Delete account", "back_url": reverse("manage_users")})


# Require administrator access before running this page.
@administrator_required
# Display the categories available for administrator management.
def categories(request):
    # Render the Django template 'events/categories.html' with this view's page data.
    return render(request, "events/categories.html", {"categories": EventCategory.objects.all()})


# Require administrator access before running this page.
@administrator_required
# Create or edit a category using Django's validated form.
def category_edit(request, pk=None):
    # Link the event to its category; PROTECT prevents deleting a category in use.
    category = get_object_or_404(EventCategory, pk=pk) if pk else None
    # Build the form using submitted POST values, or leave it unbound for a normal GET.
    form = CategoryForm(request.POST or None, instance=category)
    # Process this POST only after Django confirms the submitted form is valid.
    if request.method == "POST" and form.is_valid():
        # Save the fields that have passed Django's form validation.
        form.save()
        # Save a success message for the page displayed after this action.
        messages.success(request, "Category saved.")
        # Send the browser to 'manage_categories' after processing the request.
        return redirect("manage_categories")
    # Render the Django template 'form.html' with this view's page data.
    return render(request, "form.html", {"title": "Update category" if category else "Create category", "form": form, "button": "Save category"})


# Require administrator access before running this page.
@administrator_required
# Confirm category deletion and retain categories referenced by events.
def category_delete(request, pk):
    # Load the requested permitted record, or return a not-found page if it does not exist.
    category = get_object_or_404(EventCategory, pk=pk)
    # Only process a submitted POST; a normal GET just displays this page.
    if request.method == "POST":
        # Handle the expected failure below so an invalid request gets a useful response.
        try:
            # Attempt to delete the confirmed unused category; referenced categories raise ProtectedError.
            category.delete()
            # Save a success message for the page displayed after this action.
            messages.success(request, "Unused category deleted.")
        # Keep the referenced record and explain why it cannot be safely deleted.
        except ProtectedError:
            # Save a error message for the page displayed after this action.
            messages.error(request, "Events use this category. Deactivate it or reassign those events first.")
        # Send the browser to 'manage_categories' after processing the request.
        return redirect("manage_categories")
    # Render the Django template 'confirm.html' with this view's page data.
    return render(request, "confirm.html", {"title": "Delete this unused category?", "description": category.name, "button": "Delete category", "back_url": reverse("manage_categories")})
