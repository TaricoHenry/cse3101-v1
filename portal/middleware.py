                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Python's logging tools, which allow us to keep track
# of what is happening within our Events Portal and any errors that occur.
import logging

# Pulls in Python's regular expression tools, which allow us
# to find and replace specific patterns of text, such as private guest links.
import re


########################################### Protecting Privcate Links #########################################################
###############################################################################################################################

# Sets up our own logging filter to prevent private guest
# management tokens from being exposed in application logs.
class PrivateLinkFilter(logging.Filter):

    # Runs whenever a log message passes through this filter,
    # allowing us to remove private information before it is logged.
    def filter(self, record):

        # Pulls the complete log message that is about to be written,
        # including any additional information used to format it.
        message = record.getMessage()

        # Searches the log message for guest RSVP management links
        # and replaces their secret tokens with "[private]".
        # This prevents someone from using a token found in the logs
        # to access or manage another person's guest reservation.
        # The RSVP ID and the rest of the URL remain unchanged.
        record.msg = re.sub(r"(/rsvps/guest/[0-9a-f-]+/)[^/\s?]+", r"\1[private]", message)

        # Clears the original formatting arguments since we have
        # already formatted and updated the log message.
        # This prevents Python from trying to format the message again.
        record.args = ()

        # Returns True to allow the updated message to be written
        # to the application logs.
        return True


############################################ Protecting Privcate Pages #########################################################
###############################################################################################################################

# Sets up our own middleware, which allows us to add privacy
# protections to certain pages on our Events Portal.
# Middleware runs between the browser's request and Django's response.
class PrivatePageMiddleware:

    # Runs when Django first sets up our middleware.
    # get_response allows us to pass the request along to Django
    # so it can process it and prepare a response.
    def __init__(self, get_response):

        # Stores get_response so we can use it whenever
        # a request passes through our middleware.
        self.get_response = get_response

    # Runs whenever our middleware receives a request,
    # allowing us to add extra privacy protections to the response.
    def __call__(self, request):

        # Allows Django to process the user's request and prepare
        # the response before we add our own privacy settings.
        response = self.get_response(request)

        # Checks if the requested URL starts with any of these paths.
        # These areas may contain private information such as
        # RSVP details, account information, organizer settings,
        # event management information and reports.
        if request.path.startswith(("/rsvps/", "/accounts/", "/organizer/", "/manage/", "/reports/")):

            # no-store tells browsers and caches not to save a copy
            # of the response for later use.
            # private tells shared caches that the response is
            # intended for an individual user.
            response["Cache-Control"] = "no-store, private"

            # Prevents the browser from sharing the current page's URL
            # with other websites when the user follows a link.
            # Allows the URL to be shared within our own website,
            # which supports Django's CSRF security checks.
            response["Referrer-Policy"] = "same-origin"

            # Tells search engines not to include these pages
            # in their search results (noindex) and not to
            # follow the links found on these pages (nofollow).
            response["X-Robots-Tag"] = "noindex, nofollow"

        # Sends the completed response back to the browser,
        # including the additional privacy settings where applicable.
        return response