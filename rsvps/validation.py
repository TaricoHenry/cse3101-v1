"""Contact normalizers shared by the account and RSVP forms."""
import re
from django.core.exceptions import ValidationError


def normalize_phone(value):
    # Remove common visual separators but require the international + prefix.
    number = re.sub(r"[\s().-]", "", value.strip())
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
        raise ValidationError("Use an international number with its country code, such as +5926001234.")
    return number
