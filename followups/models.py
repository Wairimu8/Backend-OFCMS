from django.db import models
from django.contrib.auth.models import User
from ChildPlacement.models import Child


class FollowUpVisit(models.Model):
    VISIT_STATUS = [
        ('Scheduled', 'Scheduled'),
        ('Completed', 'Completed'),
        ('Missed', 'Missed'),
    ]
    child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='followup_visits')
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
