from django.urls import path
from accounts.views import RegisterView, VerifyOTPView, ResendOTPView, test_cleanup_expired_otps

app_name = 'accounts'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),
    path('resend-otp/', ResendOTPView.as_view(), name='resend-otp'),
    path('test-cleanup-otps/', test_cleanup_expired_otps, name='test-cleanup-otps'),
]