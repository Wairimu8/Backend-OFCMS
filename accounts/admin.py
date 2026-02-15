from django.contrib import admin
from .models import UserProfile, Role


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'organisation')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
