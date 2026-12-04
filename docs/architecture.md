# Architecture and reading map

This plan implements the v1.3 functional decisions. The user's working instructions take priority over the specification's suggested test schedule: unit tests are deferred, and the code is kept simple and heavily commented.

## Main records and relationships

| Parent | Relationship | Child | Deletion rule |
| --- | --- | --- | --- |
| User | One organizer to many events | Event | Protect referenced organizers |
| User | One requester to many requests | OrganizerRequest | Protect users with request records |
| User | One reviewer to many reviews | Event / OrganizerRequest | Review reference may become null |
| EventCategory | One category to many events | Event | Protect referenced categories |
| Event | One event to many RSVPs | RSVP | Protect events with registrations |
| User (optional) | One account to many RSVPs | RSVP | Protect users with registrations |

An RSVP has a UUID primary key, a required name, optional account/contact fields, a unique submission key and a guest token hash when applicable. Guest and account RSVPs use the same table. Three nullable uniqueness constraints prevent duplicate account/email/phone registrations per event. No name uniqueness constraint exists.

There is no notification-attempt entity, QR-token entity, RSVP cancellation status or RSVP history table. Django adds its normal auth, group, permission and session tables.

## Permission matrix

| Action | Guest | Account | Organizer | Administrator |
| --- | --- | --- | --- | --- |
| Published catalog/detail | Yes | Yes | Yes | Yes |
| Public guest RSVP | Yes | Account-linked | Account-linked | Account-linked |
| Login-required RSVP | No | Yes | Yes | Yes |
| Manage guest RSVP | Private secret | Private secret | Private secret | Private secret |
| Manage account RSVP | No | Own | Own | Own |
| Request organizer access | Register first | Yes | Already approved | Already privileged |
| Event create/manage | No | No | Own events | All permitted events |
| First publication review | No | No | No | Yes |
| Registrants/report/export | No | No | Own events | All events |
| User/category administration | No | No | No | Yes |

Administrator access does not silently substitute for attendee ownership on private RSVP management pages. Staff use authorized registrant/report screens to inspect records. Public forms never accept ownership, role or approval fields.

## Event state changes

1. Organizer creates **DRAFT**.
2. Confirmed submission changes **DRAFT → PENDING**.
3. Administrator changes **PENDING → PUBLISHED** or **PENDING → REJECTED** with a reason.
4. A rejected event can be edited and resubmitted: **REJECTED → PENDING**.
5. Owner edits keep **PUBLISHED → PUBLISHED** immediately, with validation and capacity checks.
6. Confirmed event cancellation changes **PUBLISHED → CANCELLED**, retaining RSVPs and blocking new registrations.
7. Only an unused **DRAFT** can be hard-deleted. A referenced category cannot be deleted.

RSVP cancellation is a separate confirmed POST that deletes the RSVP row. It is not an event state transition.

## Screen map

| Area | Main screens |
| --- | --- |
| Public | Catalog/filtering, event detail, conditional RSVP form, signup/login |
| Private guest | Confirmation/private-link instructions, QR preview/download, update, confirmed deletion |
| Attendee | Profile, password change, My RSVPs, organizer request/status |
| Organizer | Event list, create/edit, live/saved form preview, submit, cancel/delete, registrants |
| Reports | Event/category/date/status filters, capacity/utilization, guest/account totals, filtered CSV |
| Administrator | Organizer/event queues, review pages, accounts, categories, global reports |

## Implementation order

1. Configuration, custom User, MariaDB, migrations and Docker services.
2. Accounts, public catalog and organizer requests.
3. Owned events, form preview, first publication and later editing.
4. Guest/account RSVPs, private access, duplicate checks, capacity and deletion.
5. UUID QR preview/download and optional after-commit HTTP hook.
6. Dashboards, authorized registrants and CSV.
7. Real database/browser checks, reading guide and demo instructions. Unit tests remain deferred.

## Capacity and privacy details

`events/services.py` and `rsvps/services.py` lock the relevant Event before a capacity edit, RSVP creation, RSVP update or deletion. This serializes last-seat allocation and capacity reductions on MariaDB/InnoDB. Database uniqueness constraints back up identifier checks.

Guest management secrets are HMAC-derived from a random per-form UUID and the browser session, using the Django secret key, then SHA-256 hashed in the RSVP row. The raw private link is shown on its authorized management page and, as explicitly requested by the user, included in that booking's confirmation email when email is collected and Brevo is configured. The browser's site address is passed through the creation service; the link is kept only in memory for the after-commit email and is not stored or logged. Account email links still require sign-in as the owner. Recent consumed form references in the browser session prevent an old deleted RSVP form from silently creating another reservation; no raw guest token is stored in that session map.

Private pages disable caching and indexing. The `same-origin` referrer policy prevents private links from being sent to other origins while preserving same-origin browser CSRF checks. Request log output redacts guest capability paths. No third-party scripts, fonts, images or analytics load on these pages.

The local rate-limit cache is shared between threads of one Django process. A later multi-process public deployment would need a shared cache and a production deployment review; that infrastructure is deliberately outside this local coursework setup.
