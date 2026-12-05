# UG Events Portal V2

CSE3101 Internet Computing II · University of Guyana · Group 6.

This is the Django/MariaDB redevelopment of the earlier CSE2201 events portal. It follows the supplied **v1.3 specification**. The code uses ordinary Django views, forms, templates, authentication, the ORM and migrations. Comments explain almost every meaningful line so the group can follow the code and later rewrite the explanations in their own words. The styling follows V1's plain green/yellow layout.

The home page shows all matching published events on one page. Search, category and date filters still work; there are no Previous/Next event pages.

## Run with Docker

Install/start Docker Desktop first. From this folder:

```sh
cp .env.example .env
```

Replace `DJANGO_SECRET_KEY`, `DB_PASSWORD` and `DB_ROOT_PASSWORD` in `.env` with your own random values. This prints a suitable secret if you need one:

```sh
python3 -c 'import secrets; print(secrets.token_urlsafe(50))'
```

Start the two services:

```sh
docker compose up --build
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Startup waits for MariaDB, applies migrations and optionally seeds demo records. The named `mariadb_data` volume preserves the database. `docker compose down` stops the services without removing that volume.

This is a **local development setup**. Keep `SEED_DEMO=True` for the synthetic demo accounts. Turn it off when using your own accounts. Do not publish the demo accounts or the development server on the internet.

## Optional Brevo confirmation emails

Add these values to your private `.env` file:

```dotenv
BREVO_API_KEY=your-brevo-api-key
BREVO_SENDER_EMAIL=your-verified-sender@example.com
BREVO_SENDER_NAME=UG Events Portal
```

Use an **API key**, and an actual sender address configured and verified in your transactional Brevo account. Replace the example address above. The sender name is optional and defaults to `UG Events Portal`. Leave the key or sender address empty to disable email. The old `NOTIFICATION_URL` and `NOTIFICATION_API_KEY` settings are no longer used. See [Brevo's transactional-email instructions](https://developers.brevo.com/docs/send-a-transactional-email).

After changing `.env`, recreate the Docker web service so it receives the new values:

```sh
docker compose up -d --force-recreate web
```

Native users can stop and restart Django instead. `.env` is ignored by Git; keep the real key out of commits, screenshots and chat. Existing local `.env` files remain on this checkout, but new checkouts must copy `.env.example` and supply their own settings.

For each **new** RSVP with a collected email address, the existing after-commit hook makes one HTTPS request to Brevo. The plain-text confirmation contains the event name, start time in America/Guyana, venue, RSVP UUID and a **Manage reservation** link. Guests receive the same private link shown after registration; anyone holding it can manage that booking, so keep the email private. Account holders receive a link that requires signing in as the booking owner. The raw guest secret is passed to the email only in memory; the database still stores its hash. No phone number is sent.

Management links use the address used to open the portal, including its scheme and port. No new `.env` setting is needed. A `localhost` or `127.0.0.1` link works only on the computer running the app; to use a link from another device, register through an address that device can reach and that Django allows. Existing emails are not resent, and lost older guest secrets cannot be reconstructed from the database.

When the event has QR confirmation enabled, the same email includes a PNG attachment containing only the UUID, matching the portal's QR download. The private management link is never encoded in the QR. The image is generated in memory, with no extra package, saved file or configuration. Events that do not collect email do not send email, even when an account has an email address; name-only guests must still save the on-screen private link.

Provider rejection, a connection error or the five-second timeout leaves the RSVP confirmed and logs only a generic warning. There is no automatic retry, delivery-history table or inbox-delivery claim. Replaying a successful form does not send another email; seed creation, edits and startup do not send or resend confirmations. No new dependency or migration is needed. To verify real delivery after configuration, make one fresh RSVP using an inbox you control; the seeded `.example` addresses are synthetic.

## Demo accounts

The initial password is the `DEMO_PASSWORD` value in `.env` (the sample is `CampusDemo!2026`). These are synthetic addresses using the reserved `.example` domain.

| Account | Email | Purpose |
| --- | --- | --- |
| Administrator | `admin@ug-demo.example` | Review organizers/events, manage accounts/categories, platform reports |
| Organizer | `organizer@ug-demo.example` | Own event CRUD, form preview, registrants and CSV |
| Attendee | `attendee@ug-demo.example` | Profile and My RSVPs |
| Applicant | `applicant@ug-demo.example` | Pending organizer request example |
| Other organizer | `other-organizer@ug-demo.example` | Ownership-boundary demonstration |

The eleven additional attendee accounts are `attendee-02@ug-demo.example` through `attendee-12@ug-demo.example`. They use the same initial demo password. Their names and all guest registrations are synthetic.

## Shared event data

The seed command reads **`events/data/demo_events.csv`**, the bundled final **Events for Portal - Sheet1 (1).csv** export. It does not depend on anyone's Downloads folder. The only content correction is the Exam Success Seminar venue, confirmed as **George Walcott Lecture Theatre (GWLT)**. Leading whitespace is trimmed while loading. Dates and times use **America/Guyana** and retain their supplied years, including the past July 2026 documentary screening.

A fresh seed creates **11 published events and 285 synthetic RSVPs**: **93 account registrations and 192 guest registrations**, spread across twelve attendee accounts and sample guests. Contact and QR settings follow the CSV. Login-required events have account RSVPs only; the two name-only health events store no RSVP contacts. “Guest Only” maps to the app's existing **Guests welcome** policy, which also accepts signed-in accounts. These are sample registrations, not physical attendance records. No notifications are sent, and WhatsApp messaging authorization stays disabled.

With `SEED_DEMO=True`, `docker compose up --build` loads this shared base automatically. It also removes the original eight demo events, their RSVPs and any unused, unchanged original sample categories. Existing accounts and passwords remain. Teammates can pull the changes and run that command with their existing Docker volume; no database reset is needed.

To update an already-running Docker app immediately:

```sh
docker compose exec web python manage.py seed_demo --remove-legacy
```

Ordinary reruns add only missing events. They preserve saved event edits, account passwords and deleted RSVPs; they never refill an existing event's sample registrations. Event matching uses its original saved slug, so changing its display title does not create a duplicate on restart. To adjust an event already stored locally, use the organizer screens; changing the CSV supplies defaults for new databases and missing events. The `--remove-legacy` option targets only the original eight sample events owned by the demo organizer, plus unused original sample categories.

Seeded guest bookings deliberately have no published management secrets; create a fresh guest RSVP to demonstrate guest management. New unpublished events can be created through the organizer account for the publication-review demonstration.

## Run directly on this Mac

The application was verified with Docker and also with Python 3.12 and a **separate native MariaDB service**. Native data is in ignored `.local/mariadb`, with loopback port `3307`. It does not use an existing system database.

Create a Python environment and install dependencies:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

`mysqlclient` needs MariaDB development headers. On this Mac, if compilation needs explicit paths:

```sh
MYSQLCLIENT_CFLAGS='-I/opt/homebrew/opt/mariadb/include/mysql' \
MYSQLCLIENT_LDFLAGS='-L/opt/homebrew/opt/mariadb/lib -lmariadb' \
pip install -r requirements.lock.txt
```

With a private `.env` prepared as above, start the database in one terminal:

```sh
sh scripts/local-db.sh
```

In another terminal, configure this isolated database and start the portal:

```sh
.venv/bin/python scripts/configure_local_db.py
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo --remove-legacy
sh scripts/dev.sh
```

Stop Django with Ctrl+C. Stop the native database cleanly with:

```sh
.venv/bin/python scripts/stop_local_db.py
```

Use **either** native MariaDB or Docker for port 3307, not both at the same time. They have separate data directories/volumes. In Docker, Django connects internally to `db:3306`; native Django connects to `127.0.0.1:3307`.

## Reading and rewriting the comments

The comments are learning notes for the group to review and rewrite in your own words after you understand the line:

- Python and setup files use `#` comments to explain imports, fields, decisions, queries and saves.
- Django templates use `{# ... #}` comments. Django removes them before sending the page to the browser.
- CSS uses `/* ... */` comments beside each property to explain its visual effect.
- JavaScript uses `//` comments to explain the existing preview, private-link copy and print actions.

