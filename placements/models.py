from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from ChildPlacement.models import Child


class FosterFamily(models.Model):
    family_name = models.CharField(max_length=200)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    primary_contact = models.CharField(max_length=200, blank=True, null=True)
    approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='families_approved')
    approved_date = models.DateField(null=True, blank=True)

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
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='placement_requests')
    family = models.ForeignKey(FosterFamily, on_delete=models.CASCADE, related_name='placement_requests')
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placement_requests_made')
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='Pending')
    requested_date = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placement_reviews')
    reviewed_date = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True, null=True)
    submitted_to_dcs_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"PlacementRequest {self.child} -> {self.family} [{self.status}]"


class PlacementDocument(models.Model):
    """Supporting documents for placement requests"""
    DOCUMENT_TYPES = [
        ('Medical Report', 'Medical Report'),
        ('Birth Certificate', 'Birth Certificate'),
        ('School Records', 'School Records'),
        ('Family Home Study', 'Family Home Study'),
        ('Social Worker Report', 'Social Worker Report'),
        ('Identity Document', 'Identity Document'),
        ('Court Order', 'Court Order'),
        ('Other', 'Other'),
    ]
    
    placement_request = models.ForeignKey(PlacementRequest, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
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
        return f"{self.document_type} - {self.file_name}"


class PlacementHistory(models.Model):
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='placement_history')
    family = models.ForeignKey(FosterFamily, on_delete=models.CASCADE, related_name='placement_history')
    placed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='placements_made')
    placement_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.child} placed with {self.family} on {self.placement_date}"
