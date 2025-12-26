from django.contrib.auth import get_user_model, authenticate
from rest_framework import serializers
from django.conf import settings

from accounts.utils import (
    normalize_identifier, normalize_email, normalize_phone_e164
)
from accounts.otp_adapter import (
    verify_signup_otp, issue_signup_otp,
    OtpInvalidCode, OtpExpired, OtpTooManyAttempts, PURPOSE_REGISTER,
)
from accounts.tokens import make_set_password_token, parse_set_password_token, make_reset_password_token, parse_reset_password_token

User = get_user_model()


# =============================
# REGISTRATION (identifier → verify → set password)
# =============================

class RegisterStartSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    channel = serializers.ChoiceField(choices=["email", "sms"], required=False, allow_null=True)

    def create(self, validated):
        ident_raw = validated["identifier"]
        channel = validated.get("channel")

        # Normalize once (email lowercased, phone E.164)
        ident = normalize_identifier(ident_raw, default_region="KE")

        # Upsert-or-prepare user shell (no password yet)
        user = User.objects.filter(email__iexact=ident).first() \
            or User.objects.filter(phone=ident).first()

        if not user:
            # Guess if email or phone based on formatting
            email = ident if "@" in ident else None
            phone = None if email else ident
            user = User.objects.create_user(email=email, phone=phone)
        # Ensure verification will be required & no password yet
        user.is_verified = False
        user.set_unusable_password()
        user.save(update_fields=["is_verified", "password"])

        # Issue OTP (stand-alone OTP app)
        sess = issue_signup_otp(identifier=ident, channel=channel)

        resp = {
            "otp_session_id": sess["otp_session_id"],
            "expires_at": sess.get("expires_at"),
            "resend_after": sess.get("resend_after", 60),
            "purpose": PURPOSE_REGISTER,
        }
        if settings.DEBUG and sess.get("dev_code"):
            resp["dev_code"] = sess["dev_code"]
        return resp



class RegisterVerifySerializer(serializers.Serializer):
    otp_session_id = serializers.CharField()
    identifier = serializers.CharField(max_length=254)
    code = serializers.CharField(max_length=10)

    def create(self, validated):
        session_id = validated["otp_session_id"]
        identifier = validated["identifier"]
        code = validated["code"]

        try:
            result = verify_signup_otp(session_id=session_id, identifier=identifier, code=code)
        except OtpExpired:
            raise serializers.ValidationError({"code": "Code expired. Request a new one."})
        except OtpTooManyAttempts:
            raise serializers.ValidationError({"code": "Too many attempts. Try later."})
        except OtpInvalidCode:
            raise serializers.ValidationError({"code": "Invalid code."})

        # ✅ adapter now returns purpose
        if result.get("purpose") != PURPOSE_REGISTER:
            raise serializers.ValidationError("OTP purpose mismatch.")

        ident = normalize_identifier(identifier, default_region="KE")

        user = (User.objects.filter(email__iexact=ident).first()
                or User.objects.filter(phone=ident).first())
        if not user:
            email = ident if "@" in ident else None
            phone = None if email else ident
            user = User.objects.create_user(email=email, phone=phone)

        user.is_verified = True
        user.set_unusable_password()
        user.save(update_fields=["is_verified", "password"])

        token, ttl = make_set_password_token(identifier=ident)
        return {"set_password_token": token, "ttl_seconds": ttl}

class SetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def create(self, validated):
        claims = parse_set_password_token(validated["token"])
        if not claims:
            raise serializers.ValidationError("Link invalid or expired. Please verify again.")

        ident = normalize_identifier(claims["identifier"], default_region="KE")
        user = (User.objects.filter(email__iexact=ident).first()
                or User.objects.filter(phone=ident).first())
        if not user:
            email = ident if "@" in ident else None
            phone = None if email else ident
            user = User.objects.create_user(email=email, phone=phone, is_verified=True)

        user.set_password(validated["password"])
        user.is_verified = True
        user.save(update_fields=["password", "is_verified"])
        return {}

# ---------------------------
# RESET PASSWORD (identifier → verify → set new password)
# ---------------------------

class ResetStartSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)

    def create(self, v):
        ident = normalize_identifier(v["identifier"], default_region="KE")
        # Don’t reveal user existence. No need to create a user shell here.
        sess = issue_signup_otp(identifier=ident, channel=None)  # OTP service will auto-pick channel
        return {
            "otp_session_id": sess["otp_session_id"],
            "expires_at": sess.get("expires_at"),
            "resend_after": sess.get("resend_after", 60),
            **({"dev_code": sess["dev_code"]} if settings.DEBUG and sess.get("dev_code") else {})
        }

class ResetVerifySerializer(serializers.Serializer):
    otp_session_id = serializers.CharField()
    identifier = serializers.CharField(max_length=254)
    code = serializers.CharField(max_length=10)

    def create(self, v):
        try:
            # Reuse verify function but pass reset purpose via adapter (see note below)
            res = verify_signup_otp(  # you can make a sibling verify_reset_otp for clarity
                session_id=v["otp_session_id"], identifier=v["identifier"], code=v["code"]
            )
        except OtpExpired:
            raise serializers.ValidationError({"code": "Code expired. Request a new one."})
        except OtpTooManyAttempts:
            raise serializers.ValidationError({"code": "Too many attempts. Try later."})
        except OtpInvalidCode:
            raise serializers.ValidationError({"code": "Invalid code."})

        ident = normalize_identifier(v["identifier"], default_region="KE")
        token, ttl = make_reset_password_token(identifier=ident)
        return {"reset_password_token": token, "ttl_seconds": ttl}

class ResetSetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def create(self, v):
        claims = parse_reset_password_token(v["token"])
        if not claims:
            raise serializers.ValidationError("Link invalid or expired. Please start again.")
        ident = normalize_identifier(claims["identifier"], default_region="KE")
        user = (User.objects.filter(email__iexact=ident).first()
                or User.objects.filter(phone=ident).first())
        # Don’t create a new user during reset:
        if not user:
            # Neutral response, but do nothing
            return {}
        user.set_password(v["password"])
        user.is_verified = True  # you may decide to set verified if email/phone is known
        user.save(update_fields=["password", "is_verified"])
        # Optional: revoke all refresh tokens for this user (force sign-out everywhere)
        # (Implement via SimpleJWT blacklist models)
        return {}


# ---------------------------
# LOGIN (unchanged behavior: block until verified & password set)
# ---------------------------
class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        ident = normalize_identifier(attrs["identifier"], default_region="KE")
        user = authenticate(username=ident, password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Invalid credentials.")
        if not user.is_verified and not user.is_superuser:
            raise serializers.ValidationError("Account not verified.")
        if not user.has_usable_password() and not user.is_superuser:
            raise serializers.ValidationError("Please set your password to continue.")
        if not user.is_active:
            raise serializers.ValidationError("User account is disabled.")
        attrs["user"] = user
        return attrs


# ---------------------------
# LOGOUT (unchanged)
# ---------------------------
class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
