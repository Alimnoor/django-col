# accounts/models.py
import uuid
from django.db import models
from django.db.models import Q, F
from django.db.models.functions import Lower
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

# NEW: use the same normalizer as utils
from accounts.utils import normalize_phone_e164

# ----------------------------
# Manager
# ----------------------------
class UserManager(BaseUserManager):
    use_in_migrations = True

    def _normalize_email(self, email: str | None) -> str | None:
        if not email:
            return None
        email = self.normalize_email(email).strip()
        return email.lower()

    def create_user(self, email=None, phone=None, password=None, **extra_fields):
        email = self._normalize_email(email)
        # 🔁 store phone in E.164 (or None)
        phone = normalize_phone_e164(phone) if phone else None

        if not email and not phone:
            raise ValueError("Either email or phone must be provided.")

        user = self.model(email=email, phone=phone, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        if "is_active" not in extra_fields:
            user.is_active = True
        if "is_verified" not in extra_fields:
            user.is_verified = False

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Superusers must have an email address.")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_verified", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            email=email,
            phone=extra_fields.get("phone"),
            password=password,
            **extra_fields,
        )

# ----------------------------
# Model
# ----------------------------
class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # keep nullable; enforce CI-unique email via constraint
    email = models.EmailField("email address", max_length=70, unique=True, null=True, blank=True)
    phone = models.CharField("phone number", max_length=20, unique=True, null=True, blank=True)  # max 20 for E.164
    auth_provider = models.CharField(max_length=30, default="local")

    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "auth_user_custom"
        constraints = [
            models.CheckConstraint(
                name="user_email_or_phone_required",
                check=Q(email__isnull=False) | Q(phone__isnull=False),
            ),
            models.UniqueConstraint(
                Lower("email"),
                name="user_email_ci_unique",
                condition=Q(email__isnull=False),
            ),
        ]
        indexes = [
            models.Index(Lower("email"), name="user_email_ci_idx"),
            models.Index(F("phone"), name="user_phone_idx"),
        ]

    def clean(self):
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone:
            # 🔁 persist as E.164
            self.phone = normalize_phone_e164(self.phone)

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def is_password_set(self) -> bool:
        return self.has_usable_password()

    @property
    def is_registration_complete(self) -> bool:
        return bool(self.is_verified and self.has_usable_password())

    def __str__(self):
        return self.email or self.phone or str(self.id)
