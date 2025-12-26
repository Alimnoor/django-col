from rest_framework import serializers
from accounts.models import User
from accounts.tasks import generate_and_store_otp
from accounts.service.utils import normalize_identifier, looks_like_email
from django.db import models


class ResendOTPSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254, write_only=True)
    purpose = serializers.CharField(default="signup")

    def validate_identifier(self, value):
        try:
            return normalize_identifier(value, default_region="KE")
        except Exception as e:
            raise serializers.ValidationError(str(e))

    def save(self):
        identifier = self.validated_data['identifier']
        purpose = self.validated_data['purpose']
        
        # Auto-detect channel
        channel = "email" if looks_like_email(identifier) else "sms"
        
        # Check if user exists
        user_exists = User.objects.filter(
            models.Q(email__iexact=identifier) | 
            models.Q(phone=identifier)
        ).exists()
        
        if not user_exists:
            raise serializers.ValidationError("User not found")
        
        # Resend OTP
        try:
            generate_and_store_otp.delay(
                identifier=identifier, 
                purpose=purpose,
                channel=channel
            )
        except Exception as e:
            raise serializers.ValidationError(f"Failed to send OTP: {str(e)}")
        
        return {
            "identifier": identifier,
            "channel": channel,
            "message": "OTP has been resent successfully"
        }