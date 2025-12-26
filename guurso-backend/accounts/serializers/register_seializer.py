from rest_framework import serializers
from django.core.cache import cache
from django.db import models
import logging

from accounts.tasks import generate_and_store_otp
from accounts.models import User
from accounts.service.utils import normalize_identifier, looks_like_email

logger = logging.getLogger(__name__)


class RegisterSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254, write_only=True)
    channel = serializers.ChoiceField(
        choices=["email", "sms"],
        required=False,
        allow_null=True
    )

    def validate_identifier(self, value):
        """
        Validate identifier format and prevent abuse
        """
        value = value.strip()

        # Rate limiting
        self._check_rate_limit(value)

        # Validate and normalize format
        return self._normalize_identifier(value)

    def _check_rate_limit(self, value):
        """Helper method for rate limiting"""
        cache_key = f"register_attempt:{value}"
        attempts = cache.get(cache_key, 0)
        if attempts >= 3:
            raise serializers.ValidationError(
                "Too many registration attempts. Please try again later."
            )
        cache.set(cache_key, attempts + 1, 300)  # 5 minutes

    def _normalize_identifier(self, value):
        """Helper method for normalization"""
        try:
            return normalize_identifier(value, default_region="KE")
        except Exception as e:
            raise serializers.ValidationError(str(e))

    def create(self, validated_data):
        ident = validated_data["identifier"]  # Already normalized from validate_identifier
        channel = validated_data.get("channel")

        # Auto-detect channel if not provided
        final_channel = channel or ("email" if looks_like_email(ident) else "sms")

        # Find or create user efficiently
        user = User.objects.filter(
            models.Q(email__iexact=ident) |
            models.Q(phone=ident)
        ).first()

        if not user:
            # Create user based on identifier type
            user_data = {
                "email": ident if final_channel == "email" else None,
                "phone": ident if final_channel == "sms" else None
            }
            user = User.objects.create_user(**user_data)

        # Update user verification status - FIXED: removed updated_at
        user.is_verified = False
        user.set_unusable_password()
        user.save(update_fields=["is_verified", "password"])

        # Fire Celery task with proper error handling
        try:
            generate_and_store_otp.delay(
                identifier=ident,
                purpose="signup",
                channel=final_channel
            )
        except Exception as e:
            logger.error(f"Failed to queue OTP task for {ident}: {e}")

        return {
            "identifier": ident,
            "channel": final_channel,
            "message": "OTP is being sent to your email or phone"
        }

    def to_representation(self, instance):
        """
        Control what data is returned in response
        """
        return {
            "identifier": instance["identifier"],
            "channel": instance["channel"],
            "message": instance["message"]
        }