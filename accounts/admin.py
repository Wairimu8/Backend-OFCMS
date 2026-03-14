from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DefaultUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile, Role, Orphanage


class CustomUserAdmin(DefaultUserAdmin):
    """Custom UserAdmin that respects DCS Officer role permissions"""
    
    def has_change_permission(self, request, obj=None):
        """Allow DCS Officers and staff to change users"""
        if request.user.is_superuser or request.user.is_staff:
            return True
        # Check if user is DCS Officer
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False
    
    def has_add_permission(self, request):
        """Allow DCS Officers and staff to add users"""
        if request.user.is_superuser or request.user.is_staff:
            return True
        # Check if user is DCS Officer
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow DCS Officers and staff to delete users"""
        if request.user.is_superuser or request.user.is_staff:
            return True
        # Check if user is DCS Officer
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False


# Unregister the default UserAdmin and register the custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'organisation')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')


@admin.register(Orphanage)
class OrphanageAdmin(admin.ModelAdmin):
    list_display = ('name', 'county', 'contact_person', 'email')
    search_fields = ('name', 'county', 'email', 'contact_person')
    list_filter = ('county',)
