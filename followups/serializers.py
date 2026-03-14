from rest_framework import serializers
from .models import FollowUpVisit, WelfareAssessment, SocialWorkerAssignment, CaseNote


class SocialWorkerAssignmentSerializer(serializers.ModelSerializer):
    social_worker_name = serializers.SerializerMethodField()
    assigned_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = SocialWorkerAssignment
        fields = ['id', 'child', 'social_worker', 'social_worker_name', 'assigned_by', 'assigned_by_name', 'assigned_date', 'is_active', 'notes']
    
    def get_social_worker_name(self, obj):
        return f"{obj.social_worker.first_name} {obj.social_worker.last_name}".strip() or obj.social_worker.username
    
    def get_assigned_by_name(self, obj):
        if obj.assigned_by:
            return f"{obj.assigned_by.first_name} {obj.assigned_by.last_name}".strip() or obj.assigned_by.username
        return None


class CaseNoteSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = CaseNote
        fields = ['id', 'child', 'created_by', 'created_by_name', 'note_type', 'content', 'created_date']
    
    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return None


class FollowUpVisitSerializer(serializers.ModelSerializer):
    social_worker_name = serializers.SerializerMethodField()
    scheduled_by_name = serializers.SerializerMethodField()
    child_name = serializers.SerializerMethodField()
    assessments = serializers.SerializerMethodField()
    
    class Meta:
        model = FollowUpVisit
        fields = ['id', 'child', 'child_name', 'social_worker', 'social_worker_name', 'scheduled_by', 'scheduled_by_name', 'scheduled_date', 'status', 'notes', 'completed_date', 'created_at', 'assessments']
    
    def get_social_worker_name(self, obj):
        if obj.social_worker:
            return f"{obj.social_worker.first_name} {obj.social_worker.last_name}".strip() or obj.social_worker.username
        return None
    
    def get_scheduled_by_name(self, obj):
        if obj.scheduled_by:
            return f"{obj.scheduled_by.first_name} {obj.scheduled_by.last_name}".strip() or obj.scheduled_by.username
        return None
    
    def get_child_name(self, obj):
        return f"{obj.child.first_name} {obj.child.last_name}".strip() if obj.child else None
    
    def get_assessments(self, obj):
        assessments = obj.assessments.all()
        return WelfareAssessmentSerializer(assessments, many=True).data


class WelfareAssessmentSerializer(serializers.ModelSerializer):
    assessor_name = serializers.SerializerMethodField()
    
    class Meta:
        model = WelfareAssessment
        fields = ['id', 'visit', 'assessor', 'assessor_name', 'assessment_date', 'summary', 'recommendations']
    
    def get_assessor_name(self, obj):
        if obj.assessor:
            return f"{obj.assessor.first_name} {obj.assessor.last_name}".strip() or obj.assessor.username
        return None
