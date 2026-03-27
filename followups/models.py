from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q, UniqueConstraint
from ChildPlacement.models import Child


class SocialWorkerAssignment(models.Model):
    """Track which social worker is assigned to which child case"""
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='social_worker_assignments')
    social_worker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_cases')
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assignments_made')
    assigned_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        constraints = [
            UniqueConstraint(
                fields=['child', 'social_worker'],
                condition=Q(is_active=True),
                name='unique_active_child_social_worker'
            )
        ]
    
    def __str__(self):
        return f"{self.social_worker.first_name or self.social_worker.username} assigned to {self.child}"


class CaseNote(models.Model):
    """Notes added to a child's case by social workers"""
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='case_notes')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='case_notes_created')
    note_type = models.CharField(max_length=50, choices=[
        ('Follow-up', 'Follow-up'),
        ('Assessment', 'Assessment'),
        ('Observation', 'Observation'),
        ('Incident', 'Incident'),
        ('Other', 'Other'),
    ], default='Other')
    content = models.TextField()
    created_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_date']
    
    def __str__(self):
        return f"Note on {self.child} by {self.created_by} on {self.created_date}"


class FollowUpVisit(models.Model):
    VISIT_STATUS = [
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Missed', 'Missed'),
    ]
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='followup_visits')
    social_worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='followup_visits_conducted')
    scheduled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='visits_scheduled')
    scheduled_date = models.DateField()
    deadline_date = models.DateField(null=True, blank=True, help_text="DCS-set deadline for completion")
    status = models.CharField(max_length=20, choices=VISIT_STATUS, default='Scheduled')
    notes = models.TextField(blank=True, null=True)
    completed_date = models.DateField(null=True, blank=True)
    is_overdue_notified = models.BooleanField(default=False, help_text="Whether overdue notification was sent")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"FollowUp {self.child} on {self.scheduled_date} [{self.status}]"


class WelfareAssessment(models.Model):
    ASSESSMENT_TYPE_CHOICES = [
        ('Home Visit', 'Home Visit Assessment'),
        ('Follow-up', 'Follow-up Assessment'),
        ('Initial', 'Initial Assessment'),
    ]
    
    RECOMMENDATION_STATUS_CHOICES = [
        ('Approve', 'Approve'),
        ('Not Recommend', 'Not Recommend'),
        ('Conditional', 'Conditional'),
    ]
    
    visit = models.ForeignKey(FollowUpVisit, on_delete=models.CASCADE, related_name='assessments')
    assessor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assessments_done')
    assessment_date = models.DateField()
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPE_CHOICES, default='Follow-up')
    summary = models.TextField()
    recommendations = models.TextField(blank=True, null=True)
    recommendation_status = models.CharField(
        max_length=20, 
        choices=RECOMMENDATION_STATUS_CHOICES, 
        default='Conditional',
        help_text="Professional recommendation: Approve / Not Recommend / Conditional"
    )
    conditional_notes = models.TextField(
        blank=True, 
        null=True,
        help_text="Additional conditions or notes when recommendation is Conditional"
    )
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        ordering = ['-assessment_date']

    def __str__(self):
        return f"Assessment for {self.visit} by {self.assessor} on {self.assessment_date} [{self.recommendation_status}]"


class CaseRisk(models.Model):
    """Track identified risks and concerns for a child's case"""
    
    RISK_TYPE_CHOICES = [
        ('Abuse', 'Physical Abuse'),
        ('Neglect', 'Neglect'),
        ('Unsafe Conditions', 'Unsafe Living Conditions'),
        ('Health Concern', 'Health Concern'),
        ('Education Concern', 'Education Concern'),
        ('Behavioral Issue', 'Behavioral Issue'),
        ('Other', 'Other'),
    ]
    
    RISK_LEVEL_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('Open', 'Open - Requires Investigation'),
        ('Investigating', 'Under Investigation'),
        ('Resolved', 'Resolved'),
        ('Monitoring', 'Monitoring'),
    ]
    
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='case_risks')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='risks_created')
    risk_type = models.CharField(max_length=30, choices=RISK_TYPE_CHOICES)
    risk_level = models.CharField(max_length=20, choices=RISK_LEVEL_CHOICES, default='Medium')
    description = models.TextField(help_text="Detailed description of the identified risk")
    flagged_date = models.DateTimeField(auto_now_add=True)
    resolved_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Open')
    investigation_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-flagged_date']
        indexes = [
            models.Index(fields=['-flagged_date']),
            models.Index(fields=['child', 'status']),
        ]
    
    def __str__(self):
        return f"Risk: {self.risk_type} ({self.risk_level}) for {self.child} - {self.status}"
    
    @property
    def is_critical(self):
        """Check if this is a critical risk that needs immediate DCS attention"""
        return self.risk_level == 'Critical' and self.status != 'Resolved'


class CaseAccessLog(models.Model):
    """Audit trail for tracking who accessed what case data and when - compliance & privacy"""
    
    ACTION_CHOICES = [
        ('View', 'Viewed case'),
        ('Edit', 'Edited case'),
        ('Create', 'Created record'),
        ('Delete', 'Deleted record'),
        ('Download', 'Downloaded document'),
        ('Export', 'Exported data'),
        ('Flag Risk', 'Flagged risk'),
        ('Create Assessment', 'Created assessment'),
        ('Create Note', 'Created case note'),
        ('Schedule Visit', 'Scheduled visit'),
        ('Other', 'Other'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='case_access_logs')
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='access_logs')
    action = models.CharField(max_length=30, choices=ACTION_CHOICES, default='View')
    resource_type = models.CharField(
        max_length=50,
        help_text="Type of resource accessed (e.g., 'Assessment', 'Visit', 'Document', 'Risk')"
    )
    resource_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="ID of the specific resource accessed"
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    details = models.TextField(
        blank=True,
        null=True,
        help_text="Additional details about the access (e.g., what was viewed/changed)"
    )
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['child', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
        verbose_name_plural = "Case Access Logs"
    
    def __str__(self):
        return f"{self.user} {self.action} {self.resource_type} for {self.child} at {self.timestamp}"

