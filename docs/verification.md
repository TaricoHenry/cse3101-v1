# Verification record

Build date: 3 December 2026 (Guyana time).

## Single-page home catalog — 4 December 2026

Removed the home page's nine-event pagination and Previous/Next controls. The view now passes all matching published events directly to the existing card loop. Search, category/date filters, ordering and presentation are unchanged. Only the catalog view/template and the required documentation were edited.

Checks completed: Django system/database checks and migration-state check passed; `git diff --check` passed. Real HTTP checks showed all eleven events in order on the home page, including when opening an old `?page=2` link. Search, category and date filters returned the expected events; an unmatched search showed the existing empty state. The desktop browser displayed all eleven events without page navigation. No unit tests were added or run.

## Final CSV and shared Docker seed — 4 December 2026

The demo command now reads the bundled final `events/data/demo_events.csv` instead of hardcoded event tuples or a Downloads path. It retains the original spreadsheet headers, trims surrounding whitespace, interprets dates in America/Guyana, and uses the user's confirmed George Walcott Lecture Theatre venue for the Exam Success Seminar. The final sheet contains eleven events, including the past July 2026 documentary screening. Docker startup replaces the original eight demo events and their RSVPs, removes unused unchanged original sample categories, and then preserves later edits and deleted registrations.

Checks completed for this update:

- Python compilation, startup-script syntax and `git diff --check` passed.
- Django system/database checks passed against the running Docker MariaDB service. There were no pending migrations and no model changes requiring migrations. Compose configuration validation passed.
- Applied the replacement to the running app: the original eight events and twelve RSVPs were removed. The final base contains **11 published events, 285 synthetic RSVPs, 16 accounts and 6 categories**. Registrations split into **93 account RSVPs and 192 guest RSVPs**, using twelve attendee accounts. No original demo events remain.
- Compared every stored event field with the parsed final CSV: categories, descriptions, venues, exact dates, capacity, access, contact switches and QR switches matched. All supplied 2027 registration windows were open at verification; the July 2026 screening was closed.
- Verified capacity bounds, account-only registrations on login-required events, null contacts when disabled, separate hashed guest secrets, blank guest-secret fields on account RSVPs and disabled live WhatsApp authorization.
- Repeated the seed operation and compared every stored user, category, event and RSVP field before and after: unchanged, with zero new events or registrations.
- In a temporary database transaction, edited a seeded event's title and deleted a guest RSVP. Reseeding preserved both changes without duplicating the renamed event or restoring the RSVP. Rolled back the temporary changes and confirmed that the original base was unchanged.
- In another temporary transaction, removed the eleven CSV events and their RSVPs, then seeded them again. It recreated exactly eleven events and 285 registrations with the same guest/account totals. Rolled back those temporary changes and confirmed that the saved local base was unchanged.
- Restarted the Docker web service with the updated startup script. Eleven events and 285 RSVPs remained, without duplicates.
- Real HTTP requests returned 200 for the catalog and all eleven detail pages without public registrant names or sample contact addresses. The name-only health registration form omitted contact fields; the login-required seminar redirected guests to sign-in.
- Signed in through HTTP as the organizer and attendee. Organizer reports and CSV contained 285 registrations, the report showed 192 guests, registrants included the sample account bookings, and My RSVPs showed the attendee's seeded bookings. CSV omitted WhatsApp and private-token fields.
- Viewed the updated catalog in the desktop browser: eleven published events, the six supplied categories, the corrected seminar venue, open 2027 events and the closed July 2026 screening were displayed.
- Compared the bundled CSV with the user's final export: the only content correction was the explicitly confirmed seminar venue. The CSV is included in the Git worktree and Docker build context.

No unit-test suite was added or run. These were configuration checks and local database/HTTP/browser walkthroughs. No real messages were sent. A separate brand-new Docker volume was not created for this update; fresh event creation was verified inside the existing MariaDB transaction and rolled back afterward.

## Comments and V1 styling update — 3 December 2026

The user requested comments above or beside almost every meaningful line and plain styling based on the V1 home-page screenshot, while preserving the existing flows. The update adds detailed comments throughout Python, migrations, Django templates, CSS, JavaScript and configuration. The yellow welcome box, green navigation, pale green background, square buttons, white boxes and existing University logo follow V1. No application framework or dependency was added.

Checks completed for this update:

- Compared the parsed Python instructions in all **40** source/migration files with their before-edit versions: identical.
- Compared JavaScript tokens with the prior version: only comments changed.
- Compared startup commands, Compose entries, dependency versions, ignore patterns and example environment values: unchanged apart from comments/spacing.
- All Django templates compiled; Django's system/database checks passed; no new migrations were detected. JavaScript and shell syntax checks passed.
- Viewed the new desktop layout and the **390 × 844** phone layout. The logo loaded, navigation/filters wrapped, and the page had no horizontal overflow.
- Checked catalog search, event details and the name-only RSVP entry form in the browser.
- Ran a real HTTP walkthrough with newly created temporary accounts, a category and an event: draft/preview/submission/approval, name-only RSVP, same-form replay, private confirmation, QR, guest editing and hard deletion, contact fields/opt-out, account RSVP, published editing, organizer/admin screens, registrants, CSV and event cancellation all worked.
- Removed only those temporary walkthrough records afterward. Existing user records were left intact.

