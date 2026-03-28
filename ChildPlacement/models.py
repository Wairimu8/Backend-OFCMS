from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from accounts.models import Orphanage

class Child(models.Model):
    """Child biodata model"""
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('Other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
        ('Pending Placement', 'Pending Placement'),
        ('Placed', 'Placed'),
        ('Transferred', 'Transferred'),
    ]

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    registration_number = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    admission_date = models.DateField(auto_now_add=True)
    placement_date = models.DateField(null=True, blank=True)
    
    # Orphanage Information
    orphanage = models.ForeignKey(Orphanage, on_delete=models.CASCADE, related_name='children', null=True, blank=True)
    
    # Contact Information
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    
    # Identification
    birth_certificate = models.CharField(max_length=100, blank=True, null=True)
    national_id = models.CharField(max_length=100, blank=True, null=True)
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='children_created')

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.registration_number})"

    class Meta:
        ordering = ['-created_at']
    
    def is_editable(self):
        """Check if child record can be edited (not placed in foster care unless DCS reopens)"""
        # Get placement case if exists
        if hasattr(self, 'placement_case'):
            case = self.placement_case
            # If case is closed, not editable
            if case.case_status == 'Closed':
                return False
        # If child is in active placement, check if DCS has reopened the case
        return True
    
    def can_edit_in_foster_care(self, user):
        """Check if user can edit a child in foster care"""
        # DCS officers can always edit
        user_profile = getattr(user, 'profile', None)
        if user_profile and user_profile.role == 'dcs_officer':
            return True
        if user.is_staff:
            return True
        return False


class PlacementCase(models.Model):
    """Case history and placement information"""
    CASE_STATUS = [
        ('Open', 'Open'),
        ('In Progress', 'In Progress'),
        ('Closed', 'Closed'),
        ('On Hold', 'On Hold'),
    ]
    
    child = models.OneToOneField(Child, on_delete=models.CASCADE, related_name='placement_case')
    case_number = models.CharField(max_length=50, unique=True)
    case_status = models.CharField(max_length=20, choices=CASE_STATUS, default='Open')
    
    # Case Details
    reason_for_placement = models.TextField()
    background_information = models.TextField(blank=True, null=True)
    family_background = models.TextField(blank=True, null=True)
    
    # Placement Details
    placement_type = models.CharField(max_length=100, blank=True, null=True)  # e.g., Foster care, Adoption, etc.
    placement_institution = models.CharField(max_length=200, blank=True, null=True)
    
    # Case Officers
    assigned_caseworker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='cases_assigned')
    
    case_opened_date = models.DateTimeField(auto_now_add=True)
    case_closed_date = models.DateTimeField(null=True, blank=True)
    
    # Notes
    case_notes = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Case {self.case_number} - {self.child.first_name} {self.child.last_name}"

    class Meta:
        ordering = ['-case_opened_date']


class HealthRecord(models.Model):
    """Child health records"""
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='health_records')
    
    # Physical Health
    height = models.FloatField(null=True, blank=True, help_text="Height in cm")
    weight = models.FloatField(null=True, blank=True, help_text="Weight in kg")
    blood_type = models.CharField(max_length=10, blank=True, null=True)
    
    # Medical Conditions
    medical_conditions = models.TextField(blank=True, null=True, help_text="Any existing medical conditions")
    allergies = models.TextField(blank=True, null=True)
    medications = models.TextField(blank=True, null=True)
    
    # Vaccinations
    vaccination_status = models.CharField(max_length=100, blank=True, null=True)
    last_checkup_date = models.DateField(null=True, blank=True)
    
    # Mental Health
    mental_health_notes = models.TextField(blank=True, null=True)
    counseling_required = models.BooleanField(default=False)
    
    # Disabilities
    disabilities = models.TextField(blank=True, null=True)
    special_needs = models.TextField(blank=True, null=True)
    
    medical_provider = models.CharField(max_length=200, blank=True, null=True)
    provider_contact = models.CharField(max_length=20, blank=True, null=True)
    
    record_date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Health Record - {self.child.first_name} {self.child.last_name}"

    class Meta:
        ordering = ['-record_date']


