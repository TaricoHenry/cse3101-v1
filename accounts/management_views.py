                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################


########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's form tools, which allow us to create forms and check the information entered before saving it.
from django import forms

# Allows us to display messages telling the administrator whether an action was successful or unsuccessful.
from django.contrib import messages

# Allows us to handle errors when trying to delete an account or category that is still being used elsewhere in the database.
from django.db.models.deletion import ProtectedError

# Gives us access to Django's shortcuts for finding information in the database, redirecting users and displaying HTML pages.
from django.shortcuts import get_object_or_404, redirect, render

# Allows us to get a page's URL using its assigned name instead of having to type out the actual URL.
from django.urls import reverse

# Pulls in our User model, which gives us access to registered accounts.
from accounts.models import User

# Pulls in our existing sign-up form so administrators can create user accounts without us having to build another form.
from accounts.forms import SignUpForm

# Pulls in our category form, which is used to create and update categories.
from events.forms import CategoryForm

# Pulls in our EventCategory model, which stores categories such as sports, seminars and workshops.
from events.models import EventCategory

# Pulls in our administrator_required function, which helps us prevent regular users from accessing administrator pages.
from portal.helpers import administrator_required


##########################################################################################################################
##########################################################################################################################





################################################# User Account Editing Form ###############################################
##########################################################################################################################

# Creates a form that allows administrators to update basic account details without changing passwords or higher-level user privileges.
class UserEditForm(forms.ModelForm):

    # Holds the settings for our user editing form.
    class Meta: 

        # Connects the form to our User model.
        model = User

        # Lists the account details that can be changed using this form.
        fields = ["first_name", "last_name", "email", "is_active"]

    # Checks the email address entered when updating a user's account.
    def clean_email(self):

        # Pulls the email from the form, removes spaces from the beginning and end and converts it to lowercase.
        email = self.cleaned_data["email"].strip().lower()

        # Checks if another account is already using this email and Excludes the account currently being edited so the usercan keep their existing email address.
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():

            # Returns an error if another account is using the email.
            raise forms.ValidationError("An account already uses this email.")

        # Passes back the email after it has been formatted and checked.
        return email


################################ VIEWING AND SEARCHING USER ACCOUNTS ########################
#############################################################################################

# Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to view and search for registered users.
def users(request):

    # Pulls all registered users from the database and arranges them alphabetically by their email addresses.
    rows = User.objects.all().order_by("email")

    # Pulls the search term from the URL using "q", removes spaces from the beginning and end and limits it to 150 character. Note (this Uses an empty string if nothing was entered).
    search = request.GET.get("q", "").strip()[:150]

    # Checks if the administrator entered something to search for.
    if search:

        # Filters the list based on the email address entered without worrying about uppercase or lowercase letters.
        rows = rows.filter(email__icontains=search)

    # Passes the list of users to our users.html page so their account details can be displayed.
    return render(request, "accounts/users.html", {"users": rows})


########################################## CREATING USER ACCOUNTS ###################################################
####################################################################################################################


#Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to create attendee accounts while remaining signed into their own accounts.
def user_create(request):

    # Reuses our existing sign-up form and checks if any information was submitted. Otherwise, sets up an empty form.
    form = SignUpForm(request.POST or None)

    # Checks if the form was submitted using "POST" and if the information entered passes Django's validation.
    if request.method == "POST" and form.is_valid():

        # Saves the new account details to the database.
        form.save()

        # Lets the administrator know the account was created.
        messages.success(request, "Attendee account created.")

        # Sends the administrator back to the user management page.
        return redirect("manage_users")

    # Displays our form.html page with the sign-up form the page title and the text for the submit button.
    return render(request, "form.html", {"title": "Create attendee account", "form": form, "button": "Create account"})


################################################ UPDATING USER ACCOUNTS ###################################################
###########################################################################################################################

#Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to update an existing account using the user's primary key (pk), which is their unique ID.
def user_edit(request, pk):

    # Uses the user's ID to find their account in the database.Returns a 404 error if the account cannot be found.
    user = get_object_or_404(User, pk=pk)

    # Pulls the user's existing account details into the form and accepts any changes submitted by the administrator.
    form = UserEditForm(request.POST or None, instance=user)

    # Checks if the form was submitted and the information is valid.
    if request.method == "POST" and form.is_valid():

        # Checks if the account has staff access and if the administrator is attempting to disable it.
        if user.is_staff and not form.cleaned_data["is_active"]:

            # Adds an error to the form to prevent staff accounts from being disabled through this page.
            form.add_error("is_active", "Administrator accounts cannot be disabled here.")

        # If the restriction above does not apply, the account changes can be saved.
        else:

            # Saves the updated account details to the database.
            form.save()

            # Lets the administrator know the account was updated.
            messages.success(request, "Account updated.")

            # Sends the administrator back to the user management page.
            return redirect("manage_users")

    # Displays the editing form along with the user's account details and any errors that need to be corrected.
    return render(request, "form.html", {"title": "Update account", "form": form, "button": "Save account"})


