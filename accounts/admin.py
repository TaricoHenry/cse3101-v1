                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's built-in admin tools, which allow us to manage user accounts through the admin dashboard.
from django.contrib import admin

# Gives us access to Django's existing user management screen so we don't have to build one from scratch.
from django.contrib.auth.admin import UserAdmin

# Pulls in our custom User model from the accounts app, which stores the account details of our registered users.
from accounts.models import User

##########################################################################################################################
##########################################################################################################################

# Connects our custom User model to Django's admin site allowing authorized administrators to manage user accounts.
@admin.register(User)

# Creates our own AccountAdmin class using Django's existing UserAdmin class, which allows us to customize how user accounts are displayed and managed.
class AccountAdmin(UserAdmin):

    # Arranges user accounts alphabetically by their email addresses.
    ordering = ["email"]

    # Lists the information we want to display for each user when viewing all registered accounts on the admin dashboard.
    list_display = ["email", "first_name", "last_name", "is_active", "is_staff"]

    # Allows administrators to search for users using their email address, first name or last name.
    search_fields = ["email", "first_name", "last_name"]

    # Breaks up the user's account details into different sections,making it easier for administrators to view and edit them.
    fieldsets = (

        # Displays the user's email and password management controls without giving the section a heading (None).
        (None, {"fields": ("email", "password")}),

        # Groups the user's first name, last name and phone number under the Personal details section.
        ("Personal details", {"fields": ("first_name", "last_name", "phone")}),

        # Groups the settings used to manage the user's account status and what they are allowed to do within the system.
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),

        # Displays when the user last logged in and when they first joined our Events Portal.
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )

    # Lists the information shown when an administrator with the required access creates a new user account password1 is the password and password2 is used to confirm it."wide" gives the form a wider layout.
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "password1", "password2")}),)