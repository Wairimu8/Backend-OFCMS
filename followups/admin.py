from django.contrib import admin
from .models import FollowUpVisit, WelfareAssessment, SocialWorkerAssignment, CaseNote


@admin.register(SocialWorkerAssignment)
class SocialWorkerAssignmentAdmin(admin.ModelAdmin):
    list_display = ('child', 'social_worker', 'assigned_by', 'assigned_date', 'is_active')
    list_filter = ('is_active', 'assigned_date')
    search_fields = ('child__first_name', 'child__last_name', 'social_worker__username')


@admin.register(CaseNote)
class CaseNoteAdmin(admin.ModelAdmin):
    list_display = ('child', 'note_type', 'created_by', 'created_date')
    list_filter = ('note_type', 'created_date')
    search_fields = ('child__first_name', 'child__last_name', 'created_by__username', 'content')


@admin.register(FollowUpVisit)
class FollowUpVisitAdmin(admin.ModelAdmin):
    list_display = ('child', 'scheduled_date', 'status', 'social_worker', 'scheduled_by')
    list_filter = ('status', 'scheduled_date')
    search_fields = ('child__first_name', 'child__last_name')


@admin.register(WelfareAssessment)
class WelfareAssessmentAdmin(admin.ModelAdmin):
    list_display = ('visit', 'assessor', 'assessment_date')
    search_fields = ('visit__child__first_name', 'assessor__username')
