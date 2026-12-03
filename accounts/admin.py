"""Django's built-in account administration remains available to superusers."""
# Use Django's built-in administrator site.
from django.contrib import admin
# Reuse the existing Django user administration screen.
from django.contrib.auth.admin import UserAdmin
# Bring in the project's User definitions used by this file.
from accounts.models import User


# Register the custom User model with Django's built-in administration site.
@admin.register(User)
# Adapt Django's built-in user admin to the email-based User model.
class AccountAdmin(UserAdmin):
    # Adapt Django's normal user admin to email instead of username.
    ordering = ["email"]
    # Choose the columns shown by Django's built-in user administration.
    list_display = ["email", "first_name", "last_name", "is_active", "is_staff"]
    # Choose which account fields the built-in admin search can match.
    search_fields = ["email", "first_name", "last_name"]
    # Group the existing-account fields in Django's admin form.
    fieldsets = (
        # Show the email and hashed-password controls in the admin form's first section.
        (None, {"fields": ("email", "password")}),
        # Group the account's name and phone controls under Personal details.
        ("Personal details", {"fields": ("first_name", "last_name", "phone")}),
        # Keep the existing administrator-only account flags, group memberships and permissions together.
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        # Group the last-login and account-creation timestamps under Dates.
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    # List the fields used when a superuser creates an account in Django admin.
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "password1", "password2")}),)
