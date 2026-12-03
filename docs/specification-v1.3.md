# UG Events Portal V2 - Product and Technical Specification

**Course:** CSE3101 Internet Computing II, University of Guyana  
**Group:** Group 6 (three-person group; approval confirmed by group lead)  
**Version:** 1.3 - A-F decisions locked; simplified RSVP deletion, editing, QR and notification design  
**Updated:** 2026-12-03  
**Status:** Core functional decisions locked; visual/deployment defaults provisional; live WhatsApp messaging still requires compliant consent review  
**Purpose:** Authoritative planning reference for a later Codex Work handoff. This is not implementation code.

## 0. Version 1.3 decision log and source of authority

This specification supersedes v1.2. The group approved the following decisions on 2026-12-03. **These replace any older v1.2 wording about RSVP reactivation, published-event reapproval, cancellation history, separate QR tokens, or notification-attempt records.**

1. **Public RSVP policy:** Each event allows either public guest RSVPs or login-required RSVPs. Name is always mandatory; organizers independently enable/require email and WhatsApp-number fields. Both may be disabled, so **name-only public guest RSVPs are valid**. Public account sign-up is separate.
2. **Organizer onboarding:** Any registered user can request organizer access; an administrator approves or rejects that request. Only authorized organizers create events.
3. **Initial event approval versus editing:** Organizers create a DRAFT and submit it for administrator approval before the **first publication**. **After approval, the owning organizer may edit a published event immediately, without reapproval.** Ownership and publication status cannot be forged via the edit form. All validation, capacity, and permissions still apply. Changed RSVP field requirements apply to future RSVPs only.
4. **Hard RSVP deletion (A):** An authorized attendee or guest with the private management link can cancel an RSVP via a confirmation step; the RSVP record is **permanently deleted**, releasing its seat. There is **no cancelled RSVP history, reactivation workflow, or historic cancellation report**. A later registration is a fresh RSVP and must pass normal checks.
5. **Duplicate detection (C):** For an existing RSVP to the same event, match account identity and normalized email/WhatsApp when collected. Do not assume matching names identify people. Name-only guests may independently register under the same name. Submitting the *same form attempt* must not inadvertently create two reservations.
6. **Capacity and event cancellation (D):** Capacity cannot be reduced below the number of existing RSVPs, including with concurrent requests. An organizer may cancel a published event even with RSVPs; the event and remaining RSVP records are kept, and new RSVPs are blocked. Event cancellation does not delete registrants.
7. **Simple guest protection (E):** Django CSRF validation, a per-form submission key to avoid double-submission, and basic public-route rate limiting. No CAPTCHA or separate anti-abuse platform is mandatory.
8. **QR (locked):** When enabled for an event, QR generation/download uses **the unique RSVP UUID directly**, without a second QR-token database model. The UUID is a reference only, not a secret granting edit/delete access. A private guest management link uses a distinct unguessable secret.
9. **Notification hook (F):** A single configurable outbound HTTP POST function runs after a successful RSVP commit only when enabled and eligible. When absent or failing it must not affect the RSVP. Basic mocked success/failure/unconfigured tests suffice. **No real email/WhatsApp delivery, dedicated notification microservice, or NotificationAttempt table is required.**
10. **Reporting:** Organizer/admin CSV export is mandatory. Reports show current stored RSVPs and capacity, not historical attendee cancellations or physical attendance. QR scanning/check-in and guest counts remain out of scope.
11. **WhatsApp communication preference:** The requested RSVP checkbox appears prechecked when the WhatsApp field is enabled and can be unticked. This is a *requested preference*, **not proof of valid opt-in for live messaging**. Actual WhatsApp sending remains disabled until a compliant affirmative consent mechanism is reviewed.
12. **Project logistics:** Lecturer approved the project; the group reports approval for three members and an extended deadline. Exact revised due/demo dates are not yet available. Frontend style and repository/hosting choices remain provisional.

Source precedence: *Semester Project Instructions v2* > lecturer approval/feedback > confirmed group decisions > optional choices in the original project brief. The project's CSE2201 predecessor must be distinguished from the substantially redeveloped Python/MariaDB V2; any reused code/assets must be attributed and comply with university rules.

Primary course sources: `CSE3101_Semester_Project_Instructions v2 (1).pdf`, `LEcturere Feedback to project brief.pdf`, `CSE3101_group_6_project_brief (3).docx`, course outline and lecture resources supplied in the project.

References to verify before live WhatsApp sending:
- WhatsApp Business Messaging Policy: https://whatsappbusiness.com/policy/
- Guyana Data Protection Act 18 of 2023: https://www.parliament.gov.gy/publications/acts-of-parliament/dataprotectionact18of2023
- Guyana data protection/consent overview: https://dpi.gov.gy/data-protection-bill-passed-in-national-assembly/

## 1. Problem and objectives

University of Guyana event information is scattered across disconnected channels. This portal consolidates approved event listings, lets **visitors and account holders** RSVP under event-specific registration policies, and equips approved organizers and administrators to manage events, contact data, capacities, approvals and reports.

Success means:
- Django/Python enforces validation, role and object permissions, approval, contact requirements, capacity and consent boundaries on the **server**.
- MariaDB operates as a separate durable service; no SQLite, flat files or in-memory database as the final store.
- All primary entities have appropriate CRUD paths, including safe update/delete rules, confirmation and handling of dependent records.
- Organizer- and admin-specific, accurate reports and **CSV exports** are demonstrated.
- Public guests can complete and manage eligible RSVPs **without ever signing in**, including name-only RSVPs when both contact fields are disabled. This assumes they retain their private management link.
- QR-enabled events issue an immediately downloadable QR even if no notification provider is configured.
- External API call failure cannot undo a valid RSVP or claim an email/WhatsApp message was delivered.
- The demonstration works locally with realistic seeded data and automated test evidence.

