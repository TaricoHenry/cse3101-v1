#!/bin/sh
### Tarico Henry
### LOCAL DJANGO STARTUP SCRIP WHEN RUNNING PYTHON OUTSIDE DOCKER
## USE THE PROJECT VENV AND THE SETTINGS ALREADY PREPARED IN OUR .env FILE
## THIS STARTS DJANGO ONLY , IT DOESNT START THE DB OR RUN MIGRATIONS FOR US
## COMMNETS EXPLAIN THE SMALL STARTUP STEPS SO THE GROUP CAN FOLLOW ALONG

# Stop on a failed command or an unexpectedly missing variable instead of carrying on
# from the wrong folder or environment. These flags apply to this shell scrip itself.
set -eu
# $0 identifies the script we called; dirname finds its folder and /.. goes up one level.
# Moving there lets the relative .venv and manage.py paths work even when we launched
# the scrip from somewhere else. Quotes keep folder names with spaces together.
cd "$(dirname "$0")/.."
# Use the Python installed in this project's virtual environment, with its own dependencies.
# 127.0.0.1:8000 keeps this local server on the laptop; the database must already be reachable.
# --noreload switches off automatic code reloading, so source changes need a server restart.
# exec replaces this shell with the server process instead of leaving an extra wrapper running.
exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
