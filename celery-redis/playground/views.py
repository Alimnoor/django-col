from django.shortcuts import render
from .tasks import send_otp_email
def index(request):
    
    send_otp_email.delay('kickfintech@gmail.com', '123456')
    return render(request, 'home/index.html')