## 2. Scope boundaries

### Must implement
- Public, searchable, filterable catalog of **published** UG events.
- Public account sign-up, login/logout, profile and organizer-access request.
- **Per-event RSVP access:** `LOGIN_REQUIRED` or `PUBLIC_GUEST_ALLOWED`.
- **Per-event contact capture:** name always mandatory; organizer can turn email and WhatsApp number collection on/off **independently**, including turning **both off** for a valid name-only public RSVP.
- Public guest RSVP, confirmation, QR download when enabled, and safe guest self-management through a private link.
- Logged-in RSVP, simple duplicate detection using available identifiers, confirmed hard deletion of RSVPs and capacity integrity.
- Organizer role request and administrator review; organizer-owned event CRUD, **initial** admin publication approval, and immediate organizer edits after publication.
- Category CRUD; role-specific dashboards, practical reports, filtered CSV exports.
- Optional QR confirmation per event using RSVP UUID; simple configurable outbound HTTP notification hook with mocked tests and no persistent notification-attempt table.
- Responsive UI, useful validation errors, authentication/authorization, CSRF, submission-key protection, basic rate limiting, MariaDB transactions, focused tests and local demo.

### Excluded without explicit scope change
- Real sending of email, WhatsApp or SMS; external provider accounts; live marketing campaigns.
- Attendance check-in, QR scanning and attendance-rate analytics.
- Guest counts, paid tickets, assigned seating, waitlists, recurring series or external attendee identity verification.
- Public unauthenticated access to registrant lists or personal contact information.
- Microservices, APISIX, Kubernetes, mandatory cloud hosting, Ansible, event edit-version approval queues, notification attempt-tracking infrastructure and other infrastructure extras.

## 3. Roles and per-event access

**Public visitor (guest):** Browse and inspect published events; register for a public-enabled event without an account; receive a private confirmation/management link; view/download an enabled QR and update or permanently delete their own RSVP (after confirmation) using that link. Cannot submit an RSVP to a login-required event without signing in.

**Registered user (attendee):** All public abilities; has account-managed RSVPs and profile, and can request organizer privileges. A registered user can RSVP to both public-enabled and login-required events; for public-enabled events the RSVP is linked to the account when the session is authenticated.

**Approved organizer:** All attendee abilities; manages their own events, chooses RSVP login/contact and QR settings, submits for review, views their own registrants and reports, exports authorized data. Initial publication requires admin approval; **subsequent edits to their published events take effect immediately**. Cannot self-approve new events or grant their own role.

**Administrator:** Reviews organizer-access and event submissions, maintains users/categories, manages permitted moderation actions and system-wide reports/exports. Can only inspect guest private details for a legitimate administrative purpose.

### Registration matrix

| Event registration policy | Guest | Signed-in attendee | Organizer/admin as attendee |
|---|---|---|---|
| `PUBLIC_GUEST_ALLOWED` | May RSVP via guest form | May RSVP using account | May RSVP using account |
| `LOGIN_REQUIRED` | Redirect to sign-in/sign-up before RSVP | May RSVP | May RSVP |

The public **event catalog** remains browsable regardless of the registration mode. The login restriction applies to the RSVP transaction, not event visibility.

### Field matrix for every RSVP form

| Field | When displayed | Required? | Notes |
|---|---|---|---|
| Full name | Always | **Yes, without exception** | Capture an RSVP-time snapshot even for signed-in users |
| Email | When organizer enables `collect_email` | Yes if enabled | Validate and normalize; use account value as prefill when signed in |
| WhatsApp number | When organizer enables `collect_whatsapp_number` | Yes if enabled | International number, preferably E.164, with clear country-code UX |
| WhatsApp communications checkbox | When WhatsApp number is collected | No | Requested **pre-checked** appearance; explicitly removable; separate consent rules below |
| Password | **Never** on guest RSVP | Only on separate account sign-up/login forms | A guest is not automatically created as an account |

**Interpretation of toggles:** `collect_email=true` means field shown and required; `false` means not shown and not needed. Same for WhatsApp number. Name cannot be toggled off. This minimizes the organizer UI to three simple settings: login required, collect email, collect WhatsApp. The organizer must be able to preview the resulting RSVP form before publishing. **Both contact toggles OFF is an expressly permitted configuration**, including for a public-enabled event; no hidden account/contact minimum may override it.

## 4. Core journeys

### Journey A - Visitor registers for a public event without logging in

1. Browse public events, choose a published event configured as `PUBLIC_GUEST_ALLOWED`, and press RSVP.
2. View the form whose fields depend on organizer settings. Name is always required; email/WhatsApp appear only when enabled. If WhatsApp appears, the communication-preference checkbox is visible and initially checked as requested, and can be unticked.
3. Submit the form. Server validates required fields, event window, capacity, duplicate identifiers **only when available**, and idempotency of the submitted request. For a name-only public event, name alone is enough; do not reject for missing email/WhatsApp or an account.
4. The server creates an **RSVP with no User foreign key**, associates snapshot contact fields actually collected, and returns a success page with confirmation reference and a **private management link**.
5. If QR is enabled, the guest can immediately view/download a QR confirmation on the confirmation page. No email delivery is assumed.
6. The guest is explicitly instructed to save/bookmark or securely copy the private link to revisit, correct permitted fields or permanently delete the RSVP after confirmation. The private link is a capability credential; it must not be guessable or exposed to other attendees. This warning is especially important when the RSVP captures no contact information.
7. If the guest loses the link and no verified contact/recovery channel exists, **self-service recovery is unavailable**; the interface must say so. A name alone does not prove ownership and is never enough to reveal, recreate or rotate another person's management secret. Any administrative recovery requires separate identity verification; no such mechanism is mandatory for name-only RSVPs in V2.

