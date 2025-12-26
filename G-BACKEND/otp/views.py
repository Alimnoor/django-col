# otp/views.py
from datetime import timedelta
from django.utils import timezone
from django.conf import settings

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions

from .serializers import OtpIssueIn, OtpVerifyIn
from .models import OtpCode, Channel
from accounts.utils import normalize_identifier, looks_like_email  # shared utils


def pick_channel(identifier: str, requested: str | None) -> str:
    req = (requested or "").lower()
    if req in (Channel.EMAIL, Channel.SMS):
        return req
    return Channel.EMAIL if looks_like_email(identifier) else Channel.SMS


class OtpIssueView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, req):
        s = OtpIssueIn(data=req.data)
        s.is_valid(raise_exception=True)
        v = s.validated_data

        try:
            ident = normalize_identifier(v["identifier"], default_region="KE")
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        channel = pick_channel(ident, v.get("channel"))
        ttl = v.get("ttl_minutes", 10)

        # Expectation: OtpCode.issue returns (record, raw_code)
        # - record fields used below: id, purpose, channel, identifier, created_at/expires_at
        rec, code = OtpCode.issue(
            identifier=ident,
            purpose=v["purpose"],
            channel=channel,
            ttl_minutes=ttl
        )

        # Determine expires_at consistently
        expires_at = getattr(rec, "expires_at", None)
        if not expires_at:
            created_at = getattr(rec, "created_at", timezone.now())
            expires_at = created_at + timedelta(minutes=ttl)

        # Optional: throttle window before a resend
        resend_after = 60  # seconds; adjust as you like

        # Optional payload for your messenger service — do NOT leak code unless DEBUG
        payload = {
            "identifier": ident,
            "channel": channel,
            "purpose": v["purpose"],
            "template": "otp",
            "variables": {
                "purpose": v["purpose"],
                "ttl_minutes": ttl
            },
            "expires_in_seconds": ttl * 60,
        }
        if settings.DEBUG:
            payload["variables"]["code"] = code  # only in DEBUG

        # Base response (contract)
        resp = {
            "otp_session_id": str(rec.id),
            "expires_at": expires_at.isoformat().replace("+00:00", "Z"),
            "resend_after": resend_after,
        }

        # For local/dev convenience: include the actual code only in DEBUG
        if settings.DEBUG:
            resp["code"] = code

        # If you still want to expose payload for a downstream messenger, include it
        resp["payload"] = payload

        return Response(resp, status=status.HTTP_201_CREATED)


class OtpVerifyView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, req):
        s = OtpVerifyIn(data=req.data)
        s.is_valid(raise_exception=True)
        v = s.validated_data

        # Normalize identifier consistently
        try:
            ident = normalize_identifier(v["identifier"], default_region="KE")
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Fetch the session
        try:
            rec = OtpCode.objects.get(id=v["session_id"])
        except OtpCode.DoesNotExist:
            return Response({"verified": False, "error": "invalid_session"}, status=status.HTTP_400_BAD_REQUEST)

        # Hard checks: identifier + purpose must match issuance
        if getattr(rec, "identifier", None) != ident:
            return Response({"verified": False, "error": "identifier_mismatch"}, status=status.HTTP_400_BAD_REQUEST)

        if getattr(rec, "purpose", None) != v["purpose"]:
            return Response({"verified": False, "error": "purpose_mismatch"}, status=status.HTTP_400_BAD_REQUEST)

        # Expiry check if your model doesn’t do it internally
        expires_at = getattr(rec, "expires_at", None)
        if expires_at and timezone.now() > expires_at:
            return Response({"verified": False, "error": "expired"}, status=status.HTTP_410_GONE)

        # Verify the code (assumes rec.verify handles hashing, attempts, and consumes on success)
        ok, reason = rec.verify(v["code"])
        if not ok:
            code = (
                status.HTTP_410_GONE if reason == "expired" else
                status.HTTP_429_TOO_MANY_REQUESTS if reason == "too_many_attempts" else
                status.HTTP_400_BAD_REQUEST
            )
            return Response({"verified": False, "error": reason}, status=code)

        # Success: (optionally) mark consumed, set verified_at if your model supports it
        verified_at = getattr(rec, "verified_at", timezone.now())

        return Response({
            "verified": True,
            "verified_at": verified_at.isoformat().replace("+00:00", "Z"),
            "otp_session_id": str(rec.id),
            "purpose": rec.purpose,
            "channel": rec.channel,
            # helpful but safe hint for UI:
            "identifier_hint": (rec.identifier[:2] + "****") if getattr(rec, "identifier", None) else None,
        }, status=status.HTTP_200_OK)
