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


class SocialWorkerRegistry(models.Model):
    """
    DCS-maintained registry of verified social workers.
    Social workers must exist in this registry to create an account.
    """
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]

    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    staff_number = models.CharField(max_length=50, unique=True)
    id_number = models.CharField(max_length=50, unique=True, help_text='National ID or passport number')
    phone = models.CharField(max_length=30, blank=True, null=True)
    assigned_orphanage = models.ForeignKey(
        Orphanage, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='registered_social_workers',
        help_text='Orphanage this social worker is assigned to'
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Active')
    is_registered = models.BooleanField(default=False, help_text='Whether a user account has been created')
    registered_user = models.OneToOneField(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sw_registry_entry',
        help_text='Linked user account once registered'
    )
    added_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='registry_entries_added'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = 'Social Worker Registry Entry'
        verbose_name_plural = 'Social Worker Registry'

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.staff_number})"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.SOCIAL_WORKER)
    phone = models.CharField(max_length=30, blank=True, null=True)
    organisation = models.CharField(max_length=200, blank=True, null=True)
    orphanage = models.ForeignKey(Orphanage, on_delete=models.SET_NULL, null=True, blank=True, related_name='staff')
    staff_number = models.CharField(max_length=50, blank=True, null=True, help_text='Staff number from DCS registry')
    id_number = models.CharField(max_length=50, blank=True, null=True, help_text='National ID or passport number')
    is_verified = models.BooleanField(default=False, help_text='Whether this user has been verified against DCS records')

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
    
    def get_managed_orphanage(self):
        """Return the orphanage this user is linked to (for orphanage admins and social workers)"""
        if self.role in (Role.ORPHANAGE_ADMIN, Role.SOCIAL_WORKER):
            return self.orphanage
        return None
