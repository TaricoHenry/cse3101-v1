"""A readable URL list connects page addresses to their view functions."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import management_views, views as account_views
from events import views as event_views
from reports import views as report_views
from rsvps import views as rsvp_views

urlpatterns = [
    # Public catalog and event registration.
    path("", event_views.catalog, name="catalog"),
    path("events/<int:event_id>/rsvp/", rsvp_views.register, name="register_rsvp"),
    path("events/<int:pk>/<slug:slug>/", event_views.event_detail, name="event_detail"),
    # Django handles password checking, sessions and POST-only logout.
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html", authentication_form=None), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/signup/", account_views.signup, name="signup"),
    path("accounts/profile/", account_views.profile, name="profile"),
    path("accounts/password/", auth_views.PasswordChangeView.as_view(template_name="accounts/password.html", success_url="/accounts/profile/", extra_context={"title": "Change your password", "button": "Save new password"}), name="password_change"),
    path("accounts/organizer-request/", account_views.organizer_request, name="organizer_request"),
    # Private account-owned RSVP routes.
    path("rsvps/", rsvp_views.my_rsvps, name="my_rsvps"),
    path("rsvps/<uuid:pk>/", rsvp_views.manage, name="rsvp_detail"),
    path("rsvps/<uuid:pk>/edit/", rsvp_views.manage, {"action": "edit"}, name="rsvp_edit"),
    path("rsvps/<uuid:pk>/delete/", rsvp_views.manage, {"action": "delete"}, name="rsvp_delete"),
    path("rsvps/<uuid:pk>/qr/", rsvp_views.manage, {"action": "qr"}, name="rsvp_qr"),
    # Guest routes contain a separate secret, never just the UUID from the QR.
    path("rsvps/guest/<uuid:pk>/<str:token>/", rsvp_views.manage, name="guest_detail"),
    path("rsvps/guest/<uuid:pk>/<str:token>/edit/", rsvp_views.manage, {"action": "edit"}, name="guest_edit"),
    path("rsvps/guest/<uuid:pk>/<str:token>/delete/", rsvp_views.manage, {"action": "delete"}, name="guest_delete"),
    path("rsvps/guest/<uuid:pk>/<str:token>/qr/", rsvp_views.manage, {"action": "qr"}, name="guest_qr"),
    # Organizer screens and confirmed state changes.
    path("organizer/", event_views.organizer_events, name="organizer_events"),
    path("organizer/events/new/", event_views.event_edit, name="event_create"),
    path("organizer/events/<int:pk>/", event_views.organizer_event, name="organizer_event"),
    path("organizer/events/<int:pk>/edit/", event_views.event_edit, name="event_edit"),
    path("organizer/events/<int:pk>/submit/", event_views.event_action, {"action": "submit"}, name="event_submit"),
    path("organizer/events/<int:pk>/cancel/", event_views.event_action, {"action": "cancel"}, name="event_cancel"),
    path("organizer/events/<int:pk>/delete/", event_views.event_action, {"action": "delete"}, name="event_delete"),
    path("organizer/events/<int:pk>/registrants/", report_views.registrants, name="registrants"),
    # Reports always filter by the authenticated user's role and ownership.
    path("reports/", report_views.dashboard, name="reports"),
    path("reports/export/", report_views.export_csv, name="export_csv"),
    # Custom administration keeps the main demo in the same visual style.
    path("manage/", report_views.admin_dashboard, name="admin_dashboard"),
    path("manage/requests/<int:pk>/", account_views.review_organizer, name="review_organizer"),
    path("manage/events/<int:pk>/review/", event_views.event_review, name="event_review"),
    path("manage/users/", management_views.users, name="manage_users"),
    path("manage/users/new/", management_views.user_create, name="user_create"),
    path("manage/users/<int:pk>/edit/", management_views.user_edit, name="user_edit"),
    path("manage/users/<int:pk>/delete/", management_views.user_delete, name="user_delete"),
    path("manage/categories/", management_views.categories, name="manage_categories"),
    path("manage/categories/new/", management_views.category_edit, name="category_create"),
    path("manage/categories/<int:pk>/edit/", management_views.category_edit, name="category_edit"),
    path("manage/categories/<int:pk>/delete/", management_views.category_delete, name="category_delete"),
    path("django-admin/", admin.site.urls),
]
