                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Python's operating system tools, which allow us to access
# environment variables containing our project's settings and credentials.
import os

# Allows us to locate files and folders within our project
# regardless of which folder we are running the project from.
from pathlib import Path

# Allows us to load settings and credentials from our .env file
# instead of writing sensitive information directly into our code.
from dotenv import load_dotenv


############################################ Project Directory #########################################################
#######################################################################################################################

# Finds the main folder of our project, which is cse3101-v1.
# __file__ refers to this settings.py file.
# resolve() gets its full file path.
# parent.parent moves up two folders to reach our main project folder.
BASE_DIR = Path(__file__).resolve().parent.parent

# Loads the environment variables stored in our .env file.
# If Docker has already provided a value, it keeps Docker's value
# instead of replacing it with the value from our .env file.
load_dotenv(BASE_DIR / ".env")


########################################### Basic Django Settings #########################################################
###########################################################################################################################

# Pulls Django's secret key from our environment variables.
# Django uses this key for security purposes, such as signing data.
# If the key is missing, Django will raise an error instead of starting
# with an insecure default key.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# Determines whether our portal is running in development mode.
# When enabled, Django displays detailed error information to help
# us identify and fix problems during development.
# This is turned off by default for security reasons.
DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

# Lists the hostnames and IP addresses that Django accepts requests from.
# localhost and 127.0.0.1 allow us to run the portal on our own computer.
# split(",") separates multiple addresses into a list.
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")


############################################ Installed Applications #########################################################
#############################################################################################################################

# Lists all the Django applications used by our Events Portal.
# This includes Django's built-in applications and the four
# applications we created specifically for our project.
INSTALLED_APPS = [

    # admin gives us access to Django's administration dashboard.
    # auth handles user accounts, authentication and account privileges.
    # contenttypes helps Django identify and work with different models.
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",

    # sessions allows Django to remember users between requests.
    # messages allows us to display success and error messages.
    # staticfiles helps Django locate files such as CSS, JavaScript and images.
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",

    # accounts handles user accounts and organizer requests.
    # events handles event creation, management and approval.
    # rsvps handles event registrations and confirmations.
    # reports handles the generation and exporting of reports.
    "accounts", "events", "rsvps", "reports",
]


############################################# Middleware #########################################################
#############################################################################################################################

# Lists the middleware used by our Events Portal.
# Middleware allows Django to perform additional tasks when
# receiving requests from users and sending responses back to them.
# Requests pass through these middleware in the listed order,
# while responses generally pass through them in reverse order.
MIDDLEWARE = [

    # Adds Django's built-in security protections,
    # such as certain security-related HTTP headers.
    "django.middleware.security.SecurityMiddleware",

    # Allows Django to load and save a user's session,
    # helping the portal remember them as they move between pages.
    "django.contrib.sessions.middleware.SessionMiddleware",

    # Handles common URL-related tasks, such as adding
    # a missing trailing slash to a URL when appropriate.
    "django.middleware.common.CommonMiddleware",

    # Protects our portal against Cross-Site Request Forgery (CSRF).
    # Helps prevent another website from submitting unauthorized
    # requests on behalf of a user who is logged into our portal.
    "django.middleware.csrf.CsrfViewMiddleware",

    # Allows Django to identify the user making the request.
    # If the user is logged in, we can access their account details.
    # Otherwise, Django treats them as an AnonymousUser.
    "django.contrib.auth.middleware.AuthenticationMiddleware",

    # Allows success and error messages to remain available
    # when users are redirected from one page to another.
    "django.contrib.messages.middleware.MessageMiddleware",

    # Helps protect our portal against clickjacking by controlling
    # whether other websites can display our pages inside an HTML frame.
    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    # Pulls in our own middleware for protecting private pages,
    # such as account details, RSVP information and reports.
    # Adds instructions to prevent caching and search engine indexing,
    # and limits the sharing of private URLs with other websites.
    "portal.middleware.PrivatePageMiddleware",
]

# Tells Django where to find our project's main list of URLs,
# which connects incoming page requests to their corresponding views.
ROOT_URLCONF = "portal.urls"

# Tells a WSGI web server where to find our Django application
# so it can receive requests and send responses back to users.
WSGI_APPLICATION = "portal.wsgi.application"


############################################# HTML Templates ################################################################
#############################################################################################################################