Comments can be rewritten without changing the program instructions below them. Keep the current permissions, field policies, capacity rules and private-link checks intact when explaining them.

## Where to read the code

| Folder/file | What it does |
| --- | --- |
| `portal/settings.py` | Environment variables, installed apps, MariaDB and browser settings |
| `portal/urls.py` | All page addresses in one readable list |
| `accounts/` | Email-login user, signup/profile, organizer requests, account administration |
| `events/` | Categories, event forms, initial publication review and owner management |
| `events/data/demo_events.csv` | Shared final event sheet consumed by the demo seed command |
| `rsvps/` | Conditional contact forms, private guest links, UUID QR, transactional capacity |
| `reports/` | Ownership-filtered registrants, dashboards and safe CSV exports |
| `templates/` | Shared page layout and Django HTML templates |
| `static/` | Plain V1-style CSS, small preview/copy/print JavaScript, favicon and reused V1 logo |
| `scripts/` | Startup and optional native database helpers |
| `docs/architecture.md` | Relationships, permissions, state changes and screen map |
| `docs/demo-guide.md` | Manual walkthrough and limitations |
| `docs/verification.md` | Checks actually completed and checks deferred |

## Rules to preserve when rewriting

- Guests never become accounts automatically. Name-only public RSVPs are valid; matching names are not duplicate identities.
- Enabled contact fields are required; disabled fields are not collected. Older RSVP field snapshots stay valid after event settings change.
- The RSVP UUID goes into the QR. A separate hashed capability protects guest management. A guest's link may be included only in their own confirmation email and private page; keep it out of QR images, exports, application logs and source packages.
- An RSVP is permanently deleted only after confirmation. Event cancellation preserves its remaining RSVPs and blocks new registrations.
- Every capacity-changing workflow locks the same event row inside a MariaDB transaction.
- Only the first publication needs administrator approval. Published owner edits take effect immediately.
- CSV/report totals describe currently stored registrations, not physical attendance or historic RSVP cancellations.
- Brevo confirmation email is optional and disabled without its key and sender address. WhatsApp and SMS delivery remain disabled. The prechecked WhatsApp preference never becomes verified sending consent.

