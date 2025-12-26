# accounts/auth_backend.py
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q
from accounts.utils import normalize_identifier

User = get_user_model()

class EmailOrPhoneBackend(ModelBackend):
    """
    Authenticate with either email or phone.
    - Email lookup is case-insensitive.
    - Phone is normalized to E.164 using the same logic as the rest of the app.
    - Respects user_can_authenticate (is_active, etc.).
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        # Normalize to the exact canonical form used everywhere else
        try:
            ident = normalize_identifier(username, default_region="KE")
        except Exception:
            # Bad email/phone format
            return None

        # Look up by normalized identifier
        if "@" in ident:
            # email path: case-insensitive match
            user = User.objects.filter(email__iexact=ident).first()
        else:
            # phone path: already canonical E.164; simple equality
            user = User.objects.filter(phone=ident).first()

        if not user:
            return None

        # Password + active checks
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