# Configures how Django locates and processes the HTML templates
# used to display the different pages on our Events Portal.
TEMPLATES = [{

    # Tells Django to use its own built-in template engine
    # to combine our HTML files with information from the views.
    "BACKEND": "django.template.backends.django.DjangoTemplates",

    # Tells Django to look inside our project's main templates folder
    # for shared HTML files used throughout the portal.
    "DIRS": [BASE_DIR / "templates"],

    # Allows Django to also search for HTML templates
    # inside each of our installed applications.
    "APP_DIRS": True,

    # Holds additional settings for our templates.
    # Context processors automatically make certain information
    # available to our HTML pages without passing it manually from every view.
    "OPTIONS": {"context_processors": [

        # Gives our HTML templates access to the current request,
        # including information such as the selected search filters.
        "django.template.context_processors.request",

        # Gives our HTML templates access to the current user's
        # account information and privileges.
        # For example, we can use this to display organizer
        # or administrator options to the appropriate users.
        "django.contrib.auth.context_processors.auth",

        # Gives our HTML templates access to success and error messages.
        # For example, displaying "Event saved" after an organizer creates an event.
        "django.contrib.messages.context_processors.messages",
    ]},
}]


############################################# Database Configuration ########################################################
#############################################################################################################################

# Sets up the connection between our Django application
# and the MariaDB database used by our Events Portal.
DATABASES = {"default": {

    # Tells Django to use its MySQL database backend,
    # which also supports MariaDB.
    "ENGINE": "django.db.backends.mysql",

    # Pulls the name of our database from the environment variables.
    # Uses "ug_events" if no database name was provided.
    "NAME": os.getenv("DB_NAME", "ug_events"),

    # Pulls the username used to connect to our database.
    # Uses "ug_events" if no username was provided.
    "USER": os.getenv("DB_USER", "ug_events"),

    # Pulls the database password from our environment variables
    # instead of storing the actual password directly in our code.
    # Uses an empty string if no password was provided.
    "PASSWORD": os.getenv("DB_PASSWORD", ""),

    # Tells Django where our database is located.
    # 127.0.0.1 refers to our local computer.
    # When running through Docker, the environment can replace
    # this address with the name of our database service.
    "HOST": os.getenv("DB_HOST", "127.0.0.1"),

    # Tells Django which port to use when connecting to the database.
    # Uses port 3307 by default unless another port is provided
    # through our environment variables.
    "PORT": os.getenv("DB_PORT", "3307"),

    # Holds additional settings for our database connection.
    "OPTIONS": {

        # Allows our database to store a wide range of characters,
        # including letters, numbers, special symbols and emojis.
        "charset": "utf8mb4",

        # STRICT_TRANS_TABLES helps prevent invalid data from
        # being silently accepted by the database.
        # INNODB supports database transactions and row-level locking,
        # which we use when managing events and RSVP registrations.
        "init_command": "SET sql_mode='STRICT_TRANS_TABLES', default_storage_engine=INNODB",

        # Makes sure our database transactions cannot read changes
        # made by other transactions that have not been committed as yet.
        # This works alongside our database locks when managing RSVPs
        # and checking how many seats are available.
        "isolation_level": "read committed",
    },
}}


############################################ User Accounts and Passwords ####################################################
#############################################################################################################################

# Tells Django to use our custom User model from the accounts app
# instead of its default User model.
# Our custom model allows users to log in using their email addresses.
AUTH_USER_MODEL = "accounts.User"

# Lists Django's built-in password checks, which help users
# create stronger passwords when using forms that run these checks.
AUTH_PASSWORD_VALIDATORS = [

    # Prevents users from choosing passwords that are too similar
    # to their personal information, such as their name or email address.
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},

    # Makes sure the user's password meets Django's minimum length requirement.
    # Django requires at least eight characters by default.
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},

    # Checks the user's password against Django's list of commonly
    # used passwords, such as "password" or "12345678".
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},

    # Prevents users from choosing passwords made up entirely of numbers.
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Tells Django which page to send users to when they attempt
# to access a page that requires them to log in.
LOGIN_URL = "login"

# Sets the public event catalog as the default page users
# are sent to after successfully logging into their accounts.
LOGIN_REDIRECT_URL = "catalog"

# Sets the public event catalog as the page users
# are sent to after logging out of their accounts.
LOGOUT_REDIRECT_URL = "catalog"


############################################ Language and Timezone #########################################################
############################################################################################################################

# Sets American English as the default language used by Django.
LANGUAGE_CODE = "en-us"

# Sets our project's timezone to Guyana's local time (UTC-4).
# This is important when displaying event dates, registration periods
# and other dates and times on our Events Portal.
TIME_ZONE = "America/Guyana"

# Enables Django's built-in internationalization tools,
# which provide support for translating text into different languages.
USE_I18N = True

