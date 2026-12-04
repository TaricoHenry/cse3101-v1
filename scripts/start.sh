#!/bin/sh
# Stop startup if a required command fails or a variable is unexpectedly unset.
set -eu

# Create any missing Django tables after MariaDB's healthcheck has succeeded.
python manage.py migrate --noinput

# Seed synthetic accounts/events only when this local setting is explicitly True.
if [ "${SEED_DEMO:-False}" = "True" ]; then
    # Replace the original eight examples; keep later event edits, passwords and RSVP deletions.
    python manage.py seed_demo --remove-legacy
# Finish the optional seeding block before starting the server.
fi

# Listen inside the container; the browser uses Compose's mapped 127.0.0.1:8000 address.
exec python manage.py runserver 0.0.0.0:8000
