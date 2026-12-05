####################################################################################
##Tarico Henry.                   ##################################################
####################################################################################


# file that seeds the project with test and demo data.
# Note that we took real events from our emails an built a csv file that we used to see the test data.

## scrip takes the event csv sheet and seeds some test data for the platform demo ###


# Read the local demo password without copying it into the source or output.
import os
# Read the bundled event data with Python's standard CSV reader.
import csv
# Generate separate, unpredictable secrets for synthetic guest bookings.
import secrets
# Give every RSVP and form attempt its own UUID reference.
import uuid
# Convert the sheet's day/month/year dates into Python date-time values.
from datetime import datetime
# Locate the bundled sheet independently of the terminal's current folder.
from pathlib import Path

# Use Django's existing group system for organizer permissions.
from django.contrib.auth.models import Group
# Explain invalid event data as a management-command error.
from django.core.exceptions import ValidationError
# Expose the seed operation through manage.py and report setup problems clearly.
from django.core.management.base import BaseCommand, CommandError
# Save seed changes together and lock events while changing their seat usage.
from django.db import transaction
# Interpret the sheet's dates in the project's America/Guyana timezone.
from django.utils import timezone
# Keep each seed event's identity stable even when its title is edited later.
from django.utils.text import slugify

# Reuse the portal's existing account and organizer-request tables.
from accounts.models import OrganizerRequest, User
# Reuse the existing event and category tables without adding a new schema.
from events.models import Event, EventCategory
# Store synthetic registrations in the same table as ordinary RSVPs.
from rsvps.models import RSVP
# Hash guest secrets and record preferences without calling the notification hook.
from rsvps.services import get_pref_fields, hash_guest_tok


# Identify only the original eight event titles for the optional replacement step.
LEGACY_TITLES = [
    # These six events were the original published examples.
    "Build your first Django website", "Campus connections afternoon",
    "Creative voices: Guyana in focus", "Your next chapter: careers conversation",
    "Student technology showcase", "Clubs and societies meet-up",
    # The original pending and draft examples are also being replaced.
    "Open mic on campus", "A new workshop idea",
]

# Recognize old category descriptions so cleanup preserves independently edited categories.
LEGACY_CATEGORIES = {
    # These were used only by the original eight sample events.
    "Technology": "Practical ideas, computing and innovation.",
    "Campus life": "Connections, clubs and shared campus moments.",
    "Arts & culture": "Creative expression and Guyanese culture.",
    "Careers": "Skills and conversations for your next step.",
}

# Translate the original spreadsheet headers, including its spelling, into model fields.
CSV_FIELDS = {
    # Keep title, category, description and venue editable in the original sheet format.
    "Title": "title", "Category": "category", "Description": "description", "Venue": "venue",
    # Map the event and registration date columns without changing their meaning.
    "Starts at": "starts_at", "Ends at": "ends_at",
    "Registration Opens At": "registration_opens_at", "Registration Closes at": "registration_closes_at",
    # Retain the supplied capacities and existing guest/login access settings.
    "Capacity": "capacity", "Registration Acesss": "registration_access",
    # Map the event's contact collection and downloadable QR switches.
    "Collect and Require email": "collect_email",
    "Collect and require WhatsApp number": "collect_whatsapp_number",
    "Enable downloadable QR confirmation": "qr_confirmation_enabled",
}