### Journey B - Signed-in user RSVPs

1. User signs in only if the event requires it, or chooses to sign in for convenience on a public event.
2. RSVP form always requests a name and conditionally collects the organizer-enabled contact fields. Name/email/phone can be prefilled from their profile **when those fields are enabled**, but data must be confirmed/validated.
3. RSVP links to User and holds its own contact snapshot so reports reflect the information given for that specific event.
4. Confirmation and any optional QR can be revisited from **My RSVPs**, independently of external messaging.
5. A user may delete an RSVP after a confirmation step. A later RSVP is a new registration with a new UUID and is accepted only if the event is still open and has capacity.

### Journey C - Organizer privileges

1. Any registered account may submit a request for organizer rights; duplicates while pending are blocked.
2. An administrator approves/rejects with status and reason.
3. Only after approval does Django authorize organizer screens and event creation.

### Journey D - Organizer creates/publishes an event

1. Organizer sets event details, registration time window, capacity, `registration_access`, `collect_email`, `collect_whatsapp_number`, and `qr_confirmation_enabled`.
2. The event starts DRAFT, moves to PENDING on submission, and appears publicly only after administrator approval.
3. Organizer sees a **form preview** for the chosen access/field settings before first submission.
4. Public visitors or signed-in users RSVP as allowed by the approved event configuration.
5. Organizer sees registrant counts, guest-vs-account composition and the contact fields legitimately collected for that event; CSV export is available.
6. After the first approval, the owning organizer can edit the published event **without another approval step**, including its registration settings. Updates are validated, cannot bypass capacity or ownership rules, and only affect future RSVP field requirements. Existing RSVP snapshots remain valid.
7. Organizer can cancel a published event even if registrations exist: keep the cancelled Event and its remaining RSVPs for registrants to view; block new RSVPs. Unused categories and draft events with no RSVPs can be hard-deleted after confirmation.

### Journey E - Reporting

1. Signed-in attendees see personal RSVP history; guests only see **their own** RSVP via its private management link.
2. Organizer sees event-specific **current RSVP counts**, remaining seats, utilization, public versus authenticated RSVP counts, and authorized contact data; CSV is mandatory. No historic cancellation count exists.
3. Administrator sees event counts, approval queues, organizer requests, **currently stored RSVP totals**, event/category summaries and filtered CSV exports. None is described as actual attendance.

## 5. Logical data model and ERD rules

All tables use Django ORM, MariaDB/InnoDB, server validation, foreign keys/indexes and migrations. The following fields are architectural requirements; exact Python model names are up to the implementation plan.

### User (custom Django user model, defined before first migration)

`id`, normalized unique email/login identity, first and last names, phone (if required for account sign-up), password hash, active state, created/updated timestamps. Organizers/admins are represented through Django groups/permissions, not independently mutable role strings. Account-level WhatsApp preferences may exist, but **do not override refusal on a particular RSVP**.

**Account registration remains separate from event RSVP.** Creating a guest RSVP must not create a user or generate a password. Account sign-up can continue to require name, email and phone as previously planned; the organizer's RSVP field settings apply to event RSVP forms, not to account sign-up.

### OrganizerRequest

`id`, `requester_user_id` (required FK), `status` (PENDING/APPROVED/REJECTED), reason, reviewing admin, review timestamp/notes, creation/update timestamps. At most one pending request per user.

### EventCategory

`id`, unique name, description, active state, created/updated timestamps. Deletion must be safe when events reference a category.

### Event

`id`, organizer FK, category FK, title, slug, description, venue, start/end timestamps, registration open/close timestamps, capacity, status (`DRAFT`, `PENDING`, `PUBLISHED`, `REJECTED`, `CANCELLED`), initial reviewer/date/reason, created/updated timestamps.

Per-event RSVP settings:
- `registration_access`: `PUBLIC_GUEST_ALLOWED` or `LOGIN_REQUIRED`; proposed default `PUBLIC_GUEST_ALLOWED`, clearly visible to the organizer.
- `collect_email`: boolean; proposed default true; when enabled, field is shown and required, otherwise not captured.
- `collect_whatsapp_number`: boolean; proposed default true; when enabled, field is shown and required, otherwise not captured.
- `qr_confirmation_enabled`: boolean; default false. Download a QR containing the RSVP UUID when true.

**Approval lifecycle:** `DRAFT -> PENDING -> PUBLISHED` (or `REJECTED` with resubmission). Initial publishing requires an administrator. The event owner may edit a `PUBLISHED` event directly **without reapproval**; editing cannot change ownership or approval status, and must enforce dates, capacity, and RSVP-policy validation. New field requirements apply only to future registrations and must not invalidate stored RSVP snapshots.

**Event cancellation:** A `PUBLISHED` event may become `CANCELLED` even with RSVPs. It stays in the database with its existing RSVPs (visible to registrants), but accepts no further registrations. No separate event archive or approval-version table is necessary. **Do not reduce capacity below current RSVP count.**

**Safe event/category deletion:** Allow confirmed hard deletion of an unused category or an owned draft event **only when no RSVP/dependent Event exists**. Protect foreign keys; for published events with RSVPs, use event cancellation, not cascading deletion.

