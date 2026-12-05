####################################################################################
##Tarico Henry.                   ##################################################
####################################################################################


# file that seeds the project with test and demo data.
# Note that we took real events from our emails an built a csv file that we used to see the test data.

## scrip takes the event csv sheet and seeds some test data for the platform demo ###


# get the local password from env , dont put it in the scrip or print it
import os
# csv reader for the event sheet we made from the emails
import csv
# make seperate random secrets for the test guest bookings
import secrets
# each test rsvp and form attempt needs its own uuid
import uuid
# turn the dates in our sheet into dates python can use
from datetime import datetime
# find the csv even if we run the command from another folder
from pathlib import Path

# django groups handle the organizer access for us
from django.contrib.auth.models import Group
# catch event data that doesnt pass validation
from django.core.exceptions import ValidationError
# these let us run seed_demo from manage.py and show setup errors
from django.core.management.base import BaseCommand, CommandError
# save the seed together . also lets us lock an event while adding seats
from django.db import transaction
# the dates from the sheet are in guyana time
from django.utils import timezone
# use the saved slug to find an event even after we edit its title
from django.utils.text import slugify

# our account and organizer request models
from accounts.models import OrganizerRequest, User
# event and category models that the app already uses
from events.models import Event, EventCategory
# test bookings go in the normal rsvp table too
from rsvps.models import RSVP
# hash the guest secret and set preferences . no emails from this seed
from rsvps.services import get_pref_fields, hash_guest_tok


# old 8 demo events . only these get removed when we ask for cleanup
LEGACY_TITLES = [
    # these were the old published examples
    "Build your first Django website", "Campus connections afternoon",
    "Creative voices: Guyana in focus", "Your next chapter: careers conversation",
    "Student technology showcase", "Clubs and societies meet-up",
    # old pending and draft examples are here too
    "Open mic on campus", "A new workshop idea",
]

# keep the old descriptions so cleanup doesnt remove categories we edited
LEGACY_CATEGORIES = {
    # categories from that first batch of demo events
    "Technology": "Practical ideas, computing and innovation.",
    "Campus life": "Connections, clubs and shared campus moments.",
    "Arts & culture": "Creative expression and Guyanese culture.",
    "Careers": "Skills and conversations for your next step.",
}

# match the csv colums to our model fields . keep the sheet spelling here
CSV_FIELDS = {
    # main event info from the sheet
    "Title": "title", "Category": "category", "Description": "description", "Venue": "venue",
    # event dates and the dates registration opens and closes
    "Starts at": "starts_at", "Ends at": "ends_at",
    "Registration Opens At": "registration_opens_at", "Registration Closes at": "registration_closes_at",
    # seats and whether they need to login
    "Capacity": "capacity", "Registration Acesss": "registration_access",
    # email , whatsapp and qr choices from the sheet
    "Collect and Require email": "collect_email",
    "Collect and require WhatsApp number": "collect_whatsapp_number",
    "Enable downloadable QR confirmation": "qr_confirmation_enabled",
}


