from rest_framework import permissions
from .models import UserProfile, Role
import logging

logger = logging.getLogger(__name__)


def get_user_profile(user):
    """
    Safely get or create user profile.
    Handles cases where user doesn't have a profile yet.
    Covers DRF's eager loading behavior and missing profiles.
    
    Returns: UserProfile instance or None if user not authenticated
    """
    if not user or not user.is_authenticated:
        return None
    
    try:
        # Try to get existing profile (cached if eagerly loaded)
        profile = user.profile
        return profile
    except Exception:
        # Handle any exception when accessing user.profile:
        # - AttributeError: OneToOneField not loaded by DRF
        # - RelatedObjectDoesNotExist: FK was accessed but instance doesn't exist
        # - UserProfile.DoesNotExist: Profile truly doesn't exist in DB
        
        # Create default profile if doesn't exist
        logger.warning(f"User {user.username} (ID: {user.id}) missing profile - creating default")
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={'role': Role.SOCIAL_WORKER}
        )
        if created:
            logger.info(f"Created default profile for user {user.username} with role: {profile.role}")
        return profile


def user_has_role(user, allowed_roles):
    """
    Check if user has one of the allowed roles.
    
    Args:
        user: Django User instance
        allowed_roles: string or list of allowed role values
        
    Returns: bool
    """
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]
    
    profile = get_user_profile(user)
    if not profile:
        return False
    
    return profile.role in allowed_roles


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
        return user_has_role(request.user, allowed)