No unit tests were added or run for this update.

**No unit-test suite was added or run.** The user explicitly deferred it. The checks below are configuration checks and real local workflow walkthroughs, including scripted HTTP requests to the running Django server. They do not replace later unit/integration tests or lecturer acceptance.

## Setup checks completed

- Python 3.12 environment installed with the versions in `requirements.lock.txt`.
- `python manage.py check` passed with no issues.
- Initial custom-user/event/RSVP migrations generated and applied to a real MariaDB database.
- `python manage.py check --database default` passed.
- Database identified as **MariaDB 12.0.2**, with **InnoDB** for Event and RSVP tables.
- Saved account, event and RSVP counts survived a confirmed clean native MariaDB shutdown and restart into a new server process.
- `docker compose config --quiet` passed. After launching Docker Desktop directly, `docker compose up --build --detach` built the Python image, started a healthy MariaDB service, applied fresh migrations, seeded demo records and served the portal.
- The Docker database retained the same account, event and RSVP counts after `docker compose down` and container recreation with its named volume. The recreated portal returned HTTP 200 with no pending migrations.
- All Django HTML templates compiled, and Python source compiled without syntax errors.

The Docker setup selects MariaDB **11.4** and Python **3.12**. The native verification database was MariaDB **12.0.2**. The core HTTP walkthrough was also run against the Docker services to cover the actual container/database combination.

## Live HTTP workflows completed

- Catalog loaded; draft/pending event direct links were hidden from public users.
- Malformed date filtering did not crash the catalog.
- A POST without a valid CSRF token was rejected.
- Name-only, email-only, WhatsApp-only and both-contact guest RSVPs succeeded.
- Disabled contact fields stayed absent/null; normalized contact identifiers were saved.
- Duplicate collected email was rejected with neutral wording.
- Two independent same-name guest registrations succeeded.
- Replaying one form attempt returned its original RSVP without allocating another seat.
- Reusing that consumed form after deleting its RSVP was rejected.
- Invalid private guest secrets were denied; the UUID alone did not authorize management.
- Guest edit and confirmed hard deletion worked. GET confirmation did not delete data. Deleted private links stopped working.
- QR endpoint returned a PNG; the implementation encodes only the RSVP UUID.
- Login-required registration redirected guests to sign-in.
- Account signup, account-linked RSVP, profile change, password change, My RSVPs and POST-only logout worked.
- WhatsApp preference could be declined; a checked preference did not set live-messaging authorization.
- Previously captured RSVP contact fields stayed editable after the organizer disabled those fields for new registrations.
- Organizer request, duplicate-pending prevention and administrator approval worked.
- Draft creation, initial submission/review/publication and immediate published-owner editing worked.
- Another organizer could not edit the event, read its registrants or export its CSV.
- Reducing capacity below existing reservations was rejected.
- **Two simultaneous HTTP requests for one remaining seat yielded exactly one confirmed RSVP on MariaDB.**
- Cancelling an event preserved its existing RSVP and blocked new registration.
- Filtered CSV count matched the selected event; restricted fields were omitted and formula prefixes were escaped.
- Administrator account creation/edit/deletion and administrator screens worked.
- Unused category deletion worked; a referenced category was protected.
- Optional notification hook was exercised against a temporary local HTTP endpoint with disabled, successful and HTTP-failure outcomes. A hook failure left the RSVP stored, and its payload contained no private guest capability. No real email, WhatsApp or SMS provider was contacted.

HTTP walkthrough-created accounts, events and reservations were removed after checking. The synthetic demo seed records remain. Request logs were observed redacting private guest URL tokens.

## Browser checks completed

The desktop in-app browser showed the catalog, event detail, name-only registration, private confirmation, QR download, guest edit, login, administrator queues and reports. A downloaded QR PNG was produced. The guest-edit form submitted successfully after correcting the private-page referrer policy to retain same-origin CSRF behavior.

A fresh preview recovered the phone-viewport check after the first browser tab stalled. At **390 × 844**, the header wrapped, filters stacked and event cards used one column without horizontal overflow. The organizer's live preview hid both contact fields when both toggles were turned off. A full mobile journey on a physical device is still a useful pre-demo check.

## Deferred and limited

- Unit tests and a committed automated test suite are deferred.
- Full physical-device, keyboard and cross-browser checks remain to be recorded.
- Local rate limiting uses Django's in-process cache. A public multi-worker deployment would need a shared cache.
- The demonstration uses a development server. Public hosting and production settings are not part of this handoff.
- Real messaging, check-in/scanning, lost name-only guest-link recovery, historic deleted-RSVP reporting and attendance measurement remain outside scope.
- The final coursework report, signed mark distribution and exact revised submission/demo dates remain separate group tasks.
