from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from accounts.serializers import VerifyOTPSerializer
from accounts.tasks import verify_otp

@method_decorator(csrf_exempt, name='dispatch')
class VerifyOTPView(APIView):
    """
    Verify OTP and activate user account
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        
        if serializer.is_valid():
            result = serializer.save()
            return Response({
                "success": True,
                "message": result["message"],
                "user": result.get("user_data")
            }, status=status.HTTP_200_OK)
        
        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