# Allows Django to work with timezone-aware dates and times.
# Our database connection uses UTC for timestamps by default,
# while Django can display them using Guyana's local time.
USE_TZ = True

# Tells Django to automatically create a BigAutoField as the
# primary key for models that do not have one explicitly defined.
# This gives each database entry its own unique numerical ID.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


############################################ Static Files ###################################################################
#############################################################################################################################

# Sets the URL prefix used to access static files,
# such as CSS stylesheets, JavaScript files and images.
STATIC_URL = "static/"

# Tells Django where to find the shared static files
# stored inside our project's main static folder.
STATICFILES_DIRS = [BASE_DIR / "static"]

# Tells Django where to gather the project's static files
# when we run the collectstatic command.
# This is useful when preparing our portal for hosting.
STATIC_ROOT = BASE_DIR / "staticfiles"


############################################ Security Setting ###############################################################
#############################################################################################################################

# Prevents JavaScript running in the browser from directly
# accessing the user's session cookie.
# This helps protect the cookie against certain attacks.
SESSION_COOKIE_HTTPONLY = True

# Restricts when the browser sends the user's session cookie
# along with requests coming from other websites.
# Lax allows certain normal navigation between websites
# while restricting other cross-site requests.
SESSION_COOKIE_SAMESITE = "Lax"

# Makes sure session cookies are only sent over HTTPS
# when development mode is turned off.
# Allows us to use HTTP while developing the portal locally.
SESSION_COOKIE_SECURE = not DEBUG

# Makes sure the CSRF security cookie is only sent over HTTPS
# when development mode is turned off.
CSRF_COOKIE_SECURE = not DEBUG

# Tells Django to use our own error page when a request
# fails its CSRF security checks.
CSRF_FAILURE_VIEW = "portal.views.csrf_failure"

# Prevents the browser from guessing a different file type
# from the one specified by our server.
# This helps prevent certain files from being treated as executable scripts.
SECURE_CONTENT_TYPE_NOSNIFF = True

# Prevents the browser from sharing our portal's page addresses
# with other websites when users follow external links.
# Page addresses can still be shared within our own website.
SECURE_REFERRER_POLICY = "same-origin"

# Prevents other websites from displaying our portal inside
# an HTML frame, helping protect users against clickjacking attacks.
X_FRAME_OPTIONS = "DENY"


############################################# Cache and Rate Limiting #######################################################
#############################################################################################################################

# Sets up Django's local memory cache, which temporarily stores
# information such as the number of requests made by an IP address.
# We use this for rate limiting to help prevent spam and abuse.
# The cache is stored in the application's memory rather than the database.
# Each application process has its own separate cache.
# If our portal is later hosted using multiple processes,
# we would need a shared cache such as Redis for consistent rate limiting.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


############################################ Notification Settings ###############################################################
##################################################################################################################################

# Read the private Brevo API key; missing credentials leave confirmation email disabled.
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()

# Use an address configured and verified as a sender in the Brevo account.
BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "").strip()

# Show a recognizable sender name without requiring another setup value.
BREVO_SENDER_NAME = os.getenv("BREVO_SENDER_NAME", "UG Events Portal").strip() or "UG Events Portal"


############################################# Application Logging ################################################################
##################################################################################################################################

# Configures how our Events Portal keeps track of application
# activity and errors.
# We also use our own logging filter to prevent private guest
# RSVP management tokens from appearing in the configured console logs.
LOGGING = {

    # version identifies the logging configuration format Python uses.
    # disable_existing_loggers=False keeps existing loggers enabled.
    "version": 1, "disable_existing_loggers": False,

    # Registers our PrivateLinkFilter from portal.middleware.
    # This filter searches log messages for private guest management
    # links and replaces their secret tokens with "[private]".
    "filters": {"private_links": {"()": "portal.middleware.PrivateLinkFilter"}},

    # Sets up where our log messages are sent.
    # StreamHandler writes messages to the console.
    # The private_links filter removes matching private tokens
    # before those messages are displayed.
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["private_links"]}},

    # Lists the loggers that use our console handler
    # and determines which types of messages they display.
    "loggers": {

        # Displays Django's general application messages in the console.
        # INFO allows informational messages, warnings and errors to be shown.
        # propagate=False prevents these messages from being passed
        # to higher-level loggers and potentially being displayed again.
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},

        # Displays messages generated by Django's development server,
        # such as requests made to different pages on our Events Portal.
        # Uses our console handler to remove matching private guest tokens.
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},

        # Displays messages generated by our RSVP application,
        # including information and errors logged by that application.
        # Uses the same console handler and private-link filter.
        "rsvps": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}