# Manual demonstration guide

Use synthetic information only. The demo account emails and initial password are listed in the README. No real message is sent by the default setup.

For the optional Brevo email demonstration, configure the private API key and verified sender as described in the README, then register once for an email-collecting event using an inbox you control. The email contains event details, the RSVP reference and a Manage reservation link, plus a UUID-only PNG attachment when the event enables QR confirmation. A guest's email link opens that booking without sign-in; keep it private. An account link requires signing in as its owner. Links use the portal address visited during registration, so localhost links work only on that computer. Seeded RSVPs are not emailed, name-only RSVPs are skipped, and an email failure must not remove the booking. Provider acceptance is not proof of inbox delivery.

## Public and guest journey

1. Open the catalog without logging in. Search for an event and try a category/date filter. Draft and pending events must not appear.
2. Open **University of Guyana’s Cancer Awareness & Holistic Health Event**. Its RSVP form requires only a name. Complete a fresh registration and save the private link. This event deliberately has QR confirmation disabled, as specified in the sheet.
3. Open **Language & Communication with Professor Ian Robertson**, register with a synthetic name and email, and show its QR preview/download. The QR contains the RSVP UUID, not the private management secret.
4. Use the private link to edit the name. Open the deletion confirmation; explain that confirming permanently removes the RSVP and releases its seat.
5. Demonstrate two independent guest registrations with the same name. Those are allowed. Repeating the exact same form attempt must not allocate another seat.
6. Open **Language & Communication with Professor Ian Robertson** for email-only registration and **UG Hindu Society – Annual Rangoli Competition & Diwali Show** for both contact fields. The final sheet has no WhatsApp-only event; use a separate organizer-created event if demonstrating that configuration.
7. Show that the WhatsApp preference starts checked and can be unticked. It does not authorize live messaging.
8. Open **Student Exam Success Seminar (Faculty of Social Sciences and UG Students Welfare)** without logging in. Registration redirects to login; its public event page is still visible. Its confirmed venue is George Walcott Lecture Theatre (GWLT).

The shared seed contains eleven published events with 285 synthetic RSVPs on a fresh database. **Experience PAIMîYE: A Documentary on Guyana's National Flower** retains its July 2026 date and closed registration window. Use an open 2027 event for a new registration demonstration. Restarting preserves edits and removed RSVPs, so later totals may differ from the initial base.

Explain the name-only limit clearly: if a guest loses the private management link and has no verified recovery channel, the system cannot recover the booking from a name alone.

## Account journey

1. Sign up using a fresh synthetic email and an international phone number.
2. Update the profile and show My RSVPs. Signup and event registration are separate.
3. Register for a login-required event. Its RSVP is attached to the logged-in account and stores the name/contact snapshot used for that event.
4. Open its confirmation and QR when enabled. Guest RSVPs are not pulled into the account by matching an email address.
5. Request organizer access, then show the pending status. A pending request must not expose organizer tools.

## Organizer and administrator journey

1. Log in as administrator and review the organizer request. Rejecting requires an explanation; approving grants the Organizers group.
2. Log in as organizer. Create an event draft and change the guest/login, email, WhatsApp and QR settings. Show the live and saved RSVP previews.
3. Submit the draft for initial review. It is not public until an administrator approves it.
4. Approve it as administrator. Return as its organizer, change its title/settings and save. The edit is immediately published without a second approval.
5. Register people, then try reducing capacity below the number of stored RSVPs. The form must reject the change.
6. Open the event's registrants and report. Show stored RSVP counts, remaining seats, utilization, and guest/account composition.
7. Export a filtered CSV. Contact columns reflect captured snapshots; WhatsApp numbers and private links are omitted.
8. Cancel a published event with RSVPs. The event and its remaining registrants stay stored; new registration is blocked.
9. Delete a separate unused draft/category after confirmation. A category referenced by an event must be protected.
10. Log in as the other organizer. Direct requests for another organizer's event, registrants or CSV must be denied.

## Code sections to explain in Q&A

- `portal/urls.py`: an address selects a view.
- `accounts/models.py`: email login and Django group-based organizer access.
- `events/forms.py`: an explicit list of editable fields prevents ownership/status input.
- `events/services.py`: first publication, immediate later edits and capacity checks.
- `rsvps/forms.py`: the event determines the fields; old RSVPs keep their captured field set.
- `rsvps/services.py`: event-row locking, duplicates, seat allocation and authorized hard deletion.
- `rsvps/views.py`: signed form keys, separate private guest links, UUID-only QR images.
- `rsvps/notifications.py`: one optional Brevo confirmation-email API call after commit; failures cannot undo registration.
- `reports/views.py`: ownership filtering and CSV formula escaping.

## Remaining submission tasks

Unit tests are deferred by the user. Later, add a small focused set for the important rules and the notification hook, then record fresh results. Do not label this deferred work as completed.

Prepare the final report (maximum 2,000 words/12 A4 pages), code screenshots, references, signed three-person mark distribution, source ZIP and demo rehearsal. Confirm the revised submission/demo dates with the group. Each member should understand the critical rules above.
