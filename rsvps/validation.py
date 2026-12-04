# Zakariya Bacchus
# Summary: Shared phone number validator/normalizer used across account profile and RSVP forms.
# Note: Strips spaces, parentheses, dots, and hyphens, then enforces E.164 format (+ followed by 8 to 15 digits).
"""Contact normalizers shared by the account and RSVP forms."""
import re
from django.core.exceptions import ValidationError


# Clean visual formatting characters from a phone input and check that it's a valid international number
def clean_phone_num(value):
    # Remove spaces, brackets, dots, and dashes so inputs like "+592 (600)-1234" normalize cleanly
    number = re.sub(r"[\s().-]", "", value.strip())
    # Must start with +, a non-zero country code digit, and 8-15 total digits
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
        raise ValidationError("Use an international number with its country code, such as +5926001234.")
    return number
