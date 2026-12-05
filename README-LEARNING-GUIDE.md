# UG Events Portal: a beginner's guide to the whole project

This is a separate learning README. It explains the current implementation as of **4 December 2026**, including Brevo confirmation emails, optional QR attachments and reservation-management links. The existing README and other project documents have not been rewritten.

The goal is to understand the program well enough to explain its behaviour, trace its code and write accurate comments in your own words. Preserve contributor names, reused-asset attribution and whatever disclosure your course requires. Understanding the code and accurately describing your contribution are separate responsibilities.

You do not need to understand every line on your first reading. Follow one action through the program, then return to the details.

For your first session, read sections 1–8 and trace one booking. The later sections are a reference you can return to as you inspect each feature.

### Jump to a topic

- [The big picture](#2-the-big-picture-what-runs-where)
- [The file map](#4-what-the-folders-and-important-files-mean)
- [The database](#7-understand-the-database-before-changing-comments-about-it)
- [A guest booking from beginning to end](#8-a-guest-booking-the-most-useful-flow-to-trace)
- [Accounts and event approval](#12-accounts-organizer-access-and-administrator-screens)
- [Email, QR and management links](#15-confirmation-emails-qr-images-and-management-links)
- [Docker and configuration](#18-docker-and-configuration-without-the-mystery)
- [Writing your own comments](#21-how-to-write-comments-in-your-own-words)

## 1. What does this project actually do?

The portal gives the University of Guyana community one place to browse events and reserve places. It also gives organizers tools to manage their events, and administrators tools to approve first publications and organizer access.

An **RSVP** is a reservation for one person. A stored RSVP does not prove that the person attended.

| Person using the portal | What they can do |
| --- | --- |
| Guest | Browse published events, register for guest-enabled events and manage their own booking using its private link |
| Account holder | Sign in, update a profile, view their own RSVPs and register for guest-enabled or login-required events |
| Approved organizer | Do the account-holder actions, create and manage their own events, view their registrants and export reports |
| Administrator | Review organizer requests and first event publications, manage accounts/categories and view platform-wide reports |

An organizer or administrator can also register as an attendee. Having an administrative role does not turn another person's private RSVP into their own booking.

The home page displays **all matching published events on one page**. Search, category and date filters narrow that list.

## 2. The big picture: what runs where?

The project has three main parts:

1. **The browser** displays HTML, CSS and a little JavaScript.
2. **Django, running Python**, receives requests, checks rules and decides what response to return.
3. **MariaDB** stores accounts, events, categories, organizer requests and RSVPs.

Brevo is an optional outside service. Django asks it to send a confirmation email after a new reservation has been saved successfully.

A typical page request follows this path:

**Browser → URL route → view → database query → template → HTML response → browser**

A registration adds form validation and a business-rule service:

**Browser form → URL route → view → form validation → RSVP service → database commit → optional email → redirect to confirmation**

The browser does not connect directly to MariaDB. JavaScript does not decide who is allowed to edit an event or whether a seat is available. Those decisions happen in Python on the server.

### The tools and their jobs

| Tool | Why it is here |
| --- | --- |
| Python | The language used for server-side application logic |
| Django | Supplies routing, forms, templates, authentication, the ORM, migrations and other web features |
| MariaDB | Stores the application's persistent records |
| `mysqlclient` | Connects Django's database backend to MariaDB |
| HTML | Describes page structure and forms |
| CSS | Controls layout, colours, borders, fonts and responsive behaviour |
| JavaScript | Provides the live form preview, private-link copying and printing |
| `qrcode` with Pillow | Produces QR images as PNG files |
| `python-dotenv` | Loads local configuration from `.env` |
| Docker Compose | Starts the web application and database as separate services |
| Brevo's HTTP API | Accepts requests to send confirmation email |

The Brevo integration uses Python's existing HTTP, JSON and base64 modules. There is no separate Brevo SDK, JavaScript frontend framework or messaging microservice.

## 3. A practical reading order

Read these files in this order, with the matching screen open where possible:

1. [The URL map](portal/urls.py): find the address of a screen you recognize.
2. [The catalog view](events/views.py): find `catalog()` and follow the event query.
3. [The catalog template](templates/events/catalog.html): find the loop that displays the query's events.
4. [The event model](events/models.py): identify where those event attributes come from.
5. [The RSVP form](rsvps/forms.py): see how an event chooses its registration fields.
6. [The RSVP views](rsvps/views.py): follow a submitted form into `save_new_rsvp()`.
7. [The RSVP service](rsvps/services.py): follow the rules that actually reserve a seat.
8. [The email function](rsvps/notifications.py): see what happens after the database commit.

Then read the account, organizer and reporting sections of this guide. You will recognize the same patterns again.

## 4. What the folders and important files mean

| Location | What to look for |
| --- | --- |
| `manage.py` | The entry point for Django commands, such as `check`, `migrate` and `seed_demo` |
| `portal/settings.py` | Installed apps, middleware, database connection, timezone, security and Brevo configuration |
| `portal/urls.py` | Maps browser addresses to views and gives routes reusable names |
| `portal/wsgi.py` | Exposes the Django application to a WSGI server |
| `portal/helpers.py` | Organizer/admin permission decorators and basic request rate limiting |
| `portal/middleware.py` | Private-page response headers and private-link log redaction |
| `portal/views.py` | The custom CSRF-failure response |
| `accounts/models.py` | The custom email-login user and organizer-request records |
| `accounts/forms.py` | Signup, profile, organizer-request and review forms |
| `accounts/views.py` | Signup/profile and organizer-request workflows |
| `accounts/management_views.py` | Administrator account/category screens and their checks |
| `accounts/admin.py` | Configures the custom user in Django's built-in admin interface |
| `events/models.py` | Event/category fields, choices, date validation and calculated properties |
| `events/forms.py` | The explicit list of fields an organizer may edit |
| `events/views.py` | Catalog, event details, event editing, preview and review/action screens |
| `events/services.py` | Event ownership, saving, submission, approval, cancellation and draft deletion |
| `events/management/commands/seed_demo.py` | The custom command that loads the shared demonstration dataset |
| `events/data/demo_events.csv` | The event sheet bundled with the project |
| `rsvps/models.py` | Fields and database uniqueness rules for current reservations |
| `rsvps/forms.py` | Conditional contact fields for creating or editing an RSVP |
| `rsvps/validation.py` | Shared international phone-number normalization and validation |
| `rsvps/views.py` | RSVP pages, signed form attempts, private links, QR downloads and account booking lists |
| `rsvps/services.py` | Capacity, duplicates, ownership, creation, editing and permanent deletion |
| `rsvps/notifications.py` | The optional Brevo request, management URL and QR attachment |
| `reports/views.py` | Authorized report queries, registrant lists and CSV export |
| `templates/` | Django HTML templates for the different screens |
| `static/css/style.css` | The shared green/yellow visual style and responsive/print rules |
| `static/js/portal.js` | Small browser helpers; it does not save registrations itself |
| Each app's `migrations/` | Versioned instructions for creating/changing database structure |
| `Dockerfile` | Instructions for building the web application's container image |
| `compose.yaml` | How the `web` and `db` services connect, start and retain data |
| `scripts/start.sh` | Applies migrations, optionally seeds and starts Django inside Docker |
| `scripts/dev.sh` | Starts Django using the local Mac Python environment |
| Other local database scripts | Start, configure and cleanly stop the separate native MariaDB setup |
| `scripts/package_source.py` | Creates a source ZIP while excluding private/runtime files |
| `.env.example` | A public configuration template containing placeholders |
| `.env` | Your actual local configuration and credentials; keep it private |
| `requirements.txt` | The dependency names and allowed version ranges |
| `requirements.lock.txt` | The exact dependency versions used by the Docker build |
| `docs/` | Requirements, implementation map, demo walkthrough and recorded verification |

Folders such as `.venv`, `.local` and `__pycache__` support the local environment. They are not the application features you should start by studying. Empty `__init__.py` files identify Python packages; they do not contain a hidden feature.

## 5. The essential Django words

| Word | Meaning in this project |
| --- | --- |
| Request | Information sent to Django, including the URL, method, form values and current user |
| Response | What Django returns: HTML, a redirect, a PNG, a CSV or an error response |
| View | A Python function that handles a request and returns a response |
| Template | HTML with Django instructions for inserting values, making choices and repeating elements |
| Model | A Python class describing a type of database record |
| Instance | One particular object, such as one event rather than the Event class in general |
| ORM | Django's tools for working with database rows through Python objects and queries |
| QuerySet | A description of records to retrieve; it can be filtered, ordered and evaluated |
| Form | Defines accepted inputs, validates them and exposes cleaned values |
| Migration | A versioned database-structure change; it is not a collection of demo records |
| Authentication | Establishing which account is signed in |
| Authorization | Deciding whether that user can perform this particular action |
| Session | Server-side information associated with a browser through a session cookie |
| Transaction | Database operations that succeed together or are rolled back together |
| Commit | The point where a transaction's changes become permanent |
| API | A defined way for programs to communicate; here Django calls Brevo using HTTP and JSON |

### GET and POST

**GET** normally asks to view a page or a form. **POST** submits an action, such as registering, editing or confirming deletion.

An RSVP form GET prepares a session/form attempt if necessary, but it does not reserve a seat. Opening a deletion-confirmation page does not delete the booking. The actual deletion requires a valid POST.

This matters for emailed links: opening a management URL should show the booking, not automatically cancel it.

## 6. Follow the home page from beginning to end

Open `portal/urls.py` and find the route named `catalog`. Its path is the empty string, meaning the site root. It calls `events.views.catalog`.

That view:

1. Starts with `Event` records whose status is `PUBLISHED`.
2. Uses `select_related()` to retrieve related category/organizer information efficiently.
3. Uses `annotate()` with `Count("rsvps")` to add each event's current RSVP count to the query results.
4. Calls `filtered_events()` for search, category and start-date filters.
5. Orders results by `starts_at`, then primary key for ties.
6. Sends all matching events and the active category choices to `events/catalog.html`.

There is no paginator in this flow now. The template loops through `events` and displays one card for each matching event.

Here is a small real ORM expression from this flow:

```python
# Ask for published events; draft and pending records stay out of the public list.
queryset = Event.objects.filter(status=Event.Status.PUBLISHED)
```

Read it from left to right: the `Event` model has an `objects` manager; `filter()` describes the matching records; `status=...` supplies the condition.

The search helper uses `Q` objects joined with `|` to mean **title OR description OR venue**. `__icontains` means a case-insensitive substring search. Date filters apply to the **event's start date**, not the date someone registered.

**Checkpoint:** find where the template reads `event.title`. Then find the field that defines it in `events/models.py`.

## 7. Understand the database before changing comments about it

The five main application entities are:

| Model | Actual table | Important purpose |
| --- | --- | --- |
| `User` | `accounts_user` | Account identity, password hash, profile and Django access flags |
| `OrganizerRequest` | `accounts_organizerrequest` | A request for organizer access and its review decision |
| `EventCategory` | `events_eventcategory` | A reusable grouping for events |
| `Event` | `events_event` | Event information, ownership, dates, capacity and registration settings |
| `RSVP` | `rsvps_rsvp` | One currently stored reservation, including its owner/contact snapshot |

The first four use automatically generated integer primary keys. RSVP uses a UUID primary key. Django also has framework tables for sessions, permissions, groups, admin history and migration tracking.

### Relationships

- Each event has one organizer and one category. Either can be linked to many events.
- An event can have an initial reviewer, or no reviewer while it awaits review.
- Each organizer request has one requester and an optional reviewer.
- Each RSVP belongs to one event.
- An account RSVP links to a user; a guest RSVP leaves that user reference NULL.

The field named `organizer` in Python produces the database column `organizer_id`. The same naming pattern produces fields such as `category_id`, `event_id` and `attendee_user_id`.

### Fields you will meet often

| Declaration or option | What it means |
| --- | --- |
| `CharField(max_length=...)` | A text field with a maximum length |
| `EmailField` | A text field with email-format validation; it does not prove that the mailbox belongs to the submitter |
| `TextField` | Longer text such as an event description or review notes |
| `DateTimeField` | A date and a time |
| `BooleanField` | A true/false value |
| `ForeignKey` | A connection to another record |
| `null=True` | The database column may contain SQL NULL |
| `blank=True` | Django validation may accept an empty value |
| `unique=True` | A database uniqueness requirement for that field |
| `related_name="rsvps"` | Allows a reverse lookup such as `event.rsvps.all()` |
| `auto_now_add=True` | Django supplies the creation time when first saving the record |
| `auto_now=True` | Django updates the timestamp on an ordinary model save |

`blank` and `null` are different. A text field can allow an empty string in Django while still being NOT NULL in MariaDB. The user phone model permits a blank value, while the public signup form explicitly requires a phone number.

`PROTECT` prevents Django from deleting a referenced parent. For example, deleting an event with RSVPs is not the same as deleting a draft with no reservations. Nullable reviewer fields use Django's `SET_NULL` deletion behaviour; the actual database foreign keys use restrictive rules, with Django doing the necessary update first.

The event's slug is a readable part of its URL. It is generated when missing and is **not a unique database field**. The numeric event ID identifies the record in the URL.

### Model validation and database constraints are separate

`Event.clean()` checks the order of the dates and whether capacity is positive. `save_event()` calls `full_clean()` before saving. Calling a model's `save()` is not, by itself, a promise that every custom validation method has run.

MariaDB also enforces important constraints, including positive capacity, unique user emails and the RSVP duplicate rules. Comments should say which layer performs a check instead of treating every rule as a database constraint.

## 8. A guest booking: the most useful flow to trace

Use an open, guest-enabled event and follow `rsvp_reg_page()` in `rsvps/views.py`.

### Showing the form

1. The view applies basic rate limiting and loads a published event.
2. If registration requires an account and the visitor is anonymous, it redirects to login.
3. It ensures there is a browser session.
4. It creates a signed form-attempt value containing a fresh attempt UUID, the event ID and the session key.
5. It constructs `RSVPForm` using the event's settings.
6. It renders the registration template.

The event chooses the fields:

| Setting | Effect on a new RSVP |
| --- | --- |
| Name | Always shown and required |
| Email enabled | Email shown and required |
| Email disabled | No email field or email requirement |
| WhatsApp enabled | Number shown and required; preference checkbox optional |
| WhatsApp disabled | Neither number nor preference checkbox collected |
| Both contacts disabled | A name-only reservation is valid |

Email values are trimmed and lowercased. Phone validation removes spaces and common formatting characters, then checks for an international number beginning with `+`. It is format validation, not proof that a number exists or can receive WhatsApp messages.

### Submitting the form

The middleware checks CSRF protection. The view then validates the form and verifies the signed form attempt: its signature, two-hour expiry, event and browser session must match.

It derives the guest-management secret with `salted_hmac()` using the session key and form-attempt UUID. This is an unpredictable keyed value, not the guest's name or email. The service stores a SHA-256 hash of that secret rather than the secret itself.

The view passes cleaned form data, the attempt key, the guest secret and the site's absolute address to `save_new_rsvp()`.

### Actually reserving the seat

`save_new_rsvp()` is inside `@transaction.atomic`. It:

1. Locks the relevant event using `select_for_update()`.
2. Checks whether this exact form attempt already produced a booking. If so, it verifies access and returns that booking.
3. Checks publication/registration timing and any login requirement.
4. Rechecks contact settings, so changes made since the form was loaded are respected.
5. Checks existing account/email/phone identifiers for duplicates.
6. Counts existing reservations and rejects the request if capacity is already reached.
7. Creates the RSVP with its name/contact snapshot, source and ownership information.
8. Builds the appropriate management URL and schedules email using `transaction.on_commit()`.

After a successful return, the view remembers the consumed attempt's RSVP UUID and time in the session and redirects to the private confirmation page.

**Checkpoint:** point to the line that creates the row. Then point to the line that schedules email. Explain why those are different actions.

## 9. Four different values that must not be confused

| Value | Its job | What it does not do |
| --- | --- | --- |
| CSRF token | Helps reject form submissions that do not have the required CSRF protection | It is not a booking ID or a private management link |
| Signed form attempt / submission key | Identifies one registration attempt and helps prevent accidental double-booking | It does not make all people with the same name duplicates |
| RSVP UUID | Identifies one stored reservation and is the QR's payload | It does not grant access to private RSVP management |
| Guest-management secret | Grants a guest access to that particular booking through its private link | It must not be put in the QR, public catalog, CSV or application logs |

The signed hidden form value is verified by Django's signing tools. The UUID from that attempt becomes the stored `submission_key`. The raw guest-management secret is a separate value, and the database keeps its hash.

Two guests can independently register with the same name when no identifying contact fields are collected. Resubmitting one successful form returns its original booking instead of taking another seat. If that booking was later deleted, the view's consumed-attempt check prevents the old form from silently creating a replacement.

## 10. Why the transaction and event lock matter

Suppose an event has one remaining seat and two people submit together. Without coordination, both requests might count the same free seat and both insert a booking.

The event-row lock makes these requests take turns. The second request checks the count after the first transaction finishes. MariaDB is protecting access to the shared event row while the program makes its decision and saves the result.

The same event-first locking approach is used for RSVP editing/deletion and capacity changes. This is why an organizer cannot reduce capacity below the current booking count while another request is reserving a place.

`atomic()` provides commit/rollback behaviour. `select_for_update()` provides the row lock used here. They work together; they are not two names for the same thing.

The three RSVP composite unique constraints are:

- `(event, attendee_user)` for account-linked bookings.
- `(event, email_snapshot)` when email is collected.
- `(event, whatsapp_e164)` when a number is collected.

These apply **within an event**. The same account can register for different events. MariaDB permits multiple NULL values in these combinations, which supports name-only guests.

## 11. Managing, editing and cancelling a reservation

`get_priv_url()` selects either the account route or the guest route. `load_user_rsvp()` loads the record and calls `check_rsvp_auth()` before the management page proceeds.

For an account booking, the signed-in user's ID must match `attendee_user_id`. For a guest booking, the supplied secret is hashed and compared with the stored hash using `constant_time_compare()`.

Knowing an RSVP UUID is not enough. Being an organizer or administrator is not a substitute for owning a private account booking. Authorized staff inspect registrants through the separate registrant/report screens.

When editing an existing RSVP, the form uses the contact fields originally captured for that booking. An organizer switching off email collection for future bookings does not erase an older attendee's email snapshot.

Cancelling an RSVP requires a confirmation POST and **permanently deletes the row**. The seat becomes available again. There is no cancelled-RSVP table, reactivation flag or historical cancellation count. A later reservation is a new row with a new UUID.

After deletion, the old private link no longer identifies a booking. The QR image someone saved may still exist as a file, but its UUID no longer refers to a current reservation.

## 12. Accounts, organizer access and administrator screens

The custom `User` extends Django's `AbstractUser`. It removes the username field and uses unique email addresses for login. Django supplies password hashing, authentication/session support and familiar account fields.

`set_password()` hashes a password. An ordinary assignment to `user.password` is not a replacement for it. The signup form uses Django's `UserCreationForm`, which already handles password creation correctly.

An ordinary account does not become an organizer by submitting an event form or changing a hidden input. A user requests organizer access first:

1. `organizer_request()` validates the reason and locks the user row.
2. It refuses another pending request for the same user.
3. An administrator reviews the pending request.
4. Approval adds the user to Django's **Organizers** group.

`is_organizer` is a Python property that checks staff access or group membership. There is no editable role-string column that a signup form can set.

`organizer_required` and `administrator_required` are decorators in `portal/helpers.py`. They wrap views with role checks. Ownership checks still decide whether an organizer can access a particular event.

`accounts/management_views.py` supplies the custom administrator screens. The account edit form permits only its listed fields; these screens do not expose arbitrary administrator privilege changes. Administrator accounts cannot be disabled/deleted through those particular forms. Referenced accounts/categories may be protected from deletion.

There is also Django's built-in admin route, configured separately. Do not confuse that framework interface with the project's custom `/manage/` screens.

## 13. How an event gets published

The normal event lifecycle is:

**DRAFT → PENDING → PUBLISHED**

A pending review can instead become **REJECTED**. The organizer can edit a rejected event and submit it again. A published event can become **CANCELLED**.

`EventForm.Meta.fields` lists exactly what the organizer may submit. Ownership and publication status are assigned by server-side code, not accepted as arbitrary form fields.

The service functions in `events/services.py` separate the important actions:

| Function | Responsibility |
| --- | --- |
| `check_event_owner()` | Permit the event's organizer or authorized staff |
| `save_event()` | Validate an event, apply allowed edits and prevent invalid capacity reductions |
| `submit_event()` | Move a draft/rejected event to pending after validation |
| `review_event()` | Record an administrator's initial publication decision |
| `cancel_event()` | Cancel a published event while retaining its RSVPs |
| `delete_draft()` | Delete only an unused draft |

The first publication needs approval. Later owner edits to a published event take effect immediately and keep it published. Pending/cancelled events cannot be edited through the same save workflow.

Cancelling an **event** retains that event and its existing bookings while preventing new reservations. Cancelling an **RSVP** deletes that one reservation. These are different operations.

`registration_is_open` checks published status and the registration/start times. Capacity is checked separately before creating a booking. An event being inside its time window does not itself guarantee that a seat remains.

## 14. Reports and CSV export

Start with `authorized_events()` in `reports/views.py`. Administrators can query all events; other authorized organizers are restricted to their own events. Filtering and aggregation happen after this scope is established.

The dashboard uses `Count()` to calculate current RSVP totals and the guest/account split. It calculates remaining seats and utilization from those stored counts and each event's capacity.

For example, 20 stored RSVPs and a capacity of 50 gives 30 remaining seats and 40% utilization. That does not mean 20 people physically attended.

The CSV columns are:

**Event ID, Event, Event status, RSVP UUID, Full name, Collected email, Source, Registered at (UTC).**

The CSV does not contain WhatsApp numbers, password hashes or private management links. `csv_value()` prefixes potentially dangerous spreadsheet-formula values with an apostrophe so user-supplied text is treated as text.

The export applies authorization again; hiding a download button is not the permission check. Its log records a user ID and row count, not the exported contacts or guest secrets.

## 15. Confirmation emails, QR images and management links

Read `send_rsvp_hook()` in `rsvps/notifications.py` together with the end of `save_new_rsvp()`.

Email is optional. The function returns without sending if the Brevo key/sender is missing, the RSVP no longer exists or the RSVP has no collected email address. A logged-in user's account email is not used to override an event's decision not to collect email.

For an eligible new booking, the function:

1. Builds a plain-text confirmation with event details, a timezone-labelled start time and the RSVP UUID.
2. Includes the management URL prepared during registration.
3. Adds a QR attachment only if the event enables QR confirmation.
4. Builds a JSON body containing Brevo's sender, recipient, subject and message fields.
5. Makes a POST to Brevo's fixed API endpoint using the `api-key` header and a five-second timeout.

The guest link is the same secret-protected URL displayed in the portal. The account link still requires signing in as the owner. Emailing the guest's private link was a later explicit project decision; older reference-specification text that prohibited it describes the earlier design.

The raw link stays in memory for the after-commit callback; the RSVP table still stores only the secret's hash. The link is intentionally included in that recipient's email and therefore goes through the email provider. Keep that email private. There is no new database field containing a plaintext guest token.

### Why email happens after commit

Sending before commit could tell someone their booking succeeded even if the database transaction later rolled back. `transaction.on_commit()` schedules the call only after a successful commit. It also keeps the network request out of the event-row transaction lock.

Provider errors are caught and produce a generic warning. The saved booking remains valid. There is no automatic retry or persistent delivery-status table. Brevo accepting a request is not proof that a recipient saw the message in their inbox.

An email is not automatically sent again when an RSVP is edited, when a successful form is replayed, when Docker restarts or when the demo seed runs.

### What is inside the QR?

Only `str(rsvp.pk)`: the public RSVP UUID. The private management secret is not encoded.

The email function creates the PNG using `qrcode`, keeps it in `BytesIO` memory and converts its bytes to base64 text for Brevo's attachment field. Base64 is a way to carry binary data in text; it is not encryption. No public image-hosting URL or saved server image file is required.

The portal's QR-download view uses the same UUID-only image approach and checks ownership first. This project generates QR confirmations; it does not implement scanning or physical attendance check-in.

### Where does the emailed URL's domain come from?

The view calls `request.build_absolute_uri("/")`, then passes that site address to the service. The service combines it with the correct Django route.

For a local registration, that can be a localhost URL. For a deployed registration, it uses the host/scheme Django receives for that request. A reverse proxy must provide the correct host/HTTPS information. A localhost link will not open the application on another person's device.

## 16. How the templates, CSS and JavaScript fit together

`templates/base.html` supplies the shared page frame. Other templates extend it and fill blocks with screen-specific content. `templates/includes/fields.html` is reused to render form fields and errors consistently.

| Template expression | What it does |
| --- | --- |
| `{{ event.title }}` | Inserts the event's title into the HTML |
| `{% for event in events %}` | Repeats a block for each event |
| `{% if is_guest %}` | Includes a block only when the condition is true |
| `{% url 'catalog' %}` | Generates a path from a named Django route |
| `{% csrf_token %}` | Adds the form's CSRF input |
| `{% extends 'base.html' %}` | Uses the shared base layout |
| `{% include 'includes/fields.html' %}` | Reuses another template's content |

Django normally escapes inserted text so it is not interpreted as arbitrary HTML. Do not casually add the `safe` filter to user-provided text.

The stylesheet provides Arial, dark green navigation, the yellow welcome area, pale green background, bordered white panels and square green buttons. Media queries adapt the layout for smaller screens. Print rules hide controls that should not appear on a printed confirmation.

The University logo is reused from the earlier CSE2201 project, and the visual style follows that predecessor. The V2 application uses Django/MariaDB; the original README records the source and asset attribution.

The JavaScript waits for `DOMContentLoaded`, then attaches handlers only to elements found on the current page. It updates the organizer's form preview, copies a guest link and opens the browser's print dialog. It does not replace Python validation, make publication decisions or allocate seats.

HTML comments are `<!-- ... -->`; Django template comments are `{# ... #}`. Django removes template comments before sending HTML. Ordinary HTML comments may remain in the delivered page source. Never put credentials or private links into either kind of source comment.

## 17. Security features in ordinary language

Several checks work together. No single one replaces the others:

- **Django authentication** establishes account identity; role/ownership checks decide access.
- **CSRF protection** is checked for form actions; it is separate from the signed RSVP form-attempt value.
- **Explicit form fields** stop ordinary forms from accepting ownership, role and approval fields they should not control.
- **ORM queries** keep database operations structured instead of building SQL from user input.
- **Transactions, locks and unique constraints** protect seat counts and duplicate rules.
- **Private-page headers** discourage caching/indexing and prevent cross-origin referrer sharing. They do not replace authorization.
- **Private-link log filtering** replaces guest secrets in logged guest paths with `[private]`.
- **Basic rate limiting** counts requests by hashed client IP and action area in the process-local cache.

The normal limiter default is 40 requests in five minutes; signup and private-management views choose different limits. People sharing an IP also share its limit for that area. The cache is in memory for one Django process, so a larger deployment would need a shared solution rather than assuming these counters are global.

`.env` values and actual private guest URLs do not belong in comments, report screenshots, exports, source archives or chat. A public example file should contain placeholders, never your real Brevo key.

## 18. Docker and configuration without the mystery

`compose.yaml` defines two services:

| Service | What runs inside it | How it is reached locally |
| --- | --- | --- |
| `web` | Python 3.12, Django and the application | Normally browser port 8000 |
| `db` | MariaDB 11.4 | Django uses `db:3306` inside Docker; local tools normally use port 3307 |

`Dockerfile` builds the web image and installs the locked dependency versions. Compose supplies environment values, maps ports, mounts the checkout and gives the database a persistent named volume.

At startup, `scripts/start.sh` applies migrations, optionally runs `seed_demo --remove-legacy` and starts Django. The database health check prevents the web service from starting against a database that is not ready yet.

The named `mariadb_data` volume outlives an ordinary container stop/recreation. Restarting the application is not the same as starting with an empty database.

### Important `.env` settings

| Setting | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Protects Django signing and related security operations; not a database password |
| `DJANGO_DEBUG` | Controls development error/debug behaviour |
| `DJANGO_ALLOWED_HOSTS` | Names Django accepts as the request host |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | The application's database connection identity |
| `DB_ROOT_PASSWORD` | The database administrator password used by the container setup |
| `DB_HOST`, `DB_PORT` | Where the database is reached; Compose overrides these for the web container |
| `WEB_PORT` | The browser-facing local port mapped to Django |
| `SEED_DEMO` | Whether startup loads the shared synthetic dataset |
| `DEMO_PASSWORD` | Initial password for newly created demo accounts; it does not reset existing passwords |
| `BREVO_API_KEY` | The private credential for the transactional email API |
| `BREVO_SENDER_EMAIL` | The sender address configured in Brevo |
| `BREVO_SENDER_NAME` | The displayed email sender name |

`load_dotenv()` fills values from the local file without replacing values already provided by Docker. That is why changing a container's environment is different from editing a template.

### Commands to understand, not run blindly

On a fresh checkout only, create `.env` from `.env.example` and replace the placeholders privately. **If `.env` already exists, keep it; do not overwrite your working credentials.**

Start the local Docker application:

```sh
docker compose up --build
```

Check configuration without printing the resolved environment:

```sh
docker compose config --quiet
```

Run Django's configuration/database check inside the running web service:

```sh
docker compose exec web python manage.py check --database default
```

After changing `.env`, recreate the web service so Docker supplies the new values:

```sh
docker compose up -d --force-recreate web
```

Stop the services while keeping their named database volume:

```sh
docker compose down
```

Do not add volume-removal options as a routine troubleshooting step: they can remove the stored database. Also avoid printing full resolved Compose configuration when sharing output, because it can contain credentials.

The original README covers the alternative native Mac setup. Native and Docker databases are separate; do not start both on the same host port.

## 19. What migrations and the seed command do differently

**Migrations define the database structure. Seeding creates example records inside that structure.**

If a model field changes, Django may need a new migration. If an event description changes, that is a record change, not a schema migration. Applying existing migrations does not deliberately empty the database.

The shared seed command reads `events/data/demo_events.csv` from the project, not from anyone's Downloads folder. It converts spreadsheet dates and Yes/No settings into values the models can store.

The fresh base has eleven published events and 285 synthetic RSVPs: 93 account bookings and 192 guest bookings, using twelve attendee accounts. These are initial demonstration totals, not a requirement that later database counts remain fixed.

The supplied dates stay fixed. The July 2026 documentary event is past; the script does not move it into the future whenever Docker starts.

The seed uses `get_or_create()` and defaults for missing records. Existing event edits/passwords are preserved. It seeds reservations only for a newly created event, so it does not refill a booking someone deleted from an existing event. Event matching uses the original saved slug and the demo owner; a display-title edit alone does not create a duplicate on restart.

The `--remove-legacy` option explicitly targets the original eight named demo events owned by the demo organizer, their RSVPs and unused unchanged original sample categories. It is not a general database reset.

Seeded guest secrets are deliberately discarded after their hashes are saved. Use a fresh guest registration to demonstrate a private link. The seed inserts records directly rather than calling the normal RSVP-creation service, so it does not send confirmation emails.

## 20. Python patterns you will see repeatedly

| Pattern | How to read it |
| --- | --- |
| `def ...` | Defines a function |
| `class ...` | Defines a type of object, such as a model or form |
| `self` | The current instance inside a class method |
| `super()` | Calls behaviour inherited from the parent class |
| `@login_required` | Wraps a view with a login requirement |
| `@transaction.atomic` | Wraps the function's database work in a transaction |
| `request.POST or None` | Pass submitted form data, or make an unbound form when no data is supplied |
| `form.is_valid()` | Runs the form's validation and prepares cleaned data |
| `form.cleaned_data` | The validated/normalized values, rather than the raw POST dictionary |
| `form.save(commit=False)` | Builds an instance so server-controlled fields can be assigned before saving |
| `get_object_or_404(...)` | Finds an allowed record or returns an HTTP 404 response |
| `instance=event` | Tells a model form to edit this existing event |
| `**dictionary` | Supplies a dictionary's keys/values as keyword arguments |
| `setattr(event, field, value)` | Assigns a field whose name is held in a variable |
| `try` / `except` | Handles a specific kind of failure |
| `with ...` | Uses a resource/context and handles entering/leaving it |
| `lambda: ...` | A small function saved for later execution, used here for an after-commit callback |
| `f"...{value}..."` | Builds a string containing a Python value |

Do not describe `cleaned_data` as encrypted data. Do not describe a hash as reversible encryption. Do not describe a session cookie as the user's database password.

## 21. How to write comments in your own words

For each meaningful block, answer three questions:

1. What input is this code using?
2. What decision or change does it make?
3. Why does the project need that behaviour?

Then write a short explanation that matches the actual code. Explain a security/business reason where it helps; avoid just repeating the function's name.

For example, this comment explains both the query and its purpose:

```python
# Lock the event while checking its available places so simultaneous requests cannot reserve the same last seat.
event = Event.objects.select_for_update().get(pk=event_id)
```

Before adopting wording like that, explain in your own words what the surrounding transaction does. A comment saying the line “encrypts the event” would be inaccurate even if it sounded technical.

For a template loop, an explanation might be:

```html
<!-- Display one card for every published event that matched the visitor's filters. -->
{% for event in events %}
```

That snippet shows the beginning of the real loop, not a complete template. Find its matching `{% endfor %}` in the actual file.

Keep existing contributor/asset attribution. Do not remove CSRF tags, change form fields, weaken checks or alter code indentation while rewriting explanatory text. Python indentation changes program structure; template tags and HTML tags also need their matching closing parts.

### Short exercises

1. Find `catalog()` and explain why it filters to `PUBLISHED` before rendering cards.
2. Turn both contact toggles off in an organizer preview. Locate the Python code that enforces the same setting on submission.
3. Trace a fresh guest RSVP from route to form to service to model to confirmation page.
4. Explain why two separate name-only guests may share a name while one account cannot hold two current RSVPs for the same event.
5. Locate the guest-secret hash check and explain why the QR UUID cannot replace it.
6. Explain what happens if Brevo returns an error after the RSVP has committed.
7. Trace the event owner check used before exporting registrants.
8. Explain why cancelling an event and deleting a reservation have different database effects.

Use synthetic names for practice and an inbox you control if you intentionally test real email. Do not delete existing demonstration/user records merely to make the numbers look tidy.

## 22. Questions you should be able to answer without memorizing a script

| Question | The idea your answer should cover |
| --- | --- |
| Why Django? | The project uses its existing web, authentication, form, template and ORM facilities in one Python application |
| Why MariaDB? | It is the required persistent relational store and supports the transaction/locking approach used here |
| What is your main request flow? | Route, view, validated form, service, model/database and response |
| Why separate views and services? | Views handle HTTP; services organize the important booking/event rules and transactions |
| Why not detect duplicates by name? | Different people can have the same name; available identifiers and form attempts have different purposes |
| How do you stop overbooking? | Lock the event, recheck counts and save inside a transaction, backed by relevant database constraints |
| Why store a name/email snapshot? | A booking records the details supplied for that event, rather than silently following later profile changes |
| Why hash the guest token? | The database does not need the raw capability to compare a supplied secret |
| Why is the QR not the private link? | A public reference and a management credential have different security jobs |
| What if email fails? | The confirmed booking stays stored; the app logs a generic failure and does not claim inbox delivery |
| How do guest email links work? | The same private management URL is included in that guest's confirmation, while account links still require owner login |
| Why does a cancelled event still have RSVPs? | Event cancellation blocks new bookings without deleting existing reservations |
| What do the reports measure? | Current stored reservations, capacity and composition, not physical attendance |
| What testing has been completed? | Cite the actual verification record; distinguish local walkthroughs from the deferred unit-test suite |

Try answering each question aloud, then point to the function that supports the explanation. If you cannot find the relevant code, revisit that section rather than inventing a reason.

## 23. Common problems and where to look

| Symptom | First things to understand/check |
| --- | --- |
| Docker will not start | Docker Desktop, `.env` placeholders, required values and local port availability |
| Database connection error | Whether `db` is healthy; container Django uses `db:3306`, while native tools normally use the mapped host port |
| A page returns 403 | Role/ownership checks, a wrong guest secret or CSRF validation; read the specific operation rather than disabling security |
| A published event will not accept bookings | Its registration dates, start time and current capacity |
| An event is missing from the public catalog | Its publication status and the currently selected filters |
| Changing a CSV row did not overwrite a saved event | The seed intentionally preserves existing records; use the authorized organizer edit screen |
| No confirmation email arrives | Whether the RSVP collected email, whether Brevo is configured, the sender's approval and the provider/app status |
| Editing a booking did not send another email | The hook currently runs for new successful creations, not every update |
| An email lacks a QR | Whether that event has QR confirmation enabled |
| A link works on the PC but not a phone | Whether it points to localhost rather than an address the phone can reach |
| Too many requests / 429 | Shared-IP rate limiting for that area; allow the configured window to expire |
| A deleted RSVP cannot be restored | Cancellation is permanent deletion; a new registration must pass current rules |

For local app logs, use the existing project instructions and avoid sharing credentials or private links. Do not solve a permission or CSRF error by removing the check without first understanding why it rejected the request.

Before pushing, this read-only command tells you whether Git currently tracks your local environment file:

```sh
git ls-files -- .env
```

If it prints `.env`, that file is tracked: an ignore pattern alone will not remove it from tracking. Keep real credentials out of commits and get the tracking issue resolved before pushing. This guide does not change your `.env` or Git index.

## 24. What the project does not claim to do

The current code does not provide physical attendance scanning/check-in, payment processing, guest-count tickets, waitlists, a recoverable RSVP-cancellation history, automatic reconstruction of lost name-only guest links, live WhatsApp/SMS delivery, automatic email retries or a stored delivery-history dashboard.

Unit tests remain deferred. Configuration checks and local database/HTTP/browser walkthroughs recorded in [the verification record](docs/verification.md) are useful evidence, but they are not a completed unit-test suite.

The Docker setup starts a development server. Public deployment needs its own configuration review; this guide is not a claim that the development settings are production-ready.

For a course report, describe only what is implemented and what you actually checked. A useful final self-check is to choose one screen, explain the corresponding request path, identify which records it reads/writes and show where its permissions are checked.

## 25. Where to go after this guide

- [Original setup README](README.md): the main startup instructions and demo accounts.
- [Implementation map](docs/architecture.md): relationships, roles, lifecycle and privacy details.
- [Manual demonstration guide](docs/demo-guide.md): a sequence of features to practise in the browser.
- [Verification record](docs/verification.md): checks actually recorded and remaining limits.
- [Reference specification](docs/specification-v1.3.md): the original requirements; later explicit project decisions, including Brevo email/management links, take precedence where they differ.

This guide was checked against the repository files. It adds documentation only; it does not change application behaviour, add tests or make database changes.