### RSVP

`id` (**UUID primary key**, unique per RSVP and encoded directly in optional QR), `event_id` (required FK), `attendee_user_id` (**nullable FK**), `attendee_name` (**always required**), `email_snapshot` (nullable, normalized), `whatsapp_e164` (nullable, normalized), `registered_at`, `updated_at`, `registration_source` (`GUEST`/`ACCOUNT`), and a unique `submission_key` used to prevent accidental duplicate submission of one form attempt.

**There is no RSVP `CANCELLED` status, `cancelled_at` field, reactivation workflow or cancellation-history table.** All stored RSVP rows represent active registrations on their Event, including preserved RSVPs for a separately cancelled Event. Once the RSVP owner confirms cancellation, **delete the RSVP row**, release its seat and invalidate its QR reference and private management link. A new registration generates a fresh UUID and passes every eligibility/duplicate/capacity check again.

If WhatsApp is collected, store only the minimum needed RSVP-level preference/consent metadata, such as `whatsapp_checkbox_submitted`, notice version, and consent capture timestamp where supported by a valid affirmative flow. `whatsapp_messaging_authorized` remains false without legally adequate affirmative consent. Providing a number or leaving a prechecked box unchanged is not itself authorization for live WhatsApp sends.

**Guest management:** `management_token_hash` (nullable for signed-in RSVPs), with the private high-entropy token shown once on registration. This token grants authorized *guest management*; it is **separate from the RSVP UUID**. Never put it in QR, CSV exports, public listings, logs or an outbound notification payload. A guest with a name-only RSVP who loses the link has no verified self-service recovery method.

**Simple duplicate and capacity strategy:**
- Allow at most one existing RSVP per `(event_id, attendee_user_id)` for non-null user IDs.
- When email/WhatsApp is collected, reject an existing RSVP on the same Event that matches either normalized email or normalized WhatsApp number. Do not disclose who holds it or issue their management link. Implement appropriate unique constraints on nullable values and server-side checks; test behavior against **MariaDB**, not SQLite.
- **Name-only public guests:** matching names are allowed for independent form submissions. Do not enforce name uniqueness, invent an identity, or promise lost-link recovery based on a name.
- A form submission key prevents accidental double-click/replay of the **same registration attempt** while its RSVP exists; it does not falsely identify a returning name-only guest across sessions. New registrations after cancellation require fresh form submissions.
- Check capacity and create the RSVP inside a MariaDB transaction with appropriate locking. Count currently stored RSVPs on the Event, not historical deletions. **Never permit capacity to drop below current registrations**, including under concurrent submissions.

### Relationships

User 1:N Events as organizer; User 1:N OrganizerRequests; EventCategory 1:N Events; Event 1:N RSVPs; User (optional) 1:N RSVPs as attendee. **No NotificationAttempt entity** is required: the notification hook is a function, not a stored delivery system.

## 6. Permissions and privacy matrix

| Action | Guest | Signed-in attendee | Organizer | Admin |
|---|---|---|---|---|
| Browse published event | Yes | Yes | Yes | Yes |
| RSVP to public-enabled event | Yes | Yes | Yes | Yes |
| RSVP to login-required event | No | Yes | Yes | Yes |
| View/change guest RSVP via its **private management secret** | Yes, owner of secret | Yes, owner of secret | Not by default | Moderation only |
| View/change own account RSVP | No | Yes | Yes | Yes |
| Request organizer role | Must register account first | Yes | N/A | N/A |
| Create/edit events | No | No | Own events | Authorized events |
| Change RSVP requirements / QR preference on owned event | No | No | Own events, effective immediately | Yes |
| Approve organizer/event requests | No | No | No | Yes |
| View organizer-specific registrant reports | No | No | Own events | Yes |
| Export event CSV | No | No | Own events | All events |
| Manage users/categories/platform reports | No | No | No | Yes |

**No public endpoints expose attendee email, WhatsApp, private RSVP details, or management capability. An RSVP UUID in a QR is a reference, not a public authorization credential.** An organizer's right to see/copy specific contact fields must be authorized and linked to a legitimate event-management purpose. The default organizer CSV omits WhatsApp numbers unless access is explicitly approved; permitted contact columns must correspond to fields actually collected for that event.

## 7. Business rules and acceptance expectations

