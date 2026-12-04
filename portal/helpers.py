                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################

# Pulls in Python's hashing tools, which allow us to hash
# private guest tokens and IP addresses used for rate limiting.
import hashlib

# Allows us to keep a function's original name and details
# when we add our own access checks around it.
from functools import wraps

# Gives us access to Django's cache, where we temporarily
# store the number of requests made by each IP address.
from django.core.cache import cache

# Allows us to deny users access to pages or functions
# that they are not authorized to use.
from django.core.exceptions import PermissionDenied

# Allows us to send an HTTP response back to the user's browser,
# such as a message telling them they have made too many requests.
from django.http import HttpResponse



########################################### Organizer Access #########################################################
#######################################################################################################################

# Makes sure only approved organizers and administrators
# can access certain pages and functions on our Events Portal.
def organizer_required(view):

    # Keeps the original function's name and details
    # when we add our access checks to it.
    @wraps(view)

    # Creates a function that checks the user's access
    # before running the original function.
    def wrapped(request, *args, **kwargs):

        # Checks if the user is not logged in or does not
        # have organizer access.
        if not request.user.is_authenticated or not request.user.is_organizer:

            # Stops the user from accessing the requested page
            # and returns a 403 access denied error.
            raise PermissionDenied("Approved organizer access is required.")

        # Runs the original function if the user passes
        # both the login and organizer access checks.
        # *args and **kwargs pass along any additional information
        # needed by the original function, such as an event ID.
        return view(request, *args, **kwargs)

    # Passes back the function containing our access checks,
    # making sure these checks are carried out whenever
    # someone attempts to access the protected page.
    return wrapped


#
########################################### Administrator Access ######################################################
#######################################################################################################################

# Makes sure only administrators can access certain pages
# and carry out administrative actions on our Events Portal.
def administrator_required(view):

    # Keeps the original function's name and details
    # when we add our administrator access checks.
    @wraps(view)

    # Creates a function that checks the user's account
    # before running the original function.
    def wrapped(request, *args, **kwargs):

        # Checks if the user is not logged in or does not
        # have staff access.
        if not request.user.is_authenticated or not request.user.is_staff:

            # Stops the user from accessing administrator pages
            # and returns a 403 access denied error.
            raise PermissionDenied("Administrator access is required.")

        # Runs the original function once the user
        # passes both access checks.
        return view(request, *args, **kwargs)

    # Passes back the function containing our administrator
    # access checks instead of the original function alone.
    return wrapped



########################################### Rate Limits #########################################################
#################################################################################################################

# Limits how many requests can be made from an IP address
# within a certain period, helping to prevent spam and abuse.
# By default, allows 40 requests within 300 seconds (5 minutes).
# area identifies the part of the portal we are monitoring.
def rate_limit(request, area, limit=40, seconds=300):

    # Pulls the IP address of the connection making the request.
    # Uses "unknown" if the IP address is unavailable.
    # We use REMOTE_ADDR rather than trusting forwarded headers,
    # since users could provide fake IP addresses in those headers.
    address = request.META.get("REMOTE_ADDR", "unknown")

    # Uses SHA-256 to convert the IP address into a hash,
    # so we do not store the actual IP address in our cache key.
    # encode() converts the address from text into bytes.
    # hexdigest() converts the resulting hash into readable text.
    address_hash = hashlib.sha256(address.encode()).hexdigest()

    # Creates a cache key using the area being accessed
    # and the hashed IP address.
    # This allows us to keep separate request counters for areas
    # such as account signup and event registration.
    key = f"rate:{area}:{address_hash}"

    # Attempts to create a new request counter starting at 1.
    # The counter expires after the specified number of seconds.
    # cache.add() only creates the counter if it does not already exist.
    if cache.add(key, 1, timeout=seconds):

        # Allows the request to continue since this is
        # the first request within the new time period.
        return None

    # Attempts to increase the existing request counter.
    try:

        # Increases the number of requests by 1 and stores
        # the updated total in the count variable.
        count = cache.incr(key)

    # Handles the error that may occur if the counter expires
    # before we get a chance to increase it.
    except ValueError:

        # Creates a new counter starting at 1 and gives it
        # a fresh period before it expires.
        cache.set(key, 1, timeout=seconds)

        # Treats the current request as the first request
        # within the new time period.
        count = 1

    # Checks if the number of requests has exceeded
    # the maximum number allowed within the time period.
    # For example, the 41st request would exceed the default limit.
    if count > limit:

        # Creates an HTTP response telling the user that they
        # have made too many requests and need to wait.
        # HTTP status 429 means "Too Many Requests".
        response = HttpResponse("Too many requests. Please wait a few minutes and try again.", status=429)

        # Adds an HTTP header telling the browser how many
        # seconds it should wait before attempting another request.
        response["Retry-After"] = str(seconds)

        # Sends the error response back to the browser.
        # The calling function can use this response to stop
        # the request from being processed any further.
        return response

    # Returns None to let the calling function know that
    # the request limit has not been exceeded and the
    # request can continue normally.
    return None