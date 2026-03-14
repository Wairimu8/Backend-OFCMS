from django.db import models
from django.contrib.auth.models import User
from ChildPlacement.models import Child


class SocialWorkerAssignment(models.Model):
    """Track which social worker is assigned to which child case"""
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='social_worker_assignments')
    social_worker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_cases')
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assignments_made')
    assigned_date = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        unique_together = ('child', 'social_worker')
    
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
    status = models.CharField(max_length=20, choices=VISIT_STATUS, default='Scheduled')
    notes = models.TextField(blank=True, null=True)
    completed_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"FollowUp {self.child} on {self.scheduled_date} [{self.status}]"


class WelfareAssessment(models.Model):
    visit = models.ForeignKey(FollowUpVisit, on_delete=models.CASCADE, related_name='assessments')
    assessor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assessments_done')
    assessment_date = models.DateField()
    summary = models.TextField()
    recommendations = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Assessment for {self.visit} by {self.assessor} on {self.assessment_date}"