| ID | Server-side rule | Expected result |
|---|---|---|
| BR-01 | Only published events appear to the public. | Draft/pending/rejected not accessible by public detail URL. |
| BR-02 | Event start/end and registration dates are chronologically valid. | Invalid dates rejected with useful errors. |
| BR-03 | Capacity must be positive and cannot be reduced below currently stored RSVPs. | Invalid capacity or reduction below registrations is rejected. |
| BR-04 | Only eligible published, open, noncancelled events accept new RSVPs. | Closed/cancelled/unapproved requests rejected. |
| BR-05 | Organizer chooses public guest RSVP or login-required RSVP per event. | Guest access allowed/denied accordingly, including direct POST. |
| BR-06 | **Name is mandatory in every RSVP** regardless of account/guest mode. | Missing/blank name rejected; never inferred as optional. |
| BR-07 | Email and WhatsApp fields appear and become required only when enabled by organizer; **both may be disabled**. | Name-only guest RSVP succeeds without account/contact, while disabled fields are not required or disclosed. |
| BR-08 | Server normalizes and validates submitted email and WhatsApp number when collected. | Bad address/phone rejected; no partial booking. |
| BR-09 | An RSVP can exist with `attendee_user_id = NULL`. | Guest RSVP remains valid and reportable. |
| BR-10 | No existing duplicate RSVP per event for the same account or collected normalized email/WhatsApp identifier. | An existing match is rejected; a fresh registration after deletion may succeed. |
| BR-11 | Name-only guest events cannot guarantee cross-session real-person uniqueness or lost-link recovery. | Same-request replay is idempotent; two independent same-name requests can be accepted; never recover by name alone. |
| BR-12 | Confirmed RSVP count must never exceed capacity, even with concurrent submits. | Last-seat race yields at most one confirmation. |
| BR-13 | RSVP cancellation requires confirmation and permanently deletes that RSVP row. | Seat is released; no reactivation or cancellation-history report. Future signup is a new RSVP. |
| BR-14 | Guests may manage an RSVP only with a valid high-entropy private management secret. | No access by knowing just event ID/name/phone/email. |
| BR-15 | QR is optional per event, generated directly from the RSVP UUID, and downloadable by its owner. | No external provider, QR token table or attendance scanner is required. |
| BR-16 | The QR UUID is an identifier and cannot grant access to private details or edit/delete operations. | Guests need their separate private management secret for actions. |
| BR-17 | Administrator approval is required for initial event publication only. | Forged self-publish requests are rejected; approved event editing is allowed to its owner. |
| BR-18 | Organizer privileges require approved OrganizerRequest. | Request alone grants no permissions. |
| BR-19 | Organizers may edit only their own events; they cannot change their event owner or initial approval outcome through forged input. | Cross-organizer edits and privilege changes are denied. |
| BR-20 | An organizer may edit a previously approved event immediately without reapproval; edits still validate event dates, capacity and registration rules. | Published updates take effect at once; existing RSVP snapshots remain valid and new field settings affect only future RSVPs. |
| BR-21 | Destructive operations need confirmation and safe foreign-key behavior. | Unused category/draft event can be hard-deleted; RSVP can be hard-deleted by owner; published Event with RSVPs is cancelled and preserved. |
| BR-22 | Reports/CSV are filtered by role and event ownership. | No other organizers' data leaked. |
| BR-23 | CSV formula injection must be neutralized and exports contain only authorized columns. | Spreadsheet-opening cannot execute CSV formula payloads. |
| BR-24 | WhatsApp checkbox is **prechecked in the requested UI** and may be unchecked. | UI expresses a preference, not automatic proof of lawful opt-in. |
| BR-25 | No WhatsApp send is authorized solely by a default/prechecked checkbox. | Live sending requires an additional demonstrable affirmative/compliant consent basis. |
| BR-26 | When enabled and eligible, the configurable notification HTTP hook runs after successful commit and never inside the RSVP transaction. | Hook errors do not undo an RSVP; no dedicated notification database entity is required. |
| BR-27 | No configured provider, missing destination or missing valid channel consent means skip without falsely claiming delivery. | Only a simple function result/log is required; no persisted notification status model. |
| BR-28 | Neither the public portal nor QR system claims to measure attendance. | Reports labeled registration/RSVP, not check-in. |
| BR-29 | Guest forms enforce CSRF, one submission key per attempt and basic rate limiting. | Prevent accidental duplicate clicks and obvious abuse without forcing accounts or CAPTCHA. |
| BR-30 | Historic RSVP contact capture follows the event's configured policy at registration time. | Later setting changes do not fabricate missing data. |

**Atomicity and concurrency:** Use an InnoDB-backed transaction (e.g., Django `transaction.atomic()` plus a lock on the relevant Event) when validating available capacity and creating an RSVP. Independently enforce uniqueness for supported identifiers. **Count currently stored RSVP rows** when calculating remaining seats; hard-deleted rows no longer count. Reject edits reducing capacity below that count.

## 8. QR confirmation and guest private-link design

### Locked simple design

- `qr_confirmation_enabled` is an organizer-controlled per-event toggle, default OFF.
- Each RSVP has **one UUID primary key**. The QR image encodes that UUID directly, in text form. No extra QR secret, signed payload, verification service or attendance system is required.
- QR-enabled guests and logged-in attendees can download the QR **immediately on the success page**. Signed-in attendees may access it from *My RSVPs*; guests may revisit using their private management link.
- A QR/UUID **does not authorize** a person to see private RSVP information or to update/delete an RSVP. Guest management is protected by an unrelated high-entropy private token stored hashed server-side; logged-in management requires ownership permission.
- Once an RSVP is permanently deleted, its UUID no longer identifies an existing registration and its private management link is invalid.
- No QR scanning, check-in, real confirmation emails or attendance claims are required.

### Accepted name-only limitation

Organizers may allow public events requiring only a name. Two independent RSVPs with the same name may be valid. Without a login, email, WhatsApp number, or retained guest management link, the system **cannot confirm the guest's identity or recover their lost link**. The success page should tell the guest to save the link; names are never treated as identity proof.

## 9. Simple notification API hook (provider-agnostic)

A small Django notification function can make a configurable **HTTP POST** to an external endpoint **after the RSVP database transaction commits**. It is disabled when no endpoint is configured. Actual email, WhatsApp or SMS sending is **not** required for V2.

- **When configured and allowed:** construct a limited request containing notification kind, event/RSVP UUID references and only the destination/metadata actually needed and legitimately collected. Never include guest management tokens, passwords or unnecessary personal information. Live WhatsApp delivery must remain disabled without a properly reviewed, affirmative opt-in.
- **When absent/ineligible:** skip the HTTP request; do not claim a message was sent.
- **When it fails/times out:** log only a safe error and let the RSVP remain successful. Do not retry automatically as part of this first-year project.
- **Tests:** a few mocked cases for successful HTTP response, failure/timeout and disabled configuration are enough. No real notification service, queue, database `NotificationAttempt` table or persistent delivery status is part of this scope.

