# accounts/receivers.py
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from accounts.utils import normalize_identifier, looks_like_email
from otp.signals import otp_verified
from otp.models import OtpPurpose

@receiver(otp_verified)
def mark_user_verified_on_signup(sender, identifier, purpose, channel, session_id, **kwargs):
    """
    On successful OTP for SIGNUP, set User.is_verified=True for the matching identifier.
    """
    if purpose != OtpPurpose.SIGNUP:
        return

    ident = normalize_identifier(identifier, default_region="KE")
    User = get_user_model()
    if looks_like_email(ident):
        User.objects.filter(email=ident, is_verified=False).update(is_verified=True)
    else:
        User.objects.filter(phone=ident, is_verified=False).update(is_verified=True)