########################################## DELETING USER ACCOUNTS ###########################################
############################################################################################################

# Makes sure only administrators can access this page.
@administrator_required

#Allows administrators to delete accounts that do not have staff access or protected connections to other database entries.
def user_delete(request, pk):

    # Finds the user's account using their unique ID and Returns a 404 error if the account cannot be found.
    user = get_object_or_404(User, pk=pk)

    # Makes sure the deletion is only attempted when the administrator submits the confirmation form.
    if request.method == "POST":

        # Checks if the user has staff access.
        if user.is_staff:

            # Lets the administrator know that staff accounts cannot be deleted through this page.
            messages.error(request, "Administrator accounts cannot be deleted here.")

        # If the user does not have staff access we can attempt to delete their account.
        else:

            # Attempts to delete the account while allowing us to handle any protected deletion errors.
            try:

                # Removes the user's account from the database if no protected relationships prevent it.
                user.delete()

                # Lets the administrator know the account was deleted.
                messages.success(request, "Unused account deleted.")

            # Catches the error if the account is still connected to protected information, such as an organizer request.
            except ProtectedError:

                # Lets the administrator know why the account cannot be deleted and suggests disabling it instead.
                messages.error(request, "This account has related records. Disable it instead of deleting it.")

        # Sends the administrator back to the user management page.
        return redirect("manage_users")

    # Displays the confirmation page with the user's email address allowing the administrator to confirm or go back.
    return render(request, "confirm.html", {"title": "Delete this unused account?", "description": user.email, "button": "Delete account", "back_url": reverse("manage_users")})


######################################### VIEWING EVENT CATEGORIES #######################################
#########################################################################################################

# Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to view the different event categories.
def categories(request):

    # Pulls all event categories from the database and passes them to our categories.html page to be displayed.
    return render(request, "events/categories.html", {"categories": EventCategory.objects.all()})


################################ Creating and Updating Event Categories ################################
########################################################################################################

# Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to create new categories or update
# existing ones without having to use two separate functions.
def category_edit(request, pk=None):

    # If a category ID is provided, pulls that category from the database or returns a 404 error if it cannot be found. If no ID is provided, we are creating a new category.
    category = get_object_or_404(EventCategory, pk=pk) if pk else None

    # Sets up the category form using either the existing category details or information for a new category.
    form = CategoryForm(request.POST or None, instance=category)

    # Checks if the form was submitted and the information is valid.
    if request.method == "POST" and form.is_valid():

        # Saves the new category or updates the existing one.
        form.save()

        # Lets the administrator know the category was saved.
        messages.success(request, "Category saved.")

        # Sends the administrator back to the category management page.
        return redirect("manage_categories")

    # Displays the category form and changes the page title depending on whether we are creating or updating a category.
    return render(request, "form.html", {"title": "Update category" if category else "Create category", "form": form, "button": "Save category"})


##################################################### DELETING EVENT CATEGORIES ########################################
#####################################################################################################################

# Makes sure only administrators can access this page.
@administrator_required

# Allows administrators to delete categories that are not protected by existing event relationships.
def category_delete(request, pk):

    # Pulls the category from the database using its unique ID and Returns a 404 error if the category cannot be found.
    category = get_object_or_404(EventCategory, pk=pk)

    # Makes sure the deletion is only attempted after the administrator submits the confirmation form.
    if request.method == "POST":

        # Attempts to delete the category while allowing us to handle any protected deletion errors.
        try:

            # Removes the category from the database if no protected event relationships prevent it.
            category.delete()

            # Lets the administrator know the category was deleted.
            messages.success(request, "Unused category deleted.")

        # Catches the error if existing events are still using the category and prevent it from being deleted.
        except ProtectedError:

            # Lets the administrator know why the category cannot be deleted and suggests disabling it or moving its events to another category.
            messages.error(request, "Events use this category. Deactivate it or reassign those events first.")

        # Sends the administrator back to the category management page.
        return redirect("manage_categories")

    # Displays the confirmation page with the category's name, allowing the administrator to confirm or go back.
    return render(request, "confirm.html", {"title": "Delete this unused category?", "description": category.name, "button": "Delete category", "back_url": reverse("manage_categories")})