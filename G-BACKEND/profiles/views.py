from __future__ import annotations
from rest_framework import generics, permissions, parsers
from rest_framework.exceptions import NotFound, ValidationError
from django.shortcuts import get_object_or_404

from .models import Profile, ProfileQuestion
from .serializers import ProfileSerializer, ProfileQuestionSerializer
from .permissions import IsVerifiedUser


class MyProfileCreateView(generics.CreateAPIView):
    """
    POST /me/profile/create/
    Creates the current user's Profile (only if it doesn't exist).
    """
    serializer_class = ProfileSerializer
    permission_classes = [IsVerifiedUser]  # must be authenticated + verified
    parser_classes = [parsers.JSONParser, parsers.MultiPartParser, parsers.FormParser]

    def perform_create(self, serializer):
        if Profile.objects.filter(user=self.request.user).exists():
            raise ValidationError({"detail": "Profile already exists."})
        serializer.save(user=self.request.user)


class MyProfileDetailUpdateView(generics.RetrieveUpdateAPIView):
    """
    GET /me/profile/
    PUT/PATCH /me/profile/
    Retrieves or updates the current user's Profile.
    """
    serializer_class = ProfileSerializer
    permission_classes = [IsVerifiedUser]
    parser_classes = [parsers.JSONParser, parsers.MultiPartParser, parsers.FormParser]

    def get_object(self):
        try:
            return Profile.objects.select_related(
                "country", "city", "location", "user"
            ).get(user=self.request.user)
        except Profile.DoesNotExist:
            raise NotFound(detail="Profile not found. Create it at /me/profile/create/.")

# profile questions ---------------------------------------------




class MyProfileQuestionsView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileQuestionSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerifiedUser]  # <-- require verified

    def get_object(self):
        profile = self.request.user.profile
        obj, _ = ProfileQuestion.objects.get_or_create(profile=profile)
        return obj

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

    def put(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data, status=status.HTTP_200_OK)
