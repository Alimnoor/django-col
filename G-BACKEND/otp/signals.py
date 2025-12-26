# otp/signals.py
from django.dispatch import Signal

# kwargs: identifier, purpose, channel, session_id
otp_verified = Signal()
