from rest_framework import permissions


class RolePermission(permissions.BasePermission):
    """Allow access based on `UserProfile.role`.

    Usage: set `allowed_roles` attribute on the view as list of role values.
    If not present, allow all authenticated users.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        allowed = getattr(view, 'allowed_roles', None)
        if allowed is None:
            return True
        profile = getattr(request.user, 'profile', None)
        if not profile:
            return False
        return profile.role in allowed
