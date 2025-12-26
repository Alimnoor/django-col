from celery import shared_task
import time
from django.core.mail import send_mail

@shared_task
def send_otp_email(email, otp):
    send_mail(
        "Your OTP Code",
        f"Your verification code is {otp}",
        "noreply@guurso.com",
        [email],
        fail_silently=False,
    )
    
@shared_task
def delete_old_file_task(file_path):
    import os
    if file_path and os.path.isfile(file_path):
        os.remove(file_path)
        print(f"Deleted old file: {file_path}")

@shared_task
def test_background_task():
    print("Starting test task...")
    time.sleep(5)
    print("Task done after 5 seconds!")
    return "Completed"