# django looks for this Command class when we run seed_demo
class Command(BaseCommand):
    # short note shown by manage.py help
    help = "Seed the supplied events and synthetic RSVPs without overwriting existing records."

    # add the option for clearing out the old demo events
    def add_arguments(self, parser):
        # cleanup needs this flag . a normal seed run doesnt remove the old events
        parser.add_argument(
            # flag for replacing that first batch of 8 events
            "--remove-legacy", action="store_true",
            # tell us what that flag will remove
            help="Delete the original eight demo-organizer events, their RSVPs and unused sample categories.",
        )

    # if a bit fails , roll back the lot so we dont leave half the seed saved
    @transaction.atomic
    # main bit . load the sheet and keep any edits we already made
    def handle(self, *args, **options):
        # password for new demo accounts comes from our env
        password = os.getenv("DEMO_PASSWORD", "")
        # dont start adding people if the password is missing
        if not password:
            # just say whats missing , never show the password
            raise CommandError("Set DEMO_PASSWORD in .env before seeding demo accounts.")

        # read all the csv stuff before we touch the db
        csv_stuff = self.read_events()
        # people_box keeps the roles . attendees is our 12 test people
        people_box, attendees = self.create_users(password)
        # only clear the old batch if remove_legacy was passed in
        removed = self.remove_legacy_events(people_box["organizer"]) if options["remove_legacy"] else 0
        # count the events we actually add this run
        created_events = 0
        # seperate count for bookings so the output makes sense
        created_rsvps = 0

        # go thru each event in the same order as the csv
        for index, row in enumerate(csv_stuff):
            # use the category if its there already . dont overwrite its settings
            category, unused = EventCategory.objects.get_or_create(name=row["category"])
            # event_bits is the row data . category gets its own model object below
            event_bits = {name: value for name, value in row.items() if name != "category"}
            # connect the category object to this event
            event_bits["category"] = category
            # publish the demo events so we can see them on home
            event_bits["status"] = Event.Status.PUBLISHED
            # the demo admin is the reviewer for these examples
            event_bits["initial_reviewer"] = people_box["admin"]
            # time this demo approval was made
            event_bits["initial_reviewed_at"] = timezone.now()
            # build an event first so we can check the data before saving it
            candidate = Event(organizer=people_box["organizer"], **event_bits)
            # if the csv has bad data show us the row and undo this run
            try:
                # check the normal event rules , same ones used by the app
                candidate.full_clean()
            # bad event data comes back here
            except ValidationError as error:
                # say which row needs fixing . dont quietly chop the text
                raise CommandError(f"Event row {index + 2}: {error}") from error
            # find it by the saved slug so title edits dont make another copy
            event, created = Event.objects.get_or_create(
                # only match the demo organizers event
                slug=slugify(row["title"]), organizer=people_box["organizer"], defaults=event_bits,
            )
            # only new events get test bookings . dont refill ones we deleted
            if created:
                # another event added this run
                created_events += 1
                # add some guests and accounts depending on what this event allows
                created_rsvps += self.create_rsvps(event, attendees, index)

        # our applicant is there to demo the organizer request screen
        applicant = people_box["applicant"]
        # dont make another request if this person already has one or is an organizer
        if not applicant.organizer_requests.exists() and not applicant.is_organizer:
            # give the admin a test request to review
            OrganizerRequest.objects.create(
                # attach it to the demo applicant , not a new account
                requester=applicant, reason="I would like to organize student learning sessions and club events.",
            )
        # show counts only . no passwords or private guest links in this output
        self.stdout.write(self.style.SUCCESS(
            # say what got added and what was left alone
            f"Demo data ready: {created_events} events and {created_rsvps} synthetic RSVPs created; "
            f"{removed} legacy events removed. Existing edits, passwords and RSVP deletions were preserved."
        ))

    # read the final event sheet thats saved with the project
    def read_events(self):
        # go up to events then into data to find our csv
        path = Path(__file__).resolve().parents[2] / "data" / "demo_events.csv"
        # the words in the sheet need to match the access choices in django
        access_choices = {"Guest Only": Event.Access.PUBLIC, "Login Required": Event.Access.LOGIN}
        # yes_no_box turns Yes and No into proper true or false values
        yes_no_box = {"Yes": True, "No": False}
        # put the cleaned rows in csv_stuff first
        csv_stuff = []
        # utf8 for the event names . newline lets csv handle multiline descriptions
        with path.open(encoding="utf-8-sig", newline="") as source:
            # start at 2 because row 1 is the headings
            for number, row in enumerate(csv.DictReader(source), start=2):
                # keep the row number handy if something in this row is wrong
                try:
                    # trim the tabs and spaces that came from the sheet
                    row = {name.strip(): value.strip() for name, value in row.items()}
                    # use only the colums we mapped above
                    row = {field: row[column] for column, field in CSV_FIELDS.items()}
                    # convert all 4 date fields , leave the actual dates as supplied
                    for name in ["starts_at", "ends_at", "registration_opens_at", "registration_closes_at"]:
                        # our sheet uses day/month/year and am or pm
                        local_time = datetime.strptime(row[name], "%d/%m/%Y – %I:%M %p")
                        # tell django this is guyana time
                        row[name] = timezone.make_aware(local_time, timezone.get_default_timezone())
                    # capacity needs to be a number for the seat checks
                    row["capacity"] = int(row["capacity"])
                    # Guest Only in the sheet means guests welcome . accounts can still register
                    row["registration_access"] = access_choices[row["registration_access"]]
                    # convert the 3 Yes or No settings from the sheet
                    for name in ["collect_email", "collect_whatsapp_number", "qr_confirmation_enabled"]:
                        # a typo here should error , not silently turn a setting off
                        row[name] = yes_no_box[row[name]]
                # missing data or bad formatting comes here
                except (ValueError, KeyError, AttributeError) as error:
                    # stop and tell us the row so we can fix the csv
                    raise CommandError(f"Check the values in demo_events.csv row {number}.") from error
                # add the cleaned row to our csv stuff
                csv_stuff.append(row)
        # an empty sheet shouldnt wipe out the old demo batch
        if not csv_stuff:
            # no rows means there is nothing to seed
            raise CommandError("demo_events.csv must contain at least one event.")
        # send the cleaned rows back to handle
        return csv_stuff

    # make the demo roles and some extra people for the reports
    def create_users(self, password):
        # use the normal Organizers group , no extra role field
        group, unused = Group.objects.get_or_create(name="Organizers")
        # same 5 role accounts from our readme
        names = [
            # admin and our main organizer
            ("admin", "Demo", "Administrator"), ("organizer", "Alicia", "Demo"),
            # attendee and the person asking to be an organizer
            ("attendee", "Ravi", "Demo"), ("applicant", "Nadia", "Demo"),
            # other organizer lets us check they cant edit someone elses event
            ("other-organizer", "Daniel", "Demo"),
        ]
        # extra_people are made up people for the demo
        extra_people = ["Amara", "Dev", "Imani", "Joel", "Kavita", "Leah", "Malik", "Nia", "Omar", "Priya", "Troy"]
        # start at 2 . the original attendee is number 1
        for number, first_name in enumerate(extra_people, start=2):
            # demo email addresses use .example , these arent real inboxes
            names.append((f"attendee-{number:02d}", first_name, "Demo"))
        # people_box lets us grab a person by their role name later
        people_box = {}
        # go thru the name list . only make accounts that are missing
        for number, (key, first, last) in enumerate(names, start=1):
            # same email every run so we dont make duplicate accounts
            user, created = User.objects.get_or_create(email=f"{key}@ug-demo.example", defaults={
                # demo name and a made up contact number
                "first_name": first, "last_name": last, "phone": f"+5926003{number:03d}",
                # only our admin entry gets these admin flags
                "is_staff": key == "admin", "is_superuser": key == "admin",
            })
            # leave existing passwords alone . this is just for new accounts
            if created:
                # let django hash the password , dont save the raw one
                user.set_password(password)
                # save that password hash on the new account
                user.save(update_fields=["password"])
            # these 2 demo people get organizer access
            if key in ["organizer", "other-organizer"]:
                # adding again is fine , django wont duplicate the group membership
                user.groups.add(group)
            # put this person in the people box for later
            people_box[key] = user
        # keep the main attendee first so My RSVPs has examples
        attendees = [people_box["attendee"]]
        # then add the other 11 attendees in order
        attendees.extend(people_box[f"attendee-{number:02d}"] for number in range(2, 13))
        # return the role box and attendee list
        return people_box, attendees

    # cleanup for just the original 8 events owned by our demo organizer
    def remove_legacy_events(self, organizer):
        # lock the events first before we remove their old bookings
        events = list(Event.objects.select_for_update().filter(
            # use the original slugs so renaming an old event doesnt hide it from cleanup
            organizer=organizer, slug__in=[slugify(title) for title in LEGACY_TITLES],
        ))
        # ids of the old demo events we actually found
        event_ids = [event.pk for event in events]
        # remove their bookings first . PROTECT wont let us delete a booked event
        RSVP.objects.filter(event_id__in=event_ids).delete()
        # delete just those selected old events
        Event.objects.filter(pk__in=event_ids).delete()
        # only clear old categories if they are unused and havent been edited
        for name, description in LEGACY_CATEGORIES.items():
            # keep categories that another event uses or that we changed
            EventCategory.objects.filter(name=name, description=description, events__isnull=True).delete()
        # return how many events were removed , no attendee info needed
        return len(events)

    # add test bookings for a new event . reruns dont restore deleted rsvps
    def create_rsvps(self, event, attendees, index):
        # lock this event while we check and fill the demo seats
        event = Event.objects.select_for_update().get(pk=event.pk)
        # 6 to 12 account bookings gives the reports a bit of variety
        account_count = 6 + index % 7
        # no guests for login required events
        guest_count = 6 + index * 3 if event.registration_access == Event.Access.PUBLIC else 0
        # check the seats even if someone changes the csv later
        if event.rsvps.count() + account_count + guest_count > event.capacity:
            # dont overbook or change the capacity just to fit our test people
            raise CommandError(f"Sample RSVP count exceeds capacity for {event.title}.")
        # rsvp_pile holds the booking bits before we save them
        rsvp_pile = []
        # one booking for each selected account
        for number, user in enumerate(attendees[:account_count], start=1):
            # only include the contacts this event asks for
            rsvp_pile.append({
                # link the account so its bookings show in My RSVPs
                "attendee_user": user, "attendee_name": user.get_full_name(), "registration_source": "ACCOUNT",
                # use the demo email only if email collection is on
                "email_snapshot": user.email if event.collect_email else None,
                # different test number for each account booking
                "whatsapp_e164": f"+5926003{number:03d}" if event.collect_whatsapp_number else None,
            })
        # now add the guest bookings . no account attached to these
        for number in range(1, guest_count + 1):
            # make it clear these are demo guests when we view the reports
            rsvp_pile.append({
                # this one came from a guest
                "attendee_name": f"Guest Demo {number:03d}", "registration_source": "GUEST",
                # name only events leave both contacts empty
                "email_snapshot": f"guest{number:03d}@ug-demo.example" if event.collect_email else None,
                # keep the guest numbers seperate from the account numbers
                "whatsapp_e164": f"+5926004{number:03d}" if event.collect_whatsapp_number else None,
                # keep only a hash . we dont print or save a raw demo guest link
                "management_token_hash": hash_guest_tok(secrets.token_urlsafe(32)),
            })
        # save the pile direct . seeding must not send confirmation emails
        for number, booking_bits in enumerate(rsvp_pile, start=1):
            # some say yes and some say no to the optional whatsapp preference
            booking_bits["whatsapp_checkbox_submitted"] = bool(booking_bits["whatsapp_e164"]) and number % 3 != 0
            # save the preference info but whatsapp sending stays off
            booking_bits.update(get_pref_fields(booking_bits))
            # each rsvp gets its own uuid and form key
            RSVP.objects.create(event=event, submission_key=uuid.uuid4(), **booking_bits)
        # return how many bookings we put in
        return len(rsvp_pile)
