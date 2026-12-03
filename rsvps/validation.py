"""Contact normalizers shared by the account and RSVP forms."""
# Match the phone or private-link text patterns used below.
import re
# Raise readable validation or permission errors through Django.
from django.core.exceptions import ValidationError


# Remove visual separators and require an international + country-code number.
def normalize_phone(value):
    # Remove common visual separators but require the international + prefix.
    number = re.sub(r"[\s().-]", "", value.strip())
    # Require a + prefix followed by 8 to 15 digits, with a nonzero first digit.
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
        # Stop the invalid operation and report this specific explanation to its caller.
        raise ValidationError("Use an international number with its country code, such as +5926001234.")
    # Return the validated international number in its normalized form.
    return number
