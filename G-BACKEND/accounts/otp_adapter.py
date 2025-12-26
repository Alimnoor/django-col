# accounts/otp_adapter.py
import requests
from django.conf import settings
from accounts.utils import normalize_identifier

OTP_BASE = settings.OTP_BASE_URL.rstrip("/")

class OtpInvalidCode(Exception): ...
class OtpExpired(Exception): ...
class OtpTooManyAttempts(Exception): ...
class OtpSessionError(Exception): ...

# Make sure this matches your OTP app (you said it uses "signup")
PURPOSE_REGISTER = "signup"
PURPOSE_PASSWORD_RESET = "password_reset"

def issue_signup_otp(identifier: str, channel: str | None = None) -> dict:
    ident = normalize_identifier(identifier, default_region="KE")
    payload = {"identifier": ident, "purpose": PURPOSE_REGISTER, "channel": channel}
    r = requests.post(f"{OTP_BASE}/issue/", json=payload, timeout=6)
    r.raise_for_status()
    data = r.json()

    return {
        "otp_session_id": data.get("otp_session_id") or data.get("session_id"),
        "expires_at": data.get("expires_at"),
        "resend_after": data.get("resend_after", 60),
        "dev_code": data.get("code") if settings.DEBUG else None,
    }

def verify_signup_otp(session_id: str, identifier: str, code: str) -> dict:
    ident = normalize_identifier(identifier, default_region="KE")
    payload = {
        "session_id": session_id,
        "identifier": ident,
        "purpose": PURPOSE_REGISTER,
        "code": code,
    }
    r = requests.post(f"{OTP_BASE}/verify/", json=payload, timeout=6)
    if r.status_code == 410:
        raise OtpExpired("expired")
    if r.status_code == 429:
        raise OtpTooManyAttempts("too_many_attempts")
    if r.status_code == 400:
        try:
            body = r.json()
        except Exception:
            body = {}
        detail = body.get("error") or body.get("detail") or "invalid"
        if "session" in str(detail):
            raise OtpSessionError(detail)
        raise OtpInvalidCode(detail)
    r.raise_for_status()
    data = r.json()
    if not data.get("verified"):
        raise OtpInvalidCode("invalid_code")

    # 🔁 include purpose so your serializer check passes
    return {
        "verified": True,
        "otp_session_id": data.get("otp_session_id") or session_id,
        "identifier": ident,
        "purpose": data.get("purpose") or PURPOSE_REGISTER,
        "channel": data.get("channel"),
        "verified_at": data.get("verified_at"),
    }
