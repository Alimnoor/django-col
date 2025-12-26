# accounts/urls.py
from django.urls import path
from .views import (
    RegisterView, VerifyView, SetPasswordView,
    LoginView, RefreshView, LogoutView, MeView,
    ResetStartView, ResetVerifyView, ResetSetPasswordView,
)

urlpatterns = [
    path("signup/", RegisterView.as_view(), name="auth-signup"),
    path("verify/", VerifyView.as_view(), name="auth-verify"),
    path("set-password/", SetPasswordView.as_view(), name="auth-set-password"),

    # reset password
    path("reset/start/", ResetStartView.as_view(), name="reset-start"),
    path("reset/verify/", ResetVerifyView.as_view(), name="reset-verify"),
    path("reset/set-password/", ResetSetPasswordView.as_view(), name="reset-set-password"),

    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
]