The notification hook is primarily to demonstrate a **server-side API integration point** and may be connected to real providers in a separately approved future iteration.

## 10. Reporting and required CSV exports

**Guest - private RSVP confirmation:** A guest can review/download the optional QR or permanently delete only that RSVP with the private management link. There is no public registrant list.

**Signed-in attendee - My RSVPs:** Current/upcoming and past registrations that **still exist**, optional QR download, and a confirmed delete action. Deleted RSVPs no longer appear; no cancelled-registration history is maintained. Guest registrations are not automatically attached to accounts based on matching email.

**Organizer - Event Performance and Registrants:** Current RSVP total, capacity and remaining seats, occupancy percentage, public guest versus account RSVP counts, event status, and authorized contact fields that were collected for their own event. Filters by event/date/category; **CSV export required**. Cancelled **events** may be shown with existing registrations, but there is **no cancellation count/history for deleted RSVPs**.

**Administrator - Platform Operations:** Events by category/status, pending organizer and initial event-approval requests, currently stored RSVPs by event/category, and capacity utilization. **Filtered CSV export required.** Do not describe RSVP totals as measured attendance.

CSV should include only the authorized, relevant columns (e.g., event reference, RSVP UUID, name, collected email when permitted, guest/account source and registration timestamp). Organizer exports **omit WhatsApp numbers by default** pending specific authorization. Never export guest management tokens, password hashes or supposed historic cancellations. Escape spreadsheet-formula values safely and use UTF-8 with clear headers.

## 11. Frontend screen inventory

**Public:** home/catalog, listing filters, event detail, conditional RSVP form, guest success/QR download/private-link instructions, guest private RSVP detail/update/cancel, optional account sign-up/login.

**Registered attendee:** profile, contact preference, My RSVPs and QR/download, organizer-access request and status.

**Organizer:** dashboard, events list, event create/edit, **RSVP-policy toggles/form preview**, submit for admin approval, registrants, performance report and CSV export.

**Administrator:** review organizer access, review events, manage categories/users, global dashboard, reports and CSV export.

**Cross-cutting:** validation/error/403/404, capacity exhausted, duplicate with neutral safe messaging, confirmation before RSVP/category/draft deletion and event cancellation, printable confirmation page, accessible responsive form labels and errors.

Recommended frontend remains Django templates, CSS/Bootstrap and small amounts of JavaScript. Reuse only permitted V1 assets. Whether to modernize the old visual identity or create a new design remains open.

## 12. Consent and contact-data governance - compliance review required

**User-requested UI:** On event RSVP pages where WhatsApp number is collected, display a separate checkbox labeled in plain language, e.g., *"I agree to receive updates about this event from UG Events Portal via WhatsApp. I can opt out at any time."* It appears **checked initially**, but can be unchecked without preventing RSVP. Record the submitted preference, event, disclosure/notice version and collection timestamp (without unnecessary PII in logs).

**Important distinction:** The user requested a prechecked box that opts the visitor in. However, WhatsApp's Business Messaging Policy requires opt-in permission and honoring opt-outs; Guyana's data-protection framework describes consent as specific, informed and unambiguous, with affirmative action. A prechecked box alone may fail that standard. Therefore:

1. The UI appearance remains **requested but compliance-flagged**; do **not** interpret its submitted checked state alone as valid authorization to send WhatsApp messages.
2. Persist a **requested communication preference** separately from an **effective, verified consent flag**. The latter remains false unless an additional affirmative, compliant consent step is implemented and recorded.
3. Since no real WhatsApp sending is in the V2 scope, this does not block RSVP, QR generation or the mock notification API. A later WhatsApp activation requires a consent-flow review and, very likely, a switch to an **unchecked opt-in by default** or another clear affirmative mechanism.
4. Never bundle WhatsApp opt-in into agreeing to register for the event. Never block the registration when opted out. Allow withdrawal and keep enough metadata to enforce it.
5. No WhatsApp field shown means no WhatsApp RSVP consent checkbox and no implied consent. Event consent should not automatically authorize unrelated campaigns or all future events.

The implementation handoff must prominently carry this risk instead of silently creating a mass-messaging opt-in list from prechecked defaults.

## 13. Technology and deployment

- **Server:** Python/Django modular monolith; suggested apps `accounts`, `events`, `rsvps`, `reports`. A small notification function/module can live within the Django application; **no notification microservice/model is needed**. Business rules remain server-side.
- **Database:** MariaDB/InnoDB as an independent running service. Use Django ORM/migrations with correct indexes and locking. Specify supported Python/Django/MariaDB driver versions at implementation time.
- **Browser:** Django templates, responsive CSS/Bootstrap and limited JavaScript; CSRF-protected state changes and server validation everywhere.
- **Local run:** Docker Compose for Django + MariaDB, persistent volume, healthy database readiness, migrations, repeatable seed accounts/events/guest RSVPs, one-command startup. Public hosting optional.
- **Testing:** A small set of focused Django tests (validation, permissions, guest RSVP, duplicates, capacity, deletion and mock notification) plus manual mobile/browser/error-case checks. Test concurrency against MariaDB when feasible; do not rely on SQLite to prove row locking. CI is optional, not a prerequisite for a first-year demonstration.
- **Optional tools:** no APISIX, Kubernetes, Ansible or microservice split initially. New V2 repository recommended but not approved as a hard requirement.

## 14. Security and abuse controls

