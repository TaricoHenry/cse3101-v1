#!/bin/sh
### Tarico Henry
### DOCKER STARTUP SCRIP FOR THE DJANGO CONTAINER
## THE DOCKERFILE CALLS THIS AFTER COMPOSE HAS WAITED FOR THE DB HEALTHCHECK
## MIGRATIONS FIRST , OPTIONAL DEMO DATA NEXT , THEN THE WEB SERVER AT THE END
## KEEP THE ORDER CLEAR SO EVERONE CAN EXPLAIN WHY A FRESH DOCKER SETUP WORKS

# -e stops this scrip when a command fails and -u catches an unset variable being used.
# If migrations or the requested seed fail, we want startup to fail there as well;
# starting the server anyway would hide the real setup problem from the group.
set -eu

# Apply the tracked Django migrations to the database selected by our environment.
# This creates missing tables or applies later schema changes; Django records which
# migrations have already run, so normal restarts dont recreate the same tables.
# --noinput makes startup unattended instead of waiting for someone to answer a prompt.
python manage.py migrate --noinput

# Check the env switch before adding the shared demo data. The :-False fallback makes
# seeding opt-in when the variable is missing or empty, and the comparison is case sensitive.
# Only the exact text True enters this block; changing it to true doesnt do the same thing.
if [ "${SEED_DEMO:-False}" = "True" ]; then
    # Run the seed command that reads our committed event CSV and makes synthetic attendees.
    # --remove-legacy clears the original 8 demo events and their bookings, not every event.
    # The command preserves later event edits, existing passwords and deleted RSVPs on reruns.
    # Seeding creates these records directly and doesnt send confirmation emails to the samples.
    python manage.py seed_demo --remove-legacy
# End the optional seed step here so the server still starts when SEED_DEMO is off.
fi

# Listen on all interfaces INSIDE the web container so Docker's port mapping can reach it.
# Compose still publishes this on the laptop's 127.0.0.1 address; 0.0.0.0 isnt the browser URL.
# exec replaces this shell with Django, helping container stop signals reach the server.
# This is Django's development server for our local project demo , not a production server.
exec python manage.py runserver 0.0.0.0:8000
