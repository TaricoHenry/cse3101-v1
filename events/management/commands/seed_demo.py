"""Create repeatable synthetic demo data without resetting existing edits."""
# Read configuration from environment variables and select Django's settings module.
import os
# Generate unpredictable synthetic guest secrets when seeding local data.
import secrets
# Generate or read UUID references for RSVP records and form attempts.
import uuid
# Build future demo dates relative to the current time.
from datetime import timedelta

# Reuse Django user/group support instead of storing editable role strings.
from django.contrib.auth.models import Group
# Define the demo-data management command and its setup errors.
from django.core.management.base import BaseCommand, CommandError
# Use timezone-aware dates and times throughout the project.
from django.utils import timezone

# Bring in the project's OrganizerRequest, User definitions used by this file.
from accounts.models import OrganizerRequest, User
# Bring in the project's Event, EventCategory definitions used by this file.
from events.models import Event, EventCategory
# Bring in the project's RSVP definitions used by this file.
from rsvps.models import RSVP
# Bring in the project's hash_guest_tok definitions used by this file.
from rsvps.services import hash_guest_tok


# Make the demo seeding function available as a manage.py command.
class Command(BaseCommand):
    # Describe this command in Django's manage.py help output.
    help = "Create synthetic demo users, events and registrations (does not overwrite existing records)."

    # Create synthetic demo data while preserving existing records and edits.
    def handle(self, *args, **options):
        # Read the local demo password from the environment, without printing it.
        password = os.getenv("DEMO_PASSWORD", "")
        # Stop seeding when no local demo password was configured.
        if not password:
            # Stop the invalid operation and report this specific explanation to its caller.
            raise CommandError("Set DEMO_PASSWORD in .env before seeding demo accounts.")
        # Reuse the existing matching record or create it once if it is missing.
        group, unused = Group.objects.get_or_create(name="Organizers")
        # A shared demo password is deliberately for local synthetic accounts only.
        users = {}
        # Handle each (key, first, last) from this explicit set of demo records or source files.
        for key, first, last in [
            # Define the synthetic administrator and primary organizer account names.
            ("admin", "Demo", "Administrator"), ("organizer", "Alicia", "Demo"),
            # Define the synthetic attendee and organizer-applicant account names.
            ("attendee", "Ravi", "Demo"), ("applicant", "Nadia", "Demo"),
            # Add a second organizer for demonstrating ownership restrictions.
            ("other-organizer", "Daniel", "Demo"),
        # Finish the explicit list of demo entries used by this loop.
        ]:
            # Reuse the existing matching record or create it once if it is missing.
            user, created = User.objects.get_or_create(email=f"{key}@ug-demo.example", defaults={
                # Store the person's first name.
                "first_name": first, "last_name": last, "phone": "+5926001234",
                # Grant the administrator flags only to the synthetic admin entry.
                "is_staff": key == "admin", "is_superuser": key == "admin",
            })
            # Set the demo password only for a new account, preserving an existing password.
            if created:
                # Hash the supplied password using Django's password hasher.
                user.set_password(password)
                # Save this validated object or generated file using the prepared values.
                user.save()
            # Give only the two organizer demo accounts membership in the Organizers group.
            if key in ["organizer", "other-organizer"]:
                # Grant organizer membership through Django's group relation.
                user.groups.add(group)
            # Keep this synthetic account available under its demo role name.
            users[key] = user

        # Prepare the active or currently selected event categories for the form.
        categories = {}
        # Handle each (name, description) from this explicit set of demo records or source files.
        for name, description in [
            # Define the Technology demo category and its explanation.
            ("Technology", "Practical ideas, computing and innovation."),
            # Define the Campus life demo category and its explanation.
            ("Campus life", "Connections, clubs and shared campus moments."),
            # Define the Arts and culture demo category and its explanation.
            ("Arts & culture", "Creative expression and Guyanese culture."),
            # Define the Careers demo category and its explanation.
            ("Careers", "Skills and conversations for your next step."),
        # Finish the explicit list of demo entries used by this loop.
        ]:
            # Reuse the existing matching record or create it once if it is missing.
            category, unused = EventCategory.objects.get_or_create(name=name, defaults={"description": description})
            # Keep this category object available when creating the demo events.
            categories[name] = category

        # Dates are relative to seeding day, so a fresh installation has open events.
        now = timezone.now()
        # Define the synthetic examples for each RSVP field and access mode.
        examples = [
            # Seed a public event collecting both contacts and providing QR confirmation.
            ("Build your first Django website", "Technology", 3, True, True, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            # Seed a public name-only event with QR confirmation enabled.
            ("Campus connections afternoon", "Campus life", 5, False, False, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            # Seed a public event collecting email but no WhatsApp number.
            ("Creative voices: Guyana in focus", "Arts & culture", 7, True, False, False, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            # Seed a published event that requires login and collects both contacts.
            ("Your next chapter: careers conversation", "Careers", 9, True, True, False, Event.Access.LOGIN, Event.Status.PUBLISHED),
            # Seed a public event collecting WhatsApp only, with downloadable QR confirmation.
            ("Student technology showcase", "Technology", 11, False, True, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            # Seed a public name-only event without QR confirmation.
            ("Clubs and societies meet-up", "Campus life", 13, False, False, False, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            # Seed a pending event so the administrator can demonstrate initial publication review.
            ("Open mic on campus", "Arts & culture", 15, True, False, False, Event.Access.PUBLIC, Event.Status.PENDING),
            # Seed an unpublished draft that the organizer can edit and submit.
            ("A new workshop idea", "Technology", 17, True, True, False, Event.Access.PUBLIC, Event.Status.DRAFT),
        ]
        # Keep the seeded event references for this command's local work.
        stored_events = []
        # Handle each (index, (title, category, days, email, phone, qr, access, status)) from this explicit set of demo records or source files.
        for index, (title, category, days, email, phone, qr, access, status) in enumerate(examples):
            # Choose a future demo start time relative to the day seeding runs.
            start = (now + timedelta(days=days)).replace(hour=18, minute=0, second=0, microsecond=0)
            # Reuse the existing matching record or create it once if it is missing.
            event, created = Event.objects.get_or_create(title=title, organizer=users["organizer"], defaults={
                # Link the event to its category; PROTECT prevents deleting a category in use.
                "category": categories[category], "description": f"Join the University of Guyana community for {title.lower()}.\n\nExpect useful conversations, a welcoming atmosphere and a chance to meet people across campus. This is synthetic demonstration data for the CSE3101 project.",
                # Store the event location displayed to visitors.
                "venue": "Turkeyen Campus · Learning Resource Centre" if index % 2 == 0 else "Turkeyen Campus · Student Centre",
                # Store the event start date and time.
                "starts_at": start, "ends_at": start + timedelta(hours=2),
                # Store the earliest time at which the event accepts a new RSVP.
                "registration_opens_at": now - timedelta(days=1),
                # Store the time after which the event stops accepting new RSVPs.
                "registration_closes_at": start - timedelta(hours=1),
                # Store the maximum number of reservations available for the event.
                "capacity": 40 + index * 10, "status": status,
                # Choose whether a guest may RSVP or must sign in first.
                "registration_access": access, "collect_email": email,
                # Choose whether new RSVPs show and require a WhatsApp number.
                "collect_whatsapp_number": phone, "qr_confirmation_enabled": qr,
                # Keep the administrator who made the initial publication decision.
                "initial_reviewer": users["admin"] if status == Event.Status.PUBLISHED else None,
                # Keep the time of the initial publication review.
                "initial_reviewed_at": now if status == Event.Status.PUBLISHED else None,
            })
            # Keep this seeded event in the command's local list of event objects.
            stored_events.append(event)
            # Only the initial creation seeds reservations. Restarting never restores deletions.
            if created and status == Event.Status.PUBLISHED:
                # Create this database row using the values prepared below.
                RSVP.objects.create(
                    # Link this RSVP to its event and protect the referenced event from deletion.
                    event=event, attendee_user=users["attendee"], attendee_name="Ravi Demo",
                    # Store the email collected for this RSVP; NULL allows events that do not collect it.
                    email_snapshot="attendee@ug-demo.example" if email else None,
                    # Store the collected international phone number, or NULL when not collected.
                    whatsapp_e164="+5926001234" if phone else None,
                    # Record whether the reservation came from a guest or a signed-in account.
                    registration_source="ACCOUNT", submission_key=uuid.uuid4(),
                )
                # Login-required seed events must not contain guest-created RSVPs.
                if access == Event.Access.PUBLIC:
                    # Create this database row using the values prepared below.
                    RSVP.objects.create(
                        # Link this RSVP to its event and protect the referenced event from deletion.
                        event=event, attendee_name="Guest Demo", registration_source="GUEST",
                        # Store the email collected for this RSVP; NULL allows events that do not collect it.
                        email_snapshot=f"guest{index}@ug-demo.example" if email else None,
                        # Store the collected international phone number, or NULL when not collected.
                        whatsapp_e164=f"+592600200{index}" if phone else None,
                        # Identify one form attempt so repeating that attempt does not reserve another seat.
                        submission_key=uuid.uuid4(), management_token_hash=hash_guest_tok(secrets.token_urlsafe(32)),
                    )
        # Pending review examples help demonstrate the administrator dashboard.
        if not users["applicant"].organizer_requests.exists() and not users["applicant"].is_organizer:
            # Create this database row using the values prepared below.
            OrganizerRequest.objects.create(requester=users["applicant"], reason="I would like to organize student learning sessions and club events.")
        # Print Django's success message without exposing any account password or guest secret.
        self.stdout.write(self.style.SUCCESS("Demo data is ready. Existing edits, passwords and RSVP deletions were preserved."))