- Use Django password hashing, session/authentication, object-level authorization, CSRF and secure cookies under HTTPS.
- Treat the guest RSVP management link as a bearer credential: high entropy, hashed server-side, no public indexing, never displayed to organizers in raw form, **separate from the QR-encoded RSVP UUID**. Use basic rate limits on guest RSVP and management routes.
- Validate input and normalize contact fields; use ORM or parameterized SQL. Never authorize through hidden form controls or a passed User ID.
- Account RSVPs and guest RSVPs are **not mutually convertible** without explicit authorization; never bind a guest RSVP to a User just because a matching email was entered.
- Restrict personal-data visibility to authorized roles and event scopes; limit exports, log access, avoid public contact fields, and do not record opt-in where no number was collected.
- Add CSRF protection to authenticated and guest state-changing forms; use a per-form submission key against accidental duplicate submits; require a confirmation POST for destructive actions. No unauthenticated GET link may delete an RSVP.
- Prevent event approval, RSVP capacity, contact requirements and organizer role escalation via forged POSTs.
- Use safe deduplication errors to avoid confirming whether a specific email/WhatsApp number has already registered.
- For public web hosting, review retention periods, privacy notice, children/minors, host privacy/security and the legal basis for processing contact data.

## 15. Test and acceptance matrix

| ID | Acceptance scenario | Expected result |
|---|---|---|
| AT-01 | Guest browses event catalog | Published events only. |
| AT-02 | Guest direct-links pending event | Not accessible. |
| AT-03 | Admin approves organizer request | Organizer access granted, not before approval. |
| AT-04 | Organizer creates a draft, submits initial approval and later edits approved event | Initial publication requires admin; subsequent owner edits take effect immediately without reapproval. |
| AT-05 | Public event guest RSVPs with name only, contact fields disabled | Booking succeeds with nullable User/email/WhatsApp. |
| AT-06 | Login-required event guest attempts RSVP, including direct POST | Denied/redirected; no RSVP created. |
| AT-07 | Logged-in user RSVPs to public/login-required event | User FK and RSVP name snapshot saved. |
| AT-08 | RSVP name omitted in any mode | Validation error. |
| AT-09 | Organizer enables email only | Name/email required; no WhatsApp field/checkbox. |
| AT-10 | Organizer enables WhatsApp only | Name/WhatsApp required; no email required. |
| AT-11 | Organizer enables all contact fields | Name, email, WhatsApp validated and stored. |
| AT-12 | Contact field disabled | No hidden field requirement or unwanted capture. |
| AT-13 | WhatsApp checkbox displayed | Initially checked and may be unticked without blocking RSVP. |
| AT-14 | Prechecked checkbox submitted unchanged | Requested preference recorded, **not treated as verified opt-in for live messaging**. |
| AT-15 | Existing duplicate account/email/phone RSVP; then RSVP is hard-deleted and re-registered | Duplicate prevented while existing; after confirmed deletion, a fresh RSVP is possible if event eligible. |
| AT-16 | Two independent name-only guest requests use identical attendee names | Both may register if seats remain; same-request double-submit remains idempotent; no name uniqueness constraint. |
| AT-17 | Two attendees compete for last seat or organizer reduces capacity below bookings | Last-seat race cannot overbook; invalid capacity reduction is rejected. |
| AT-18 | Guest success page / private link | Confirmation accessible without login; secret cannot be guessed. |
| AT-19 | Guest tries another guest's RSVP without private secret | Access denied; no identity leak. |
| AT-20 | Guest edits or permanently deletes own RSVP through private link | Confirmation required for deletion; row and QR reference removed, seat released. |
| AT-21 | QR-enabled public RSVP | Immediate QR view/download, no email needed. |
| AT-22 | QR UUID used as edit/delete credential | Denied; private guest token or authenticated owner permission is required. |
| AT-23 | QR disabled | No QR generated/claimed, RSVP still confirmed. |
| AT-24 | Notification hook not configured or HTTP request succeeds/fails under mock | RSVP unaffected and no fake delivery claim; no delivery table required. |
| AT-25 | WhatsApp channel with no valid affirmative consent | No outbound WhatsApp attempt. |
| AT-26 | Organizer tries another organizer's event/report/CSV | Denied. |
| AT-27 | Reports with guest/account RSVPs and hard-deleted RSVP | Counts reflect currently stored registrations only, with no fabricated cancellations/attendance. |
| AT-28 | Authorized CSV download | Correct filtered columns and safe formula escaping. |
| AT-29 | Organizer edits event title/capacity/RSVP settings after initial approval | Authorized update takes effect immediately; no reapproval, capacity/validation rules enforced, earlier RSVPs retained. |
| AT-30 | Delete unused category/draft; cancel published event with RSVPs | Confirmed hard deletion for unreferenced records; cancelled event retains its remaining RSVPs and blocks new bookings. |
| AT-31 | Desktop/mobile/browser validation | Responsive forms and accessible errors. |
| AT-32 | Fresh local setup | Separate MariaDB, seed data, DB persistence, working demo. |
| AT-33 | CSRF/forged permissions, repeated form key and public guest rate limit | Server rejects unauthorized change; same submit does not add another RSVP; basic rate limiting works. |
| AT-34 | Guest creates name-only RSVP while email and WhatsApp capture are both disabled | RSVP is confirmed; User/email/WhatsApp nullable; no contact or login error. |
| AT-35 | Name-only guest loses private link and requests recovery using the name | System does not disclose or regenerate a management secret based on name alone; no unsupported recovery promise. |

