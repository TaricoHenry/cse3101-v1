                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Django's built-in administration tools, which give us
# access to the default Django admin dashboard.
from django.contrib import admin

# Pulls in Django's existing authentication views, which allow us
# to handle login, logout and password changes without having
# to create these functions from scratch.
# We refer to these views as auth_views throughout this file.
from django.contrib.auth import views as auth_views

# Allows us to connect each URL on our Events Portal
# to the function responsible for handling that page.
from django.urls import path

# Pulls in our account management and account views, which handle
# user accounts, profiles, organizer requests and administrative actions.
from accounts import management_views, views as account_views

# Pulls in our event views, which handle displaying, creating,
# editing, submitting, reviewing and cancelling events.
from events import views as event_views

# Pulls in our report views, which handle displaying reports,
# viewing registrants and exporting information to CSV files.
from reports import views as report_views

# Pulls in our RSVP views, which handle event registration,
# managing reservations and downloading QR confirmations.
from rsvps import views as rsvp_views


# Lists of all the URLs used throughout our Events Portal.
# Each path connects a URL to a particular view function.
# The name allows us to refer to a URL elsewhere in our project
# without having to type out the entire address.
# Django checks these URLs in the order they are listed.
urlpatterns = [

############################################ Public Event Pages #########################################################
#########################################################################################################################

    # Sets the event catalog as the homepage of our Events Portal.
    # The empty string represents the main website address.
    # For example, http://localhost:8000/
    path("", event_views.catalog, name="catalog"),

    # Takes users to the registration page for a particular event.
    # <int:event_id> captures the event's numerical ID from the URL
    # and passes it to our register function.
    path("events/<int:event_id>/rsvp/", rsvp_views.rsvp_reg_page, name="register_rsvp"),

    # Displays the details of a particular event.
    # <int:pk> captures the event's unique numerical ID.
    # <slug:slug> captures the readable part of the event's URL.
    # For example, events/5/ug-sports-day/
    path("events/<int:pk>/<slug:slug>/", event_views.event_detail, name="event_detail"),


############################################ User Accounts ##############################################################
#########################################################################################################################

    # Uses Django's existing LoginView to handle users logging
    # into their accounts, including checking their credentials
    # and creating their login session.
    # template_name tells Django to use our own login HTML page.
    # authentication_form=None allows Django to use its default login form.
    # as_view() allows Django's class-based LoginView to handle requests.
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html", authentication_form=None), name="login"),

    # Uses Django's existing LogoutView to log users out of
    # their accounts and clear their login session.
    # Django handles logout through a POST request.
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),

    # Takes new users to our signup page, where they can
    # enter their information and create an account.
    path("accounts/signup/", account_views.signup, name="signup"),

    # Takes registered users to their profile page,
    # where they can view and update their account information.
    path("accounts/profile/", account_views.profile, name="profile"),

    # Uses Django's existing PasswordChangeView to allow
    # logged-in users to change their passwords.
    # template_name tells Django which HTML page to display.
    # success_url sends users back to their profile after
    # successfully changing their password.
    # extra_context provides the page heading and button text.
    path("accounts/password/", auth_views.PasswordChangeView.as_view(template_name="accounts/password.html", success_url="/accounts/profile/", extra_context={"title": "Change your password", "button": "Save new password"}), name="password_change"),

    # Takes registered users to the organizer request page,
    # where they can apply to become an approved event organizer.
    path("accounts/organizer-request/", account_views.organizer_request, name="organizer_request"),


############################################ Registered User RSVP ###########################################################
#############################################################################################################################

    # Displays the events that the logged-in user
    # has registered for on our Events Portal.
    path("rsvps/", rsvp_views.user_rsvp_list, name="my_rsvps"),

    # Allows registered users to view the details of
    # a particular reservation belonging to their account.
    # <uuid:pk> captures the reservation's unique UUID.
    path("rsvps/<uuid:pk>/", rsvp_views.rsvp_mgmt_page, name="rsvp_detail"),

    # Allows registered users to edit their reservation details.
    # Passes "edit" to our manage function so it knows
    # which action the user wants to carry out.
    path("rsvps/<uuid:pk>/edit/", rsvp_views.rsvp_mgmt_page, {"action": "edit"}, name="rsvp_edit"),

    # Allows registered users to cancel their reservation.
    # Passes "delete" to our manage function so it knows
    # that the user wants to remove their RSVP.
    path("rsvps/<uuid:pk>/delete/", rsvp_views.rsvp_mgmt_page, {"action": "delete"}, name="rsvp_delete"),

    # Allows registered users to access their QR confirmation
    # if the organizer has enabled this option for the event.
    # Passes "qr" to our manage function.
    path("rsvps/<uuid:pk>/qr/", rsvp_views.rsvp_mgmt_page, {"action": "qr"}, name="rsvp_qr"),


