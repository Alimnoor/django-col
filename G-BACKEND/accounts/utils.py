# accounts/utils.py
from __future__ import annotations
import re
from typing import Optional
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
import phonenumbers

_email_validator = EmailValidator()

PHONE_CLEAN_RE = re.compile(r"[^\d+]")  # keep digits and leading '+'

def normalize_email(value: Optional[str]) -> Optional[str]:
    """
    Lowercases and validates an email. Returns None for falsy inputs.
    Raises ValidationError if invalid.
    """
    if not value:
        return None
    v = value.strip().lower()
    _email_validator(v)  # raises ValidationError on bad format
    return v

def normalize_phone_e164(value: Optional[str], *, default_region: str = "KE") -> Optional[str]:
    """
    Normalize to strict E.164 (+2547XXXX...). Accepts local formats like 07xx…
    Raises ValidationError on failure.
    """
    if not value:
        return None

    raw = PHONE_CLEAN_RE.sub("", value.strip())

    # If it’s all digits and doesn’t start with +, try parsing as local (default_region)
    try:
        if raw.startswith("+"):
            num = phonenumbers.parse(raw, None)
        else:
            num = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException as e:
        raise ValidationError(f"Enter a valid phone number: {e}")

    if not phonenumbers.is_valid_number(num):
        raise ValidationError("Enter a valid phone number.")

    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)  # "+2547..."
    
def looks_like_email(identifier: str) -> bool:
    return "@" in (identifier or "")

def normalize_identifier(identifier: str, *, default_region: str = "KE") -> str:
    """
    Detects email vs phone and normalizes appropriately.
    """
    ident = (identifier or "").strip()
    if looks_like_email(ident):
        return normalize_email(ident)
    return normalize_phone_e164(ident, default_region=default_region)
