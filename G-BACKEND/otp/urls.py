# otp/urls.py
from django.urls import path
from .views import OtpIssueView, OtpVerifyView

urlpatterns = [
    path("issue/",  OtpIssueView.as_view(), name="otp-issue"),
    path("verify/", OtpVerifyView.as_view(), name="otp-verify"),
]
