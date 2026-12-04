"""A readable URL list connects page addresses to their view functions."""
# Use Django's built-in administrator site.
from django.contrib import admin
# Use Django's authenticated account and session handling.
from django.contrib.auth import views as auth_views
# Connect each readable URL pattern to its Django view.
from django.urls import path

# Bring in the project's management_views, account_views definitions used by this file.
from accounts import management_views, views as account_views
# Bring in the project's event_views definitions used by this file.
from events import views as event_views
# Bring in the project's report_views definitions used by this file.
from reports import views as report_views
# Bring in the project's rsvp_views definitions used by this file.
from rsvps import views as rsvp_views

# Keep all named portal routes in this readable list; route order also matters.
urlpatterns = [
    # Public catalog and event registration.
    path("", event_views.catalog, name="catalog"),
    # Connect this address to the register rsvp page while keeping the existing URL name.
    path("events/<int:event_id>/rsvp/", rsvp_views.rsvp_reg_page, name="register_rsvp"),
    # Connect this address to the event detail page while keeping the existing URL name.
    path("events/<int:pk>/<slug:slug>/", event_views.event_detail, name="event_detail"),
    # Django handles password checking, sessions and POST-only logout.
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html", authentication_form=None), name="login"),
    # Connect this address to the logout page while keeping the existing URL name.
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Connect this address to the signup page while keeping the existing URL name.
    path("accounts/signup/", account_views.signup, name="signup"),
    # Connect this address to the profile page while keeping the existing URL name.
    path("accounts/profile/", account_views.profile, name="profile"),
    # Connect this address to the accounts/password.html page while keeping the existing URL name.
    path("accounts/password/", auth_views.PasswordChangeView.as_view(template_name="accounts/password.html", success_url="/accounts/profile/", extra_context={"title": "Change your password", "button": "Save new password"}), name="password_change"),
    # Connect this address to the organizer request page while keeping the existing URL name.
    path("accounts/organizer-request/", account_views.organizer_request, name="organizer_request"),
    # Private account-owned RSVP routes.
    path("rsvps/", rsvp_views.user_rsvp_list, name="my_rsvps"),
    # Connect this address to the rsvp detail page while keeping the existing URL name.
    path("rsvps/<uuid:pk>/", rsvp_views.rsvp_mgmt_page, name="rsvp_detail"),
    # Connect this address to the rsvp edit page while keeping the existing URL name.
    path("rsvps/<uuid:pk>/edit/", rsvp_views.rsvp_mgmt_page, {"action": "edit"}, name="rsvp_edit"),
    # Connect this address to the rsvp delete page while keeping the existing URL name.
    path("rsvps/<uuid:pk>/delete/", rsvp_views.rsvp_mgmt_page, {"action": "delete"}, name="rsvp_delete"),
    # Connect this address to the rsvp qr page while keeping the existing URL name.
    path("rsvps/<uuid:pk>/qr/", rsvp_views.rsvp_mgmt_page, {"action": "qr"}, name="rsvp_qr"),
    # Guest routes contain a separate secret, never just the UUID from the QR.
    path("rsvps/guest/<uuid:pk>/<str:token>/", rsvp_views.rsvp_mgmt_page, name="guest_detail"),
    # Connect this address to the guest edit page while keeping the existing URL name.
    path("rsvps/guest/<uuid:pk>/<str:token>/edit/", rsvp_views.rsvp_mgmt_page, {"action": "edit"}, name="guest_edit"),
    # Connect this address to the guest delete page while keeping the existing URL name.
    path("rsvps/guest/<uuid:pk>/<str:token>/delete/", rsvp_views.rsvp_mgmt_page, {"action": "delete"}, name="guest_delete"),
    # Connect this address to the guest qr page while keeping the existing URL name.
    path("rsvps/guest/<uuid:pk>/<str:token>/qr/", rsvp_views.rsvp_mgmt_page, {"action": "qr"}, name="guest_qr"),
    # Organizer screens and confirmed state changes.
    path("organizer/", event_views.organizer_events, name="organizer_events"),
    # Connect this address to the event create page while keeping the existing URL name.
    path("organizer/events/new/", event_views.event_edit, name="event_create"),
    # Connect this address to the organizer event page while keeping the existing URL name.
    path("organizer/events/<int:pk>/", event_views.organizer_event, name="organizer_event"),
    # Connect this address to the event edit page while keeping the existing URL name.
    path("organizer/events/<int:pk>/edit/", event_views.event_edit, name="event_edit"),
    # Connect this address to the event submit page while keeping the existing URL name.
    path("organizer/events/<int:pk>/submit/", event_views.event_action, {"action": "submit"}, name="event_submit"),
    # Connect this address to the event cancel page while keeping the existing URL name.
    path("organizer/events/<int:pk>/cancel/", event_views.event_action, {"action": "cancel"}, name="event_cancel"),
    # Connect this address to the event delete page while keeping the existing URL name.
    path("organizer/events/<int:pk>/delete/", event_views.event_action, {"action": "delete"}, name="event_delete"),
    # Connect this address to the registrants page while keeping the existing URL name.
    path("organizer/events/<int:pk>/registrants/", report_views.registrants, name="registrants"),
    # Reports always filter by the authenticated user's role and ownership.
    path("reports/", report_views.dashboard, name="reports"),
    # Connect this address to the export csv page while keeping the existing URL name.
    path("reports/export/", report_views.export_csv, name="export_csv"),
    # Custom administration keeps the main demo in the same visual style.
    path("manage/", report_views.admin_dashboard, name="admin_dashboard"),
    # Connect this address to the review organizer page while keeping the existing URL name.
    path("manage/requests/<int:pk>/", account_views.review_organizer, name="review_organizer"),
    # Connect this address to the event review page while keeping the existing URL name.
    path("manage/events/<int:pk>/review/", event_views.event_review, name="event_review"),
    # Connect this address to the manage users page while keeping the existing URL name.
    path("manage/users/", management_views.users, name="manage_users"),
    # Connect this address to the user create page while keeping the existing URL name.
    path("manage/users/new/", management_views.user_create, name="user_create"),
    # Connect this address to the user edit page while keeping the existing URL name.
    path("manage/users/<int:pk>/edit/", management_views.user_edit, name="user_edit"),
    # Connect this address to the user delete page while keeping the existing URL name.
    path("manage/users/<int:pk>/delete/", management_views.user_delete, name="user_delete"),
    # Connect this address to the manage categories page while keeping the existing URL name.
    path("manage/categories/", management_views.categories, name="manage_categories"),
    # Connect this address to the category create page while keeping the existing URL name.
    path("manage/categories/new/", management_views.category_edit, name="category_create"),
    # Connect this address to the category edit page while keeping the existing URL name.
    path("manage/categories/<int:pk>/edit/", management_views.category_edit, name="category_edit"),
    # Connect this address to the category delete page while keeping the existing URL name.
    path("manage/categories/<int:pk>/delete/", management_views.category_delete, name="category_delete"),
    # Connect this address to the selected page while keeping the existing URL name.
    path("django-admin/", admin.site.urls),
]
