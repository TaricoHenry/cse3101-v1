# A WSGI server imports application to serve the Django site.
import os
# Expose the standard Django application object to a WSGI server.
from django.core.wsgi import get_wsgi_application

# Choose the default value only when the caller has not already supplied one.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal.settings")
# Keep the organizer request being submitted or reviewed.
application = get_wsgi_application()
