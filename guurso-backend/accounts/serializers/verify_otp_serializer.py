from rest_framework import serializers
from accounts.models import User
from accounts.tasks import verify_otp
from accounts.service.utils import normalize_identifier, looks_like_email
from django.db import models

class VerifyOTPSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254, write_only=True)
    otp = serializers.CharField(max_length=10, write_only=True)
    purpose = serializers.CharField(default="signup")

    def validate(self, attrs):
        identifier = attrs['identifier']
        otp = attrs['otp']
        purpose = attrs['purpose']

        try:
            # Verify OTP using Celery task
            task_result = verify_otp.delay(identifier, otp, purpose)
            result = task_result.get(timeout=10)  # Wait for result
            
            if not result['valid']:
                raise serializers.ValidationError(result['message'])
                
            # OTP is valid, get or create user
            user = User.objects.filter(
                models.Q(email__iexact=identifier) | 
                models.Q(phone=identifier)
            ).first()
            
            if not user:
                raise serializers.ValidationError("User not found")
                
            # Activate user
            user.is_verified = True
            user.is_active = True
            user.save(update_fields=["is_verified", "is_active"])
            
            attrs['user'] = user
            attrs['verification_result'] = result
            
        except Exception as e:
            raise serializers.ValidationError(f"OTP verification failed: {str(e)}")
        
        return attrs

    def save(self):
        user = self.validated_data['user']
        
        # Prepare user data for response (exclude sensitive fields)
        user_data = {
            "id": user.id,
            "identifier": user.email or user.phone,
            "is_verified": user.is_verified,
            "date_joined": user.date_joined
        }
        
        return {
            "message": "Account verified successfully",
            "user_data": user_data
        }
