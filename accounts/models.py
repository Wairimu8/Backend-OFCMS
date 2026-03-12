from django.db import models
from django.contrib.auth.models import User


class Role(models.TextChoices):
    """
    Role definitions for the OFCMS system:
    
    - ORPHANAGE_ADMIN: Manages child records and placement requests at the orphanage level
    - SOCIAL_WORKER: Conducts follow-up visits and welfare assessments
    - DCS_OFFICER: System Custodian - Full system administration and case oversight
    """
    ORPHANAGE_ADMIN = 'orphanage_admin', 'Orphanage Administrator'
    SOCIAL_WORKER = 'social_worker', 'Social Worker'
    DCS_OFFICER = 'dcs_officer', 'DCS Officer (System Custodian)'


class Orphanage(models.Model):
    """Orphanage/facility information"""
    name = models.CharField(max_length=250, unique=True)
    registration_number = models.CharField(max_length=100, unique=True, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    county = models.CharField(max_length=100, blank=True, null=True)
    sub_county = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    contact_person = models.CharField(max_length=200, blank=True, null=True)
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.SOCIAL_WORKER)
    phone = models.CharField(max_length=30, blank=True, null=True)
    organisation = models.CharField(max_length=200, blank=True, null=True)
    # For orphanage admins, link them to their orphanage
    orphanage = models.ForeignKey(Orphanage, on_delete=models.SET_NULL, null=True, blank=True, related_name='admins')

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
    
    def get_managed_orphanage(self):
        """Return the orphanage this user manages (if they're an orphanage admin)"""
        if self.role == Role.ORPHANAGE_ADMIN:
            return self.orphanage
        return None