## Checks and future work

No unit tests have been added or run, as requested. Django configuration checks, migrations, real MariaDB/HTTP workflow checks and a desktop browser walkthrough are used for this implementation. See the verification record for exact coverage and limits.

The final coursework report, signed group mark distribution and presentation rehearsal remain submission tasks. Report requirements from the specification are at most **2,000 words and 12 A4 pages**. Do not claim deferred unit tests or any unimplemented attendance/messaging feature in that report.

To package the current source, excluding `.env`, the database and the virtual environment:

```sh
.venv/bin/python scripts/package_source.py
```

The ZIP is written to `.local/exports/ug-events-portal-v2-source.zip`.

## Sources and attribution

- Requirements: user-supplied `UG_Events_Portal_V2_Specification_v1_3.md`, updated 3 December 2026; a reference copy is in `docs/specification-v1.3.md`.
- V1 reference: [TaricoHenry/CSE2201-Final-Project](https://github.com/TaricoHenry/CSE2201-Final-Project) and the supplied home-page screenshot. The plain green/yellow styling follows V1. The University of Guyana logo in `static/images/UoG_Logo.png` is reused unchanged from V1's `assets/images/UoG_Logo.png`. The Django application and V2 feature logic remain the V2 implementation.
- Framework guidance: [Django 5.2 documentation](https://docs.djangoproject.com/en/5.2/), including its [MariaDB backend guidance](https://docs.djangoproject.com/en/5.2/ref/databases/#mariadb-notes).
