from django.conf import settings
from django.core.mail import send_mail

def send_otp_email(email, otp):
    """
    Send OTP via email (implement with your email service)
    """
 
    subject = f"Your Verification Code: {otp}"
    message = f"Your OTP code is {otp}. It will expire in {settings.OTP_EXPIRY_MINUTES} minutes."
    
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )

def send_otp_sms(phone, otp):
    """
    Send OTP via SMS (implement with your SMS provider)
    """
    # Implementation depends on your SMS provider
    # Example with Twilio:
    # from twilio.rest import Client
    # client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    # client.messages.create(
    #     body=f"Your OTP code is {otp}",
    #     from_=settings.TWILIO_PHONE_NUMBER,
    #     to=phone
    # )
    print(f"SMS OTP for {phone}: {otp}")  # Remove in production