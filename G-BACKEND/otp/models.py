# otp/models.py
import uuid, datetime, hashlib, secrets
from django.db import models
from django.utils import timezone
from .signals import otp_verified


class OtpPurpose(models.TextChoices):
    SIGNUP = "signup", "Signup"
    PASSWORD_RESET = "password_reset", "Password Reset"
    TWO_FACTOR = "two_factor", "Two-Factor"


class Channel(models.TextChoices):
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"


class OtpCode(models.Model):
    """
    Stores one-time codes for email/SMS flows.
    `identifier` must already be normalized (email lowercased, phone E.164).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # otp_session_id
    identifier = models.CharField(max_length=255, db_index=True)                # email or +E164
    purpose = models.CharField(max_length=32, choices=OtpPurpose.choices, db_index=True)
    channel = models.CharField(max_length=10, choices=Channel.choices)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    used_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)  # optional payload for sender, etc.

    class Meta:
        indexes = [
            models.Index(fields=["identifier", "purpose"]),
        ]

    @staticmethod
    def _hash(code: str) -> str:
        return hashlib.sha256(code.encode()).hexdigest()

    @classmethod
    def issue(cls, *, identifier: str, purpose: str, channel: str, ttl_minutes: int = 10, metadata=None):
        """
        Invalidates any *active* OTP for the same (identifier, purpose), then creates a fresh code.
        """
        now = timezone.now()
        cls.objects.filter(
            identifier=identifier,
            purpose=purpose,
            used_at__isnull=True,
            expires_at__gt=now,
        ).update(expires_at=now)

        code = f"{secrets.randbelow(10**6):06d}"  # 000000..999999
        rec = cls.objects.create(
            identifier=identifier,
            purpose=purpose,
            channel=channel,
            code_hash=cls._hash(code),
            expires_at=now + datetime.timedelta(minutes=ttl_minutes),
            metadata=metadata or {},
        )
        return rec, code

    def verify(self, code: str) -> tuple[bool, str]:
        """
        Checks the code, increments attempt counter, marks used on success,
        and emits `otp_verified` signal on success.
        Returns: (ok, reason) where reason ∈ {"ok","used","expired","too_many_attempts","invalid"}.
        """
        now = timezone.now()

        if self.used_at:
            return False, "used"
        if now >= self.expires_at:
            return False, "expired"
        if self.attempts >= self.max_attempts:
            return False, "too_many_attempts"

        self.attempts += 1
        ok = (self.code_hash == self._hash(code))
        if ok:
            self.used_at = now
            self.save(update_fields=["attempts", "used_at"])
            # broadcast success
            otp_verified.send(
                sender=OtpCode,
                identifier=self.identifier,
                purpose=self.purpose,
                channel=self.channel,
                session_id=str(self.id),
            )
            return True, "ok"

        self.save(update_fields=["attempts"])
        return False, "invalid"
