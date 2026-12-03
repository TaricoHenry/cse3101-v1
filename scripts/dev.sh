#!/bin/sh
# Stop if a command fails or an unset variable is used.
set -eu
# Move from this script's folder to the project root before running manage.py.
cd "$(dirname "$0")/.."
# Use the project's Python environment and replace this shell with the local Django server.
exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
