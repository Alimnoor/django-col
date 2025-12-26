from django.db import models
from django.utils import timezone
import secrets
import string

class OTPRecord(models.Model):
    identifier = models.CharField(max_length=255, db_index=True)  # email or phone
    otp = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    purpose = models.CharField(max_length=50)  # login, reset_password, etc.
    
    class Meta:
        db_table = 'account_otp_record'
        indexes = [
            models.Index(fields=['identifier', 'purpose']),
        ]
    
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        return not self.is_used and not self.is_expired()
    
    @classmethod
    def generate_otp(cls, length=6):
        return ''.join(secrets.choice(string.digits) for _ in range(length))