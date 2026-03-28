from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from ChildPlacement.models import Child


class FosterFamily(models.Model):
    APPROVAL_STATUS_CHOICES = [
        ('Pending Approval', 'Pending Approval'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    family_name = models.CharField(max_length=200)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    primary_contact = models.CharField(max_length=200, blank=True, null=True)
    # Legacy field kept for backward compatibility
    approved = models.BooleanField(default=False)
    approval_status = models.CharField(
        max_length=20, choices=APPROVAL_STATUS_CHOICES, default='Pending Approval'
    )
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='families_approved')
    approved_date = models.DateField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, null=True)
    registered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='families_registered')
    orphanage = models.ForeignKey(
        'accounts.Orphanage', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='registered_families',
        help_text='Orphanage that registered this family'
    )
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    def __str__(self):
        return self.family_name


class PlacementRequest(models.Model):
    REQUEST_STATUS = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Cancelled', 'Cancelled'),
        ('Submitted to DCS', 'Submitted to DCS'),
    ]
    REQUEST_TYPES = [
        ('Foster Placement', 'Foster Placement'),
        ('Adoption', 'Adoption'),
    ]
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='placement_requests')
    family = models.ForeignKey(FosterFamily, on_delete=models.CASCADE, related_name='placement_requests')
    request_type = models.CharField(max_length=30, choices=REQUEST_TYPES, default='Foster Placement')
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placement_requests_made')
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='Pending')
    requested_date = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placement_reviews')
    reviewed_date = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True, null=True)
    submitted_to_dcs_date = models.DateTimeField(null=True, blank=True)
    # Adoption-specific fields
    motivation_letter = models.TextField(blank=True, null=True)
    home_study_date = models.DateField(null=True, blank=True)
    home_study_completed = models.BooleanField(default=False)
    home_study_approved = models.BooleanField(default=False)
    court_hearing_date = models.DateField(null=True, blank=True)
    finalization_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"PlacementRequest [{self.request_type}] {self.child} -> {self.family} [{self.status}]"


class PlacementDocument(models.Model):
    DOCUMENT_TYPES = [
        ('Medical Report', 'Medical Report'),
        ('Birth Certificate', 'Birth Certificate'),
        ('School Records', 'School Records'),
        ('Family Home Study', 'Family Home Study'),
        ('Background Check', 'Background Check'),
        ('Financial Statement', 'Financial Statement'),
        ('Social Worker Report', 'Social Worker Report'),
        ('Identity Document', 'Identity Document'),
        ('Court Order', 'Court Order'),
        ('Legal Affidavit', 'Legal Affidavit'),
        ('Other', 'Other'),
    ]
    DOCUMENT_CATEGORIES = [
        ('Child', 'Child Document'),
        ('Family', 'Family Document'),
        ('General', 'General'),
    ]
    placement_request = models.ForeignKey(PlacementRequest, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    document_category = models.CharField(max_length=20, choices=DOCUMENT_CATEGORIES, default='General')
    document_file = models.FileField(
        upload_to='placement_documents/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'])]
    )
    file_name = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_date = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-uploaded_date']

    def __str__(self):
        return f"{self.document_type} for {self.placement_request}"


class PlacementHistory(models.Model):
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='placement_history')
    family = models.ForeignKey(FosterFamily, on_delete=models.CASCADE, related_name='placement_history')
    placed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placements_made')
    placement_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.child} placed with {self.family} on {self.placement_date}"


class AdoptionApplication(models.Model):
    APPLICATION_STATUS = [
        ('Draft', 'Draft'),
        ('Submitted', 'Submitted'),
        ('Under Review', 'Under Review'),
        ('Home Study', 'Home Study'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='adoption_applications')
    family = models.ForeignKey(FosterFamily, on_delete=models.CASCADE, related_name='adoption_applications')
    placement_request = models.OneToOneField(PlacementRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='adoption_application', help_text='Linked placement request sent to DCS')
    status = models.CharField(max_length=20, choices=APPLICATION_STATUS, default='Draft')
    application_date = models.DateTimeField(auto_now_add=True)
    submitted_date = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='adoption_reviews')
    reviewed_date = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True, null=True)
    motivation_letter = models.TextField(blank=True, null=True)
    home_study_date = models.DateField(null=True, blank=True)
    home_study_completed = models.BooleanField(default=False)
    home_study_approved = models.BooleanField(default=False)
    court_hearing_date = models.DateField(null=True, blank=True)
    finalization_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='adoption_applications_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = [('child', 'family')]

    def __str__(self):
        return f"AdoptionApplication {self.child} -> {self.family} [{self.status}]"


class AdoptionDocument(models.Model):
    DOCUMENT_TYPES = [
        ('Family Background Check', 'Family Background Check'),
        ('Home Study Report', 'Home Study Report'),
        ('Financial Statement', 'Financial Statement'),
        ('Medical Report', 'Medical Report'),
        ('Birth Certificate', 'Birth Certificate'),
        ('Court Order', 'Court Order'),
        ('Adoption Agreement', 'Adoption Agreement'),
        ('Legal Affidavit', 'Legal Affidavit'),
        ('Other', 'Other'),
    ]
    adoption_application = models.ForeignKey(AdoptionApplication, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    document_file = models.FileField(
        upload_to='adoption_documents/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'])]
    )
    file_name = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_date = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-uploaded_date']

    def __str__(self):
        return f"{self.document_type} for {self.adoption_application}"


class AdoptionHistory(models.Model):
    child = models.OneToOneField(Child, on_delete=models.CASCADE, related_name='adoption_history')
    family = models.ForeignKey(FosterFamily, on_delete=models.PROTECT, related_name='adopted_children')
    adoption_application = models.OneToOneField(AdoptionApplication, on_delete=models.CASCADE, related_name='adoption_history')
    finalization_date = models.DateField()
    finalized_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='adoptions_finalized')
    court_order_number = models.CharField(max_length=100, blank=True, null=True)
    legal_name = models.CharField(max_length=200, blank=True, null=True, help_text='New legal name after adoption')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.child} adopted by {self.family} on {self.finalization_date}"