# Make this file available as the seed_demo management command.
class Command(BaseCommand):
    # Explain that ordinary reruns preserve existing records and RSVP deletions.
    help = "Seed the supplied events and synthetic RSVPs without overwriting existing records."

    # Offer an explicit option for replacing the original demo dataset.
    def add_arguments(self, parser):
        # Keep deletion separate from the ordinary repeatable startup command.
        parser.add_argument(
            # Name the option used once when moving from the old eight events.
            "--remove-legacy", action="store_true",
            # Explain exactly which data this option removes.
            help="Delete the original eight demo-organizer events, their RSVPs and unused sample categories.",
        )

    # Roll back the whole operation if an event or registration cannot be saved.
    @transaction.atomic
    # Create the supplied dataset while preserving existing edits and passwords.
    def handle(self, *args, **options):
        # Require an explicitly configured password for these local demo accounts.
        password = os.getenv("DEMO_PASSWORD", "")
        # Stop before creating data when no password has been supplied.
        if not password:
            # Describe the missing setting without revealing credentials.
            raise CommandError("Set DEMO_PASSWORD in .env before seeding demo accounts.")

        # Read the CSV before making changes to the database.
        rows = self.read_events()
        # Create the existing demo roles and twelve sample attendee accounts.
        users, attendees = self.create_users(password)
        # Remove the old dataset only when the replacement option is requested.
        removed = self.remove_legacy_events(users["organizer"]) if options["remove_legacy"] else 0
        # Count new events so the result is easy to verify.
        created_events = 0
        # Keep RSVP totals separate from event totals in the output.
        created_rsvps = 0

        # Process each event in the order supplied in the sheet.
        for index, row in enumerate(rows):
            # Reuse categories without overwriting their descriptions or active state.
            category, unused = EventCategory.objects.get_or_create(name=row["category"])
            # Prepare model fields without the CSV-only category name.
            details = {name: value for name, value in row.items() if name != "category"}
            # Attach the category record to this event.
            details["category"] = category
            # Publish these local examples so they appear in the public catalog.
            details["status"] = Event.Status.PUBLISHED
            # Attribute initial sample approval to the synthetic administrator.
            details["initial_reviewer"] = users["admin"]
            # Record the time the sample publication was prepared.
            details["initial_reviewed_at"] = timezone.now()
            # Validate dates, lengths and capacity before inserting the event.
            candidate = Event(organizer=users["organizer"], **details)
            # Turn invalid CSV values into a readable error and roll back this run.
            try:
                # Apply the same model rules used when saving events in the app.
                candidate.full_clean()
            # Avoid leaving half of the dataset saved after a validation failure.
            except ValidationError as error:
                # Identify the CSV event rather than silently truncating its fields.
                raise CommandError(f"Event row {index + 2}: {error}") from error
            # The saved slug stays stable after title edits; defaults preserve those edits.
            event, created = Event.objects.get_or_create(
                # Keep events belonging to other organizers outside this operation.
                slug=slugify(row["title"]), organizer=users["organizer"], defaults=details,
            )
            # Seed RSVPs only for new events, preserving later edits and deletions.
            if created:
                # Record that this run inserted one of the supplied events.
                created_events += 1
                # Add varied guest/account counts within the event's policy and capacity.
                created_rsvps += self.create_rsvps(event, attendees, index)

        # Keep the pending organizer-request example without duplicating it.
        applicant = users["applicant"]
        # Leave existing requests and organizer decisions intact.
        if not applicant.organizer_requests.exists() and not applicant.is_organizer:
            # Give the administrator a synthetic application to review.
            OrganizerRequest.objects.create(
                # Link this request to the existing demo applicant account.
                requester=applicant, reason="I would like to organize student learning sessions and club events.",
            )
        # Report counts only; never print passwords, guest secrets or private links.
        self.stdout.write(self.style.SUCCESS(
            # Explain what changed and what ordinary reruns preserve.
            f"Demo data ready: {created_events} events and {created_rsvps} synthetic RSVPs created; "
            f"{removed} legacy events removed. Existing edits, passwords and RSVP deletions were preserved."
        ))

    # Read the final sheet bundled with the app rather than a Downloads path.
    def read_events(self):
        # Locate events/data relative to this management-command file.
        path = Path(__file__).resolve().parents[2] / "data" / "demo_events.csv"
        # Convert the sheet labels to the app's existing access choices.
        access_choices = {"Guest Only": Event.Access.PUBLIC, "Login Required": Event.Access.LOGIN}
        # Reject misspelled switches rather than silently treating them as false.
        boolean_choices = {"Yes": True, "No": False}
        # Collect parsed rows before touching existing records.
        rows = []
        # Allow quoted descriptions and venues to contain multiple lines.
        with path.open(encoding="utf-8-sig", newline="") as source:
            # Read the original spreadsheet headings, including surrounding spaces.
            for number, row in enumerate(csv.DictReader(source), start=2):
                # Report malformed seed values with their event row number.
                try:
                    # Remove accidental leading tabs and surrounding spaces.
                    row = {name.strip(): value.strip() for name, value in row.items()}
                    # Translate only the expected spreadsheet columns into model fields.
                    row = {field: row[column] for column, field in CSV_FIELDS.items()}
                    # Convert each event and registration timestamp without shifting its date.
                    for name in ["starts_at", "ends_at", "registration_opens_at", "registration_closes_at"]:
                        # Read the supplied day/month/year and 12-hour time.
                        local_time = datetime.strptime(row[name], "%d/%m/%Y – %I:%M %p")
                        # Attach Guyana's timezone rather than assuming UTC.
                        row[name] = timezone.make_aware(local_time, timezone.get_default_timezone())
                    # Store capacity as an integer for validation and seat counts.
                    row["capacity"] = int(row["capacity"])
                    # Guests welcome also permits account RSVPs under the existing policy.
                    row["registration_access"] = access_choices[row["registration_access"]]
                    # Convert the email, WhatsApp and QR switches into booleans.
                    for name in ["collect_email", "collect_whatsapp_number", "qr_confirmation_enabled"]:
                        # Accept only the explicit Yes/No values in the sheet.
                        row[name] = boolean_choices[row[name]]
                # Stop if a required value is missing or has an invalid format.
                except (ValueError, KeyError, AttributeError) as error:
                    # Avoid importing only part of an invalid sheet.
                    raise CommandError(f"Check the values in demo_events.csv row {number}.") from error
                # Keep this parsed event ready for model validation and saving.
                rows.append(row)
        # Do not remove the old dataset if the replacement file is empty.
        if not rows:
            # Explain the missing source data before making changes.
            raise CommandError("demo_events.csv must contain at least one event.")
        # Return events in their original sheet order.
        return rows

    # Create role accounts and enough distinct attendees for useful report totals.
    def create_users(self, password):
        # Reuse Django groups instead of adding a separate role field.
        group, unused = Group.objects.get_or_create(name="Organizers")
        # Keep the five existing role addresses compatible with the README.
        names = [
            # Retain the administrator and primary organizer.
            ("admin", "Demo", "Administrator"), ("organizer", "Alicia", "Demo"),
            # Retain the primary attendee and organizer applicant.
            ("attendee", "Ravi", "Demo"), ("applicant", "Nadia", "Demo"),
            # Retain the second organizer for permission demonstrations.
            ("other-organizer", "Daniel", "Demo"),
        ]
        # Give extra attendees readable, clearly synthetic names.
        extra_names = ["Amara", "Dev", "Imani", "Joel", "Kavita", "Leah", "Malik", "Nia", "Omar", "Priya", "Troy"]
        # Number additional attendees from two because the original account is first.
        for number, first_name in enumerate(extra_names, start=2):
            # Store only reserved .example addresses for sample attendees.
            names.append((f"attendee-{number:02d}", first_name, "Demo"))
        # Keep role accounts available by their short demo names.
        users = {}
        # Create missing accounts without changing existing profiles or passwords.
        for number, (key, first, last) in enumerate(names, start=1):
            # Keep the account lookup stable across repeated seed runs.
            user, created = User.objects.get_or_create(email=f"{key}@ug-demo.example", defaults={
                # Mark names as demo data and use sample contact numbers.
                "first_name": first, "last_name": last, "phone": f"+5926003{number:03d}",
                # Grant administrator privileges only to the admin account.
                "is_staff": key == "admin", "is_superuser": key == "admin",
            })
            # Never reset an existing account's password during startup.
            if created:
                # Hash the configured password through Django's normal password handling.
                user.set_password(password)
                # Save only the newly created account's password change.
                user.save(update_fields=["password"])
            # Give organizer tools only to the two explicit organizer accounts.
            if key in ["organizer", "other-organizer"]:
                # Repeated additions do not duplicate group membership.
                user.groups.add(group)
            # Keep the account for sample bookings and review records.
            users[key] = user
        # Give the original attendee examples on its My RSVPs page.
        attendees = [users["attendee"]]
        # Include the eleven extra sample attendees in a predictable order.
        attendees.extend(users[f"attendee-{number:02d}"] for number in range(2, 13))
        # Return role lookups and the attendee list.
        return users, attendees

    # Remove only the demo owner's eight named examples when explicitly requested.
    def remove_legacy_events(self, organizer):
        # Lock events before deleting reservations, matching the normal lock order.
        events = list(Event.objects.select_for_update().filter(
            # Match stable original slugs so renamed legacy examples are also replaced.
            organizer=organizer, slug__in=[slugify(title) for title in LEGACY_TITLES],
        ))
        # Keep only IDs selected by both the owner and title restrictions.
        event_ids = [event.pk for event in events]
        # Remove obsolete bookings first because their foreign key uses PROTECT.
        RSVP.objects.filter(event_id__in=event_ids).delete()
        # Delete the selected events without touching other event records.
        Event.objects.filter(pk__in=event_ids).delete()
        # Remove old sample categories only when unused and still carrying their original description.
        for name, description in LEGACY_CATEGORIES.items():
            # Preserve categories that have been edited or are still used by another event.
            EventCategory.objects.filter(name=name, description=description, events__isnull=True).delete()
        # Return only an event count, without exposing attendee details.
        return len(events)

    # Populate newly created events; reruns never restore deleted RSVPs.
    def create_rsvps(self, event, attendees, index):
        # Hold the event lock while counting and reserving seats.
        event = Event.objects.select_for_update().get(pk=event.pk)
        # Vary account counts between six and twelve for useful example reports.
        account_count = 6 + index % 7
        # Never add guest registrations to login-required events.
        guest_count = 6 + index * 3 if event.registration_access == Event.Access.PUBLIC else 0
        # Respect capacity even if the bundled sheet is changed later.
        if event.rsvps.count() + account_count + guest_count > event.capacity:
            # Roll back instead of changing the supplied capacity or overbooking.
            raise CommandError(f"Sample RSVP count exceeds capacity for {event.title}.")
        # Prepare account bookings before guest examples.
        bookings = []
        # Give each selected account one RSVP per event.
        for number, user in enumerate(attendees[:account_count], start=1):
            # Include contacts only when the event collects them.
            bookings.append({
                # Link synthetic account bookings to My RSVPs.
                "attendee_user": user, "attendee_name": user.get_full_name(), "registration_source": "ACCOUNT",
                # Capture the reserved account address only when email is enabled.
                "email_snapshot": user.email if event.collect_email else None,
                # Use distinct sample numbers for each account reservation.
                "whatsapp_e164": f"+5926003{number:03d}" if event.collect_whatsapp_number else None,
            })
        # Add public guest examples with no attached account.
        for number in range(1, guest_count + 1):
            # Keep names and contacts visibly synthetic in restricted reports.
            bookings.append({
                # Mark the booking as a guest reservation.
                "attendee_name": f"Guest Demo {number:03d}", "registration_source": "GUEST",
                # Name-only health events collect no email or WhatsApp data.
                "email_snapshot": f"guest{number:03d}@ug-demo.example" if event.collect_email else None,
                # Keep guest sample numbers separate from the account examples.
                "whatsapp_e164": f"+5926004{number:03d}" if event.collect_whatsapp_number else None,
                # Discard the raw secret so no guest management link is published.
                "management_token_hash": hash_guest_tok(secrets.token_urlsafe(32)),
            })
        # Save directly without calling any outbound notification hook.
        for number, booking in enumerate(bookings, start=1):
            # Include checked and declined preferences when WhatsApp is collected.
            booking["whatsapp_checkbox_submitted"] = bool(booking["whatsapp_e164"]) and number % 3 != 0
            # Record preference metadata while keeping live authorization false.
            booking.update(get_pref_fields(booking))
            # Use an independent UUID reference and submission key for each RSVP.
            RSVP.objects.create(event=event, submission_key=uuid.uuid4(), **booking)
        # Return the actual number of saved registrations.
        return len(bookings)
