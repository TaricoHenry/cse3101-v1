#!/bin/sh
# Load local environment variables before starting Django from the virtualenv.
set -eu
cd "$(dirname "$0")/.."
exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