class EducationDetail(models.Model):
    """Child education details"""
    EDUCATION_LEVEL = [
        ('Pre-school', 'Pre-school'),
        ('Primary', 'Primary'),
        ('Secondary', 'Secondary'),
        ('Tertiary', 'Tertiary'),
        ('Vocational', 'Vocational'),
        ('None', 'None'),
    ]
    
    child = models.OneToOneField(Child, on_delete=models.CASCADE, related_name='education_detail')
    
    # School Information
    school_name = models.CharField(max_length=200, blank=True, null=True)
    school_type = models.CharField(max_length=100, blank=True, null=True)  # e.g., Public, Private
    current_level = models.CharField(max_length=20, choices=EDUCATION_LEVEL, blank=True, null=True)
    current_grade = models.CharField(max_length=20, blank=True, null=True)
    
    # Enrollment Status
    enrollment_status = models.CharField(max_length=100, blank=True, null=True)  # e.g., Enrolled, Completed, Dropped out
    enrollment_date = models.DateField(null=True, blank=True)
    
    # Academic Performance
    academic_performance = models.TextField(blank=True, null=True)
    exam_results = models.TextField(blank=True, null=True)
    
    # Needs and Support
    learning_difficulties = models.TextField(blank=True, null=True)
    support_needed = models.TextField(blank=True, null=True)
    scholarships = models.TextField(blank=True, null=True)
    
    # Contact
    school_contact = models.CharField(max_length=20, blank=True, null=True)
    principal_name = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Education - {self.child.first_name} {self.child.last_name}"

    class Meta:
        ordering = ['-created_at']


class PlacementDocument(models.Model):
    """Document management for placement forms, welfare reports, etc."""
    DOCUMENT_TYPES = [
        ('Placement Form', 'Placement Form'),
        ('Welfare Report', 'Welfare Report'),
        ('Medical Report', 'Medical Report'),
        ('School Report', 'School Report'),
        ('Home Visit Report', 'Home Visit Report'),
        ('Assessment Report', 'Assessment Report'),
        ('Birth Certificate', 'Birth Certificate'),
        ('Identification', 'Identification'),
        ('Legal Document', 'Legal Document'),
        ('Other', 'Other'),
    ]

    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='placement_documents')
    
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    document_title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    
    # File Upload
    document_file = models.FileField(
        upload_to='placement_documents/%Y/%m/%d/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'])]
    )
    
    file_size = models.IntegerField(null=True, blank=True, help_text="File size in bytes")
    file_type = models.CharField(max_length=50, blank=True, null=True)
    
    # Document Details
    document_date = models.DateField()
    issued_by = models.CharField(max_length=200, blank=True, null=True)
    expiry_date = models.DateField(null=True, blank=True)
    
    # Metadata
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='documents_uploaded')
    upload_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Status
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents_verified')
    verified_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.document_type} - {self.child.first_name} {self.child.last_name}"

    class Meta:
        ordering = ['-document_date']


class CaseHistory(models.Model):
    """Tracks case updates and history"""
    placement_case = models.ForeignKey(PlacementCase, on_delete=models.CASCADE, related_name='history')
    
    action = models.CharField(max_length=200)
    description = models.TextField()
    
    action_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='case_actions')
    action_date = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.placement_case.case_number} - {self.action}"

    class Meta:
        ordering = ['-action_date']


class ChildplacePermission(models.Model):
    """Custom permissions for read-only access to child profiles"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='childplace_permissions')
    can_view_child_profiles = models.BooleanField(default=False)
    can_edit_child_profiles = models.BooleanField(default=False)
    can_upload_documents = models.BooleanField(default=False)
    can_manage_cases = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Permissions for {self.user.username}"

    class Meta:
        unique_together = ('user',)
