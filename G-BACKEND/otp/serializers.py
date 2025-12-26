# otp/serializers.py
from rest_framework import serializers

class OtpIssueIn(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    purpose = serializers.CharField(max_length=64)
    channel = serializers.ChoiceField(choices=["email", "sms"], required=False, allow_null=True)
    ttl_minutes = serializers.IntegerField(min_value=1, max_value=60, required=False)

class OtpVerifyIn(serializers.Serializer):
    session_id = serializers.UUIDField()              # renamed from otp_session_id
    identifier = serializers.CharField(max_length=254)
    purpose = serializers.CharField(max_length=64)
    code = serializers.CharField(max_length=10)       # renamed from otp
