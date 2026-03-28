from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DefaultUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile, Role, Orphanage, SocialWorkerRegistry


class CustomUserAdmin(DefaultUserAdmin):
    """Custom UserAdmin that respects DCS Officer role permissions"""
    
    def has_change_permission(self, request, obj=None):
        if request.user.is_superuser or request.user.is_staff:
            return True
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False
    
    def has_add_permission(self, request):
        if request.user.is_superuser or request.user.is_staff:
            return True
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False
    
    def has_delete_permission(self, request, obj=None):
        if request.user.is_superuser or request.user.is_staff:
            return True
        user_profile = getattr(request.user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        return False


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'orphanage', 'is_verified')
    list_filter = ('role', 'is_verified', 'orphanage')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')


@admin.register(SocialWorkerRegistry)
class SocialWorkerRegistryAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'staff_number', 'assigned_orphanage', 'status', 'is_registered')
    list_filter = ('status', 'is_registered', 'assigned_orphanage')
    search_fields = ('first_name', 'last_name', 'email', 'staff_number', 'id_number')


@admin.register(Orphanage)
class OrphanageAdmin(admin.ModelAdmin):
    list_display = ('name', 'county', 'contact_person', 'email')
    search_fields = ('name', 'county', 'email', 'contact_person')
    list_filter = ('county',)