The table is a **demonstration/acceptance checklist, not a demand for 35 automated unit tests**. Automate a small core set (RSVP validation, duplicates, capacity, permissions, hard deletion and a mocked notification call), then capture the remaining relevant paths with brief manual demo evidence. Verify the capacity race on MariaDB if possible. Explicitly demonstrate a name-only public RSVP, a login-required RSVP and the save-link/lost-link limitation.

## 16. Reporting, academic submission and milestone plan

Course submission remains: (1) well-structured source ZIP; (2) PDF report no more than **2,000 words** and **12 A4 pages**, including cover, synopsis, use-case diagram, implemented features by role, explained code/markup screenshots, test cases and references; (3) signed group mark distribution; and (4) in-person demo that runs locally. The project rubric weights demo 60, report 30 and Q&A 10.

**Suggested delivery slices:**
1. Architecture/permissions/ERD, custom User model, MariaDB/Compose and seed data.
2. Public catalog, public account creation, organizer requests and approvals.
3. Organizer events, per-event RSVP login/contact/QR settings, preview and event approval.
4. Both guest and account RSVP workflows, private guest links, transactional capacity, simple uniqueness, update and confirmed **hard delete**.
5. UUID-based QR generation/download without provider and a configurable notification function with simple mocked tests.
6. Role-specific reporting, filtered CSV and guest-vs-account analytics.
7. Focused automated tests plus manual mobile/browser evidence, source ZIP, PDF report, signed distribution and Q&A rehearsal.

Across three people, split responsibilities into: technical architecture/integration/security; events/organizer workflows/UI; RSVP/guest flows/reporting/QA. All three must understand critical server-side business rules and be able to explain them.

## 17. Pending decisions, defaults, and change control

| ID | Item | Current default / decision | Blocking? |
|---|---|---|---|
| O-01 | Revised submission and demo date | Extended, exact date not provided | Needed for scheduling, not functional model. |
| O-02 | Frontend look and feel | Modernize V1 theme but rebuild in Django | No. |
| O-03 | Repository and hosting | New V2 repository, local Docker first, cloud optional | No. |
| O-04 | Guest event with **name only** and no contact field | **Resolved and locked:** allowed, even when both contact toggles OFF. Duplicate-human detection and name-only link recovery cannot be guaranteed. | **Resolved - not blocking.** |
| O-05 | Organizer access to WhatsApp numbers in CSV | Omit by default pending authorization/privacy decision | No. |
| O-06 | Checkbox preselected vs provable consent | UI requested prechecked; **never activate live WhatsApp solely on that**; explicit opt-in redesign/review required | Blocks real messaging only. |
| O-07 | Enabled email/WhatsApp field optional or mandatory | Enabled = required, disabled = not captured | Clarify only if user wants a distinct 'shown but optional' mode. |
| O-08 | Optional QR delivery channel | RSVP UUID in QR, on-screen/download; real email not required | **Resolved / locked**. |
| O-09 | A-F scope decisions | RSVP hard-delete/no cancellation history; owner edits after initial publication without reapproval; simple duplicates/capacity/abuse controls and optional HTTP hook | **Resolved / locked**. |

**Change control:** Changes to required functionality need a rationale, expected model/UI/test/report impact and group-lead approval. Codex must not invent account requirements, send real messages, or change organizer-controlled capture settings without an approved requirement update.

## 18. Codex Work handoff instructions

- Read this **v1.3** specification before coding. First present a compact ERD, permission matrix, event state diagram, screen map, and implementation slices for review; do not overengineer the first-year coursework project.
- Support guest RSVPs with nullable User and contact fields. Name-only public guests are intentionally allowed, and the same name may occur on independent reservations.
- Make each RSVP primary key a UUID. Encode **that UUID directly** in the optional downloadable QR. QR possession does **not** grant edit/delete rights. Use a separate private link for guest management and account ownership for signed-in management.
- **Hard-delete** an attendee RSVP after authorization and explicit confirmation; no RSVP cancellation status/history, reactivation workflow or cancellation statistics. A new RSVP after deletion is a fresh registration. Never cascade-delete a published event's registrants.
- Initial event publication requires admin approval. After that, the **owning organizer edits published events directly**, without a pending-change table or second approval. Keep event ownership, capacity and date checks enforced server-side; new form settings apply only to future RSVPs.
- Cancelled **events** retain their remaining RSVPs and reject new registrations. Restrict deletion of referenced categories/events; allow confirmed hard deletion for unused categories and draft events without dependent records.
- Use simple account/email/WhatsApp duplicate checks where available; never enforce name uniqueness. Protect each submission attempt against double-clicks, add CSRF and a modest public rate limit, and keep seat allocation transactional on MariaDB.
- The notification feature is **one configurable HTTP POST function**, disabled unless configured; after-commit only and failure does not roll back RSVP. Use a few mocked tests, not a delivery microservice, queue or notification database entity. Never enable real WhatsApp sending based on a prechecked checkbox alone.
- Reports and CSV use **currently stored RSVP records** and organizer ownership filters. Do not invent historical RSVP cancellations or attendance counts. Organizer exports omit WhatsApp by default.
- Keep the test plan proportionate: a few core Django unit/integration tests and manual evidence sufficient to demonstrate rubric requirements. Use synthetic data and keep secrets/private guest tokens out of logs and version control.
- The final report must document only implemented functionality, proper V1 attribution and expected limitations, including name-only guest duplicate/recovery limits.


**Coding entry gate:** Core functional choices, including A-F and RSVP UUID QR, are resolved for planning. The application can proceed to final ERD/screen design. Frontend theme, repository naming, hosting and exact revised deadline remain administrative/design follow-ups, not blockers. WhatsApp opt-in compliance review is mandatory only before future real sending.
