"""Create repeatable synthetic demo data without resetting existing edits."""
import os
import secrets
import uuid
from datetime import timedelta

from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import OrganizerRequest, User
from events.models import Event, EventCategory
from rsvps.models import RSVP
from rsvps.services import token_hash


class Command(BaseCommand):
    help = "Create synthetic demo users, events and registrations (does not overwrite existing records)."

    def handle(self, *args, **options):
        password = os.getenv("DEMO_PASSWORD", "")
        if not password:
            raise CommandError("Set DEMO_PASSWORD in .env before seeding demo accounts.")
        group, unused = Group.objects.get_or_create(name="Organizers")
        # A shared demo password is deliberately for local synthetic accounts only.
        users = {}
        for key, first, last in [
            ("admin", "Demo", "Administrator"), ("organizer", "Alicia", "Demo"),
            ("attendee", "Ravi", "Demo"), ("applicant", "Nadia", "Demo"),
            ("other-organizer", "Daniel", "Demo"),
        ]:
            user, created = User.objects.get_or_create(email=f"{key}@ug-demo.example", defaults={
                "first_name": first, "last_name": last, "phone": "+5926001234",
                "is_staff": key == "admin", "is_superuser": key == "admin",
            })
            if created:
                user.set_password(password)
                user.save()
            if key in ["organizer", "other-organizer"]:
                user.groups.add(group)
            users[key] = user

        categories = {}
        for name, description in [
            ("Technology", "Practical ideas, computing and innovation."),
            ("Campus life", "Connections, clubs and shared campus moments."),
            ("Arts & culture", "Creative expression and Guyanese culture."),
            ("Careers", "Skills and conversations for your next step."),
        ]:
            category, unused = EventCategory.objects.get_or_create(name=name, defaults={"description": description})
            categories[name] = category

        # Dates are relative to seeding day, so a fresh installation has open events.
        now = timezone.now()
        examples = [
            ("Build your first Django website", "Technology", 3, True, True, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            ("Campus connections afternoon", "Campus life", 5, False, False, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            ("Creative voices: Guyana in focus", "Arts & culture", 7, True, False, False, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            ("Your next chapter: careers conversation", "Careers", 9, True, True, False, Event.Access.LOGIN, Event.Status.PUBLISHED),
            ("Student technology showcase", "Technology", 11, False, True, True, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            ("Clubs and societies meet-up", "Campus life", 13, False, False, False, Event.Access.PUBLIC, Event.Status.PUBLISHED),
            ("Open mic on campus", "Arts & culture", 15, True, False, False, Event.Access.PUBLIC, Event.Status.PENDING),
            ("A new workshop idea", "Technology", 17, True, True, False, Event.Access.PUBLIC, Event.Status.DRAFT),
        ]
        stored_events = []
        for index, (title, category, days, email, phone, qr, access, status) in enumerate(examples):
            start = (now + timedelta(days=days)).replace(hour=18, minute=0, second=0, microsecond=0)
            event, created = Event.objects.get_or_create(title=title, organizer=users["organizer"], defaults={
                "category": categories[category], "description": f"Join the University of Guyana community for {title.lower()}.\n\nExpect useful conversations, a welcoming atmosphere and a chance to meet people across campus. This is synthetic demonstration data for the CSE3101 project.",
                "venue": "Turkeyen Campus · Learning Resource Centre" if index % 2 == 0 else "Turkeyen Campus · Student Centre",
                "starts_at": start, "ends_at": start + timedelta(hours=2),
                "registration_opens_at": now - timedelta(days=1),
                "registration_closes_at": start - timedelta(hours=1),
                "capacity": 40 + index * 10, "status": status,
                "registration_access": access, "collect_email": email,
                "collect_whatsapp_number": phone, "qr_confirmation_enabled": qr,
                "initial_reviewer": users["admin"] if status == Event.Status.PUBLISHED else None,
                "initial_reviewed_at": now if status == Event.Status.PUBLISHED else None,
            })
            stored_events.append(event)
            # Only the initial creation seeds reservations. Restarting never restores deletions.
            if created and status == Event.Status.PUBLISHED:
                RSVP.objects.create(
                    event=event, attendee_user=users["attendee"], attendee_name="Ravi Demo",
                    email_snapshot="attendee@ug-demo.example" if email else None,
                    whatsapp_e164="+5926001234" if phone else None,
                    registration_source="ACCOUNT", submission_key=uuid.uuid4(),
                )
                # Login-required seed events must not contain guest-created RSVPs.
                if access == Event.Access.PUBLIC:
                    RSVP.objects.create(
                        event=event, attendee_name="Guest Demo", registration_source="GUEST",
                        email_snapshot=f"guest{index}@ug-demo.example" if email else None,
                        whatsapp_e164=f"+592600200{index}" if phone else None,
                        submission_key=uuid.uuid4(), management_token_hash=token_hash(secrets.token_urlsafe(32)),
                    )
        # Pending review examples help demonstrate the administrator dashboard.
        if not users["applicant"].organizer_requests.exists() and not users["applicant"].is_organizer:
            OrganizerRequest.objects.create(requester=users["applicant"], reason="I would like to organize student learning sessions and club events.")
        self.stdout.write(self.style.SUCCESS("Demo data is ready. Existing edits, passwords and RSVP deletions were preserved."))
