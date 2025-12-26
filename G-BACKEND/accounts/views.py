# accounts/api_views.py
import datetime
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework_simplejwt.settings import api_settings as sj_settings

from .serializers import (
    RegisterStartSerializer,
    RegisterVerifySerializer,
    SetPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    ResetStartSerializer, ResetVerifySerializer, ResetSetPasswordSerializer
)

# optional fallback imports (for SimpleJWT builds without token.blacklist())
try:
    from rest_framework_simplejwt.token_blacklist.models import (
        BlacklistedToken,
        OutstandingToken,
    )
    BLACKLIST_MODELS_AVAILABLE = True
except Exception:
    BLACKLIST_MODELS_AVAILABLE = False

User = get_user_model()


def user_payload(u: User) -> dict:
    return {
        "id": str(u.id),
        "email": u.email,
        "phone": u.phone,
        "is_verified": u.is_verified,
        "is_staff": u.is_staff,
        "is_superuser": u.is_superuser,
        "date_joined": u.date_joined,
    }


def _set_refresh_cookie(response: Response, refresh_str: str, max_age: int = 7 * 24 * 3600):
    response.set_cookie(
        key="refresh",
        value=refresh_str,
        httponly=True,
        # secure=   not settings.DEBUG,  # True in production
        secure=True,
        samesite="none",             # use "None" (+ secure) if cross-site
        max_age=max_age,
        path="/api/auth/",

    )


def _clear_refresh_cookie(response: Response):
    response.delete_cookie("refresh", path="/api/auth/")
    response.delete_cookie("refresh_token", path="/api/auth/")  # legacy key if ever used


def _blacklist_refresh_token(rt: RefreshToken) -> int:
    """
    Try built-in .blacklist(); if not available, fall back to models.
    Returns 1 if we created a blacklist entry, else 0.
    """
    try:
        rt.blacklist()  # preferred path on most SimpleJWT versions
        return 1
    except AttributeError:
        if not BLACKLIST_MODELS_AVAILABLE:
            # tell caller to enable blacklist app
            raise RuntimeError("Token blacklisting not enabled. Add 'rest_framework_simplejwt.token_blacklist' to INSTALLED_APPS and migrate.")
        jti = rt.get(sj_settings.JTI_CLAIM)
        user_id = rt.get("user_id")
        exp_dt = datetime.datetime.fromtimestamp(int(rt.get("exp")), tz=timezone.utc)
        out, _ = OutstandingToken.objects.get_or_create(
            jti=jti,
            defaults={
                "user_id": user_id,
                "token": str(rt),
                "created_at": timezone.now(),
                "expires_at": exp_dt,
            },
        )
        _, created = BlacklistedToken.objects.get_or_create(token=out)
        return 1 if created else 0


# ---------------------------
# AUTH VIEWS
# ---------------------------

class RegisterView(APIView):
    """
    POST { email } or { phone }
    Returns: { detail, otp_session_id }
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = RegisterStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        payload = s.save()  # serializer triggers OTP via your OTP app adapter
        # Neutral response (prevents enumeration)
        return Response(payload, status=status.HTTP_201_CREATED)


class VerifyView(APIView):
    """
    POST { otp_session_id, code }
    Returns: { uid, token } (token expires per PASSWORD_RESET_TIMEOUT)
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = RegisterVerifySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        payload = s.save()
        return Response(payload, status=status.HTTP_200_OK)


class SetPasswordView(APIView):
    """
    POST { uid, token, password }
    Returns: 204 on success
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = SetPasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

# ---------------------------
# Reset password (identifier → verify → set new password)
# ---------------------------
# accounts/views_reset.py



class ResetStartView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        s = ResetStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return Response(s.save(), status=status.HTTP_201_CREATED)

class ResetVerifyView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        s = ResetVerifySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return Response(s.save(), status=status.HTTP_200_OK)

class ResetSetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        s = ResetSetPasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save()
        return Response({"ok": True}, status=status.HTTP_200_OK)






class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = s.validated_data["user"]

        # Belt & suspenders: block unless verified AND has a usable password
        if (not user.is_verified and not user.is_superuser) or (not user.has_usable_password() and not user.is_superuser):
            return Response({"detail": "Please verify and set your password first."}, status=403)

        refresh = RefreshToken.for_user(user)

        # return only ACCESS in JSON; REFRESH goes into HttpOnly cookie
        resp = Response(
            {"access": str(refresh.access_token)},
            status=200,
        )
        _set_refresh_cookie(resp, str(refresh))
        return resp


class RefreshView(APIView):
    """
    Mints a new access token. If ROTATE_REFRESH_TOKENS=True, also rotates the refresh
    token (blacklists the old one) and sets a new cookie.
    """
    permission_classes = [permissions.AllowAny]  # if you enforce CSRF, adjust accordingly

    def post(self, request):
        refresh_str = request.COOKIES.get("refresh") or request.data.get("refresh")
        if not refresh_str:
            return Response({"detail": "Refresh token missing."}, status=400)

        try:
            old_refresh = RefreshToken(refresh_str)  # validates signature/expiry/blacklist
        except (InvalidToken, TokenError):
            return Response({"detail": "Invalid or expired refresh token."}, status=401)

        new_access = str(old_refresh.access_token)

        # rotate if enabled
        if settings.SIMPLE_JWT.get("ROTATE_REFRESH_TOKENS", False):
            try:
                _blacklist_refresh_token(old_refresh)
            except RuntimeError as e:
                return Response({"detail": str(e)}, status=500)

            # issue a brand-new refresh for this user
            try:
                user = User.objects.get(id=old_refresh["user_id"])
            except User.DoesNotExist:
                return Response({"detail": "User not found for token."}, status=401)

            new_refresh = RefreshToken.for_user(user)
            resp = Response({"access": new_access}, status=200)
            _set_refresh_cookie(resp, str(new_refresh))
            return resp

        # not rotating: keep same cookie, just return access
        return Response({"access": new_access}, status=200)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # accept refresh from body or cookie
        refresh_str = request.data.get("refresh") or request.COOKIES.get("refresh") or request.COOKIES.get("refresh_token")
        if not refresh_str:
            return Response({"detail": "Refresh token missing."}, status=400)

        try:
            token = RefreshToken(refresh_str)
        except (InvalidToken, TokenError):
            return Response({"detail": "Invalid refresh token."}, status=400)

        try:
            revoked = _blacklist_refresh_token(token)
        except RuntimeError as e:
            return Response({"detail": str(e)}, status=500)

        resp = Response({"detail": "Logged out", "revoked": revoked}, status=200)
        _clear_refresh_cookie(resp)
        return resp


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"user": user_payload(request.user)})
