#!/usr/bin/env python
"""Command entry point for migrations, local startup and admin tasks."""
# Read configuration from environment variables and select Django's settings module.
import os
# Forward terminal arguments to Django's command handler.
import sys

# Tell Django where the project's shared settings live.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal.settings")

# Check this condition before running the indented steps: __name__ == '__main__'.
if __name__ == "__main__":
    # Import django.core.management support for the Django migration definitions below.
    from django.core.management import execute_from_command_line

    # Forward the command after manage.py to Django.
    execute_from_command_line(sys.argv)