############################################# Guest user RSVPs #############################################################
#############################################################################################################################

    # Allows guests to view their reservation without having
    # to create an account or log into our Events Portal.
    # <uuid:pk> identifies the reservation.
    # <str:token> captures the private token used to verify guest access.
    # The private token is separate from the UUID used in the QR code,
    # so having the QR code alone does not grant access to manage the RSVP.
    path("rsvps/guest/<uuid:pk>/<str:token>/", rsvp_views.rsvp_mgmt_page, name="guest_detail"),

    # Allows guests to edit their reservation using their
    # private management link.
    # Passes the RSVP ID, private token and edit action
    # to our manage function.
    path("rsvps/guest/<uuid:pk>/<str:token>/edit/", rsvp_views.rsvp_mgmt_page, {"action": "edit"}, name="guest_edit"),

    # Allows guests to cancel their reservation using
    # their private management link.
    # Passes "delete" to our manage function.
    path("rsvps/guest/<uuid:pk>/<str:token>/delete/", rsvp_views.rsvp_mgmt_page, {"action": "delete"}, name="guest_delete"),

    # Allows guests to access their QR confirmation using
    # their private management link, provided the organizer
    # has enabled QR confirmations for the event.
    path("rsvps/guest/<uuid:pk>/<str:token>/qr/", rsvp_views.rsvp_mgmt_page, {"action": "qr"}, name="guest_qr"),


    ############################################# Organizer Pages ###############################################################
    #############################################################################################################################

    # Takes organizers to their event management page,
    # where they can view the events they are allowed to manage.
    path("organizer/", event_views.organizer_events, name="organizer_events"),

    # Takes organizers to the event creation form,
    # where they can enter the details of a new event.
    # Uses event_edit without providing an existing event ID,
    # which lets the function know we are creating a new event.
    path("organizer/events/new/", event_views.event_edit, name="event_create"),

    # Takes organizers to the management page for a particular event.
    # The event's numerical ID identifies which event to display.
    path("organizer/events/<int:pk>/", event_views.organizer_event, name="organizer_event"),

    # Allows organizers to edit the details of an existing event.
    # Unlike the event creation URL, this passes the event's ID
    # to our event_edit function so it knows which event to update.
    path("organizer/events/<int:pk>/edit/", event_views.event_edit, name="event_edit"),

    # Allows organizers to submit a draft or previously rejected
    # event for administrator approval.
    # Passes "submit" to our event_action function.
    path("organizer/events/<int:pk>/submit/", event_views.event_action, {"action": "submit"}, name="event_submit"),

    # Allows organizers to cancel a published event.
    # Passes "cancel" to our event_action function.
    # Existing RSVPs are kept, but new registrations are blocked.
    path("organizer/events/<int:pk>/cancel/", event_views.event_action, {"action": "cancel"}, name="event_cancel"),

    # Allows organizers to permanently delete an unused draft.
    # Passes "delete" to our event_action function, which checks
    # whether the event can be safely deleted.
    path("organizer/events/<int:pk>/delete/", event_views.event_action, {"action": "delete"}, name="event_delete"),

    # Allows organizers to view the people who have registered
    # for a particular event they are allowed to manage.
    path("organizer/events/<int:pk>/registrants/", report_views.registrants, name="registrants"),


    ############################################# Reports #######################################################################
    #############################################################################################################################

    # Takes authorized users to the reporting dashboard,
    # where they can view event and registration information.
    # Organizers can view reports for their own events,
    # while administrators can access reports across the portal.
    path("reports/", report_views.dashboard, name="reports"),

    # Allows authorized users to download report information
    # as a CSV file, which can be opened using applications
    # such as Microsoft Excel.
    # The export function checks which information the user
    # is allowed to access.
    path("reports/export/", report_views.export_csv, name="export_csv"),


    #   ############################################# Administrator Pages ############################################################
        #############################################################################################################################

    # Takes administrators to our custom administration dashboard.
    # We created our own dashboard to maintain the same appearance
    # as the rest of our Events Portal.
    path("manage/", report_views.admin_dashboard, name="admin_dashboard"),

    # Allows administrators to review requests submitted
    # by registered users who want to become organizers.
    # The request's ID identifies which application to review.
    path("manage/requests/<int:pk>/", account_views.review_organizer, name="review_organizer"),

    # Allows administrators to review events submitted
    # by organizers and decide whether to approve or reject them.
    # The event's ID identifies which event to review.
    path("manage/events/<int:pk>/review/", event_views.event_review, name="event_review"),


############################################# Administrator User Management ############################################################
########################################################################################################################################

    # Takes administrators to the user management page,
    # where they can view the accounts registered on our portal.
    path("manage/users/", management_views.users, name="manage_users"),

    # Allows administrators to create new user accounts.
    path("manage/users/new/", management_views.user_create, name="user_create"),

    # Allows administrators to update an existing user's
    # account information and available account settings.
    # The user's ID identifies which account to update.
    path("manage/users/<int:pk>/edit/", management_views.user_edit, name="user_edit"),

    # Allows administrators to request the deletion of a user account.
    # Our user_delete function handles the checks required
    # before the account can be deleted.
    path("manage/users/<int:pk>/delete/", management_views.user_delete, name="user_delete"),


############################################# Administrator Category Management ############################################################
############################################################################################################################################

    # Takes administrators to the category management page,
    # where they can view the different event categories.
    path("manage/categories/", management_views.categories, name="manage_categories"),

    # Allows administrators to create a new event category,
    # such as sports, seminars or workshops.
    # Uses category_edit without providing a category ID,
    # letting the function know we are creating a new category.
    path("manage/categories/new/", management_views.category_edit, name="category_create"),

    # Allows administrators to update an existing event category.
    # Passes the category's ID to category_edit so it knows
    # which category needs to be updated.
    path("manage/categories/<int:pk>/edit/", management_views.category_edit, name="category_edit"),

    # Allows administrators to request the deletion of
    # an event category.
    # Our category_delete function handles the deletion checks.
    # Categories being used by existing events are protected from deletion.
    path("manage/categories/<int:pk>/delete/", management_views.category_delete, name="category_delete"),


############################################# Built in Django Admin ####################################################################
########################################################################################################################################

    # Gives authorized staff members access to Django's
    # built-in administration dashboard, which is separate
    # from the custom administration dashboard we created.
    # For example, http://localhost:8000/django-admin/
    path("django-admin/", admin.site.urls),
]