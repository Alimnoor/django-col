from rest_framework.permissions import BasePermission

class IsVerifiedUser(BasePermission):
    """
    Allows access only to authenticated & verified users.
    Assumes your User model has an `is_verified` boolean field.
    """
    message = "Verify your account to access this resource."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_verified", False))
