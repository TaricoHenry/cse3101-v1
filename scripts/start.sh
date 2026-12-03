#!/bin/sh
# Stop startup immediately if a required command fails.
set -eu

# The database healthcheck has already completed before this runs.
python manage.py migrate --noinput

# Demo seeding can be turned off without changing the source code.
if [ "${SEED_DEMO:-False}" = "True" ]; then
    python manage.py seed_demo
fi

# Development mode is deliberate for this local coursework demo.
exec python manage.py runserver 0.0.0.0:8000
