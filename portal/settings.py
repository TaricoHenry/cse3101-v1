"""Shared settings; passwords come from the ignored local .env file."""
# Read configuration from environment variables and select Django's settings module.
import os
# Build file paths independently of the current terminal directory.
from pathlib import Path

# Read local settings from .env without hard-coding passwords in the source.
from dotenv import load_dotenv

# BASE_DIR points at cse3101-v1 regardless of the current terminal folder.
BASE_DIR = Path(__file__).resolve().parent.parent
# Load local .env values without replacing environment values already set by Docker.
load_dotenv(BASE_DIR / ".env")

# Require an actual secret instead of silently sharing a built-in password.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
# Enable the local development mode only when the environment value says true.
DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"
# Limit which hostnames Django accepts from browser requests.
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# The four coursework apps keep related files together.
INSTALLED_APPS = [
    # Enable Django's administrator, login/permissions and model-type support.
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    # Enable database sessions, saved page messages and local static-file discovery.
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    # Register the four coursework apps containing our models and pages.
    "accounts", "events", "rsvps", "reports",
]

# Middleware runs in order for every request and response.
MIDDLEWARE = [
    # Apply Django's normal browser security headers.
    "django.middleware.security.SecurityMiddleware",
    # Load and save the session associated with the visitor's session cookie.
    "django.contrib.sessions.middleware.SessionMiddleware",
    # Apply Django's common URL and HTTP request handling.
    "django.middleware.common.CommonMiddleware",
    # Reject state-changing forms that fail Django's CSRF verification.
    "django.middleware.csrf.CsrfViewMiddleware",
    # Attach the current signed-in account, or AnonymousUser, to the request.
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Make saved success/error messages available across page redirects.
    "django.contrib.messages.middleware.MessageMiddleware",
    # Prevent other pages from embedding this site in an unwanted frame.
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Add no-cache, no-index and same-origin referrer headers to private portal pages.
    "portal.middleware.PrivatePageMiddleware",
]
# Point Django at the project's main URL list.
ROOT_URLCONF = "portal.urls"
# Name the standard application object used by a WSGI server.
WSGI_APPLICATION = "portal.wsgi.application"

# Shared HTML files live in templates; app-specific files use subfolders.
TEMPLATES = [{
    # Choose Django's built-in template or cache engine for this configuration.
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    # Add the shared project templates folder to Django's template search.
    "DIRS": [BASE_DIR / "templates"],
    # Allow Django to find templates inside installed apps.
    "APP_DIRS": True,
    # Group the extra engine/connection options used below.
    "OPTIONS": {"context_processors": [
        # Make the current request and its selected filters available to templates.
        "django.template.context_processors.request",
        # Make the current user and permissions available to Django templates.
        "django.contrib.auth.context_processors.auth",
        # Make saved Django page messages available to the shared layout.
        "django.contrib.messages.context_processors.messages",
    ]},
}]

# MariaDB is the only database backend used by this project.
DATABASES = {"default": {
    # Use Django's MySQL backend, which also supports this MariaDB service.
    "ENGINE": "django.db.backends.mysql",
    # Read this project database's name from the environment.
    "NAME": os.getenv("DB_NAME", "ug_events"),
    # Read the limited application database account from the environment.
    "USER": os.getenv("DB_USER", "ug_events"),
    # Read the database password from the environment instead of source code.
    "PASSWORD": os.getenv("DB_PASSWORD", ""),
    # Read the database address; Docker overrides it with its db service name.
    "HOST": os.getenv("DB_HOST", "127.0.0.1"),
    # Read the database port; native and container connections use their respective ports.
    "PORT": os.getenv("DB_PORT", "3307"),
    # Group the extra engine/connection options used below.
    "OPTIONS": {
        # Use UTF-8 support that can store the full range of normal text characters.
        "charset": "utf8mb4",
        # Enable strict data handling and InnoDB on each database connection.
        "init_command": "SET sql_mode='STRICT_TRANS_TABLES', default_storage_engine=INNODB",
        # Use read-committed transactions together with the explicit event-row locks.
        "isolation_level": "read committed",
    },
}}

# Define our email-based user before creating the first migration.
AUTH_USER_MODEL = "accounts.User"
# Enable Django's built-in password strength checks.
AUTH_PASSWORD_VALIDATORS = [
    # Reject passwords that are too similar to the account's personal details.
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    # Require Django's configured minimum password length.
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    # Reject widely used common passwords through Django's built-in list.
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    # Reject passwords made entirely of numbers.
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
# Choose the page used when a view requires sign-in.
LOGIN_URL = "login"
# Return to the catalog after a successful login.
LOGIN_REDIRECT_URL = "catalog"
# Return to the catalog after a successful logout.
LOGOUT_REDIRECT_URL = "catalog"

# Store timestamps in UTC; display them in Guyana's local time.
LANGUAGE_CODE = "en-us"
# Display dates and times in Guyana's local timezone.
TIME_ZONE = "America/Guyana"
# Keep Django's built-in translation support available.
USE_I18N = True
# Store and work with timezone-aware timestamps.
USE_TZ = True
# Use a large automatic integer key when a model has no explicit key.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
# Set the browser URL prefix for CSS, JavaScript and images.
STATIC_URL = "static/"
# Tell Django where the project's shared static files live.
STATICFILES_DIRS = [BASE_DIR / "static"]
# Choose where collectstatic would gather files for a later hosted setup.
STATIC_ROOT = BASE_DIR / "staticfiles"

# Browser sessions use secure cookies when the app is configured for HTTPS.
SESSION_COOKIE_HTTPONLY = True
# Restrict cross-site sending of the session cookie.
SESSION_COOKIE_SAMESITE = "Lax"
# Require HTTPS for the session cookie when development mode is off.
SESSION_COOKIE_SECURE = not DEBUG
# Require HTTPS for the CSRF cookie when development mode is off.
CSRF_COOKIE_SECURE = not DEBUG
# Use the project's readable error page for a rejected CSRF check.
CSRF_FAILURE_VIEW = "portal.views.csrf_failure"
# Tell browsers not to guess a different type for a returned file.
SECURE_CONTENT_TYPE_NOSNIFF = True
# Keep page addresses from being sent as referrers to other sites.
SECURE_REFERRER_POLICY = "same-origin"
# Prevent another site from embedding the portal in an HTML frame.
X_FRAME_OPTIONS = "DENY"

# Local in-memory rate limiting is adequate for the single-process demo.
# A multi-worker public host must share this cache (for example with Redis).
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
# Keep the optional HTTP hook disabled when its URL is empty.
NOTIFICATION_URL = os.getenv("NOTIFICATION_URL", "")
# Read an optional endpoint credential from the environment.
NOTIFICATION_API_KEY = os.getenv("NOTIFICATION_API_KEY", "")

# Guest capability tokens must never appear in request/error log output.
LOGGING = {
    # Use the logging dictionary format expected by Python.
    "version": 1, "disable_existing_loggers": False,
    # Register the helper that removes guest capabilities from logs.
    "filters": {"private_links": {"()": "portal.middleware.PrivateLinkFilter"}},
    # Choose where filtered log messages are written.
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["private_links"]}},
    # Assign the console handler and severity level to these logger names.
    "loggers": {
        # Send ordinary Django messages through the private-link filter to the console.
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        # Filter development-server access logs so guest secrets are redacted.
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
        # Filter RSVP and export messages before showing them in the console.
        "rsvps": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
