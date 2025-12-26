from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from .models import OTPRecord
import redis
from .service.otp_email import send_otp_email, send_otp_sms

# Redis connection
redis_client = redis.StrictRedis.from_url(
    getattr(settings, 'REDIS_CACHE_URL', settings.CELERY_BROKER_URL),
    decode_responses=True
)

@shared_task(bind=True, max_retries=3)
def generate_and_store_otp(self, identifier, purpose='signup', channel=None):
    """
    Generate OTP and store in both Redis and Database
    """
    try:
        # Generate OTP
        otp = OTPRecord.generate_otp(settings.OTP_LENGTH)
        expiry_minutes = settings.OTP_EXPIRY_MINUTES
        
        # Store in Redis
        redis_key = f"otp:{identifier}:{purpose}"
        redis_client.setex(redis_key, timedelta(minutes=expiry_minutes), otp)
        
        # Store in Database
        OTPRecord.objects.create(
            identifier=identifier,
            otp=otp,
            expires_at=timezone.now() + timedelta(minutes=expiry_minutes),
            purpose=purpose
        )
        
        # Send via appropriate channel
        if channel == "email":
            send_otp_email(identifier, otp)
        elif channel == "sms":
            send_otp_sms(identifier, otp)
        else:
            # Auto-detect based on identifier
            if "@" in identifier:
                send_otp_email(identifier, otp)
            else:
                send_otp_sms(identifier, otp)
        
        return {
            'identifier': identifier,
            'channel': channel,
            'purpose': purpose,
            'status': 'sent'
        }
        
    except Exception as exc:
        # Retry the task
        raise self.retry(exc=exc, countdown=60)

@shared_task(bind=True, max_retries=2)
def verify_otp(self, identifier, otp, purpose='signup'):
    """
    Verify OTP from Redis first, then fallback to database
    """
    try:
        redis_key = f"otp:{identifier}:{purpose}"
        
        # Check Redis first (fast)
        stored_otp = redis_client.get(redis_key)
        
        if stored_otp and stored_otp == otp:
            # OTP is valid, delete from Redis and mark as used in DB
            redis_client.delete(redis_key)
            
            # Mark as used in database
            otp_record = OTPRecord.objects.filter(
                identifier=identifier,
                otp=otp,
                purpose=purpose,
                is_used=False
            ).first()
            
            if otp_record:
                otp_record.is_used = True
                otp_record.save()
            
            return {
                'valid': True, 
                'message': 'OTP verified successfully',
                'identifier': identifier
            }
        
        # If not in Redis, check database (for edge cases)
        otp_record = OTPRecord.objects.filter(
            identifier=identifier,
            otp=otp,
            purpose=purpose,
            is_used=False,
            expires_at__gt=timezone.now()
        ).first()
        
        if otp_record:
            # Mark as used
            otp_record.is_used = True
            otp_record.save()
            return {
                'valid': True, 
                'message': 'OTP verified successfully',
                'identifier': identifier
            }
        
        return {
            'valid': False, 
            'message': 'Invalid or expired OTP'
        }
        
    except Exception as exc:
        # Retry on temporary failures
        raise self.retry(exc=exc, countdown=30)

@shared_task
def cleanup_expired_otps():
    """
    Clean up expired OTPs from database (run periodically)
    """
    expired_count = OTPRecord.objects.filter(
        expires_at__lt=timezone.now()
    ).delete()
    
    return f"Cleaned up {expired_count[0]} expired OTPs"

@shared_task
def test_task():
    return "Test task executed successfully"