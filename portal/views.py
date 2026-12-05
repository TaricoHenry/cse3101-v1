                                           #####################
                                           ### Tahrea_Garnett ##
                                           #####################



########################################### Import Statements #########################################################
#######################################################################################################################


# Pulls in Django's render function, which allows us to display
# HTML pages along with the appropriate HTTP status code.
from django.shortcuts import render

##########################################################################################################################
##########################################################################################################################


# Handles situations where Django cannot verify the security
# token attached to a submitted form.
# CSRF stands for Cross-Site Request Forgery.
# request contains the information sent by the user's browser.
# reason contains Django's explanation of why the security check failed.
def csrf_failure(request, reason=""):

    # Displays our custom csrf_failure.html error page instead of
    # showing Django's internal security details to the user.
    # We do not pass the reason to the HTML page to avoid
    # exposing potentially sensitive information.
    # HTTP status 403 means that the request was understood
    # by the server but was not allowed to continue.
    return render(request, "csrf_failure.html", status=403)