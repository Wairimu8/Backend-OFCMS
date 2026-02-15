from django.db import models
from django.contrib.auth.models import User


class Role(models.TextChoices):
    ORPHANAGE_ADMIN = 'orphanage_admin', 'Orphanage Administrator'
    SOCIAL_WORKER = 'social_worker', 'Social Worker'
    DCS_OFFICER = 'dcs_officer', 'DCS Officer'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.SOCIAL_WORKER)
    phone = models.CharField(max_length=30, blank=True, null=True)
    organisation = models.CharField(max_length=200, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
