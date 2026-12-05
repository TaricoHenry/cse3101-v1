                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Python's operating system tools, which allow us
# to access and set environment variables for our Django project.
import os

# Pulls in Django's WSGI tools, which allow a web server
# to communicate with our Django application.
# WSGI stands for Web Server Gateway Interface.
from django.core.wsgi import get_wsgi_application

##########################################################################################################################
##########################################################################################################################

# Tells Django to use the settings.py file inside our portal folder.
# This gives Django access to our database configuration,
# installed applications, security settings and other project settings.
# setdefault() only sets this value if one has not already been provided.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal.settings")

# Initializes our Django application so the web server can
# communicate with our Events Portal, process incoming requests
# and return responses to the user's browser.
application = get_wsgi_application()