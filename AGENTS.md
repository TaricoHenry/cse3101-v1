# Project working instructions

- Work in this `cse3101-v1` checkout. The separate CSE2201 project is a reference for the earlier work and coding style; do not change it as part of V2 work.
- Use ordinary Django views, forms, templates, authentication, the ORM and migrations with MariaDB. Keep the project suitable for a first-year CS course. Do not introduce another application/frontend framework without the user's request.
- Write straightforward code with clear names and explicit steps. Add a plain-language explanation above or beside almost every meaningful line of Python, HTML, CSS, JavaScript and configuration. Explain what it does and why so the group can understand it and later rewrite the comments in their own words. Keep HTML readable and indented.
- Keep the presentation barebones like V1: Arial, a dark green navigation bar, pale green page background, a yellow welcome box, plain white bordered boxes and square green buttons. Preserve the current feature flows when changing presentation or comments.
- The user has deferred unit tests. Do not add or run a unit-test suite until they change that instruction. Continue appropriate Django configuration checks, migration checks and local/browser workflow verification.
- Read `docs/specification-v1.3.md` for requirements and `docs/architecture.md` for the implementation map. Direct user instructions take precedence over suggestions in the reference specification.
- Preserve name-only guest RSVPs, separate guest management secrets, UUID-only QR payloads, confirmed RSVP hard deletion, transactional capacity, initial publication approval and immediate later owner edits.
- Do not enable real messaging, invent attendance data, expose registrant contacts publicly or put `.env`/private guest links into logs, exports or source packages.
- Update the README and verification record when behavior or setup changes. Report only checks actually completed.
