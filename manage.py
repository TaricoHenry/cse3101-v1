#!/usr/bin/env python
"""Command entry point for migrations, local startup and admin tasks."""
import os
import sys

# Tell Django where the project's shared settings live.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal.settings")

if __name__ == "__main__":
    from django.core.management import execute_from_command_line

    # Forward the command after manage.py to Django.
    execute_from_command_line(sys.argv)
