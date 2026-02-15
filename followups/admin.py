from django.contrib import admin
from .models import FollowUpVisit, WelfareAssessment


@admin.register(FollowUpVisit)
class FollowUpVisitAdmin(admin.ModelAdmin):
    list_display = ('child', 'scheduled_date', 'status', 'scheduled_by')
    list_filter = ('status', 'scheduled_date')
    search_fields = ('child__first_name', 'child__last_name')


@admin.register(WelfareAssessment)
class WelfareAssessmentAdmin(admin.ModelAdmin):
    list_display = ('visit', 'assessor', 'assessment_date')
    search_fields = ('visit__child__first_name', 'assessor__username')
