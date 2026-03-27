from rest_framework import serializers
from .models import FollowUpVisit, WelfareAssessment, SocialWorkerAssignment, CaseNote, CaseRisk, CaseAccessLog


class SocialWorkerAssignmentSerializer(serializers.ModelSerializer):
    social_worker_name = serializers.SerializerMethodField()
    social_worker_details = serializers.SerializerMethodField()
    child_name = serializers.SerializerMethodField()
    child_details = serializers.SerializerMethodField()
    assigned_by_name = serializers.SerializerMethodField()
    deactivated_date = serializers.SerializerMethodField()
    
    class Meta:
        model = SocialWorkerAssignment
        fields = ['id', 'child', 'child_name', 'child_details', 'social_worker', 'social_worker_name', 'social_worker_details', 'assigned_by', 'assigned_by_name', 'assigned_date', 'deactivated_date', 'is_active', 'notes']
    
    def get_social_worker_name(self, obj):
        return f"{obj.social_worker.first_name} {obj.social_worker.last_name}".strip() or obj.social_worker.username
    
    def get_social_worker_details(self, obj):
        return {
            'id': obj.social_worker.id,
            'first_name': obj.social_worker.first_name,
            'last_name': obj.social_worker.last_name,
            'email': obj.social_worker.email,
            'username': obj.social_worker.username,
        }
    
    def get_child_name(self, obj):
        return f"{obj.child.first_name} {obj.child.last_name}".strip() if obj.child else None
    
    def get_child_details(self, obj):
        return {
            'id': obj.child.id,
            'first_name': obj.child.first_name,
            'last_name': obj.child.last_name,
            'registration_number': obj.child.registration_number,
            'status': obj.child.status,
        }
    
    def get_assigned_by_name(self, obj):
        if obj.assigned_by:
            return f"{obj.assigned_by.first_name} {obj.assigned_by.last_name}".strip() or obj.assigned_by.username
        return None
    
    def get_deactivated_date(self, obj):
        # Return the last update date as deactivated date if not active
        if not obj.is_active and obj.updated_at if hasattr(obj, 'updated_at') else False:
            return obj.updated_at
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
    social_worker_details = serializers.SerializerMethodField()
    scheduled_by_name = serializers.SerializerMethodField()
    child_name = serializers.SerializerMethodField()
    child_details = serializers.SerializerMethodField()
    assessments = serializers.SerializerMethodField()
    
    class Meta:
        model = FollowUpVisit
        fields = ['id', 'child', 'child_name', 'child_details', 'social_worker', 'social_worker_name', 'social_worker_details', 'scheduled_by', 'scheduled_by_name', 'scheduled_date', 'deadline_date', 'status', 'notes', 'completed_date', 'created_at', 'assessments']
    
    def get_social_worker_name(self, obj):
        if obj.social_worker:
            return f"{obj.social_worker.first_name} {obj.social_worker.last_name}".strip() or obj.social_worker.username
        return "Unassigned"
    
    def get_social_worker_details(self, obj):
        if obj.social_worker:
            return {
                'id': obj.social_worker.id,
                'first_name': obj.social_worker.first_name,
                'last_name': obj.social_worker.last_name,
                'email': obj.social_worker.email,
                'username': obj.social_worker.username,
            }
        return None
    
    def get_scheduled_by_name(self, obj):
        if obj.scheduled_by:
            return f"{obj.scheduled_by.first_name} {obj.scheduled_by.last_name}".strip() or obj.scheduled_by.username
        return None
    
    def get_child_name(self, obj):
        return f"{obj.child.first_name} {obj.child.last_name}".strip() if obj.child else None
    
    def get_child_details(self, obj):
        if obj.child:
            return {
                'id': obj.child.id,
                'first_name': obj.child.first_name,
                'last_name': obj.child.last_name,
                'registration_number': obj.child.registration_number,
                'status': obj.child.status,
            }
        return None
    
    def get_assessments(self, obj):
        assessments = obj.assessments.all()
        return WelfareAssessmentSerializer(assessments, many=True).data


class WelfareAssessmentSerializer(serializers.ModelSerializer):
    assessor_name = serializers.SerializerMethodField()
    
    class Meta:
        model = WelfareAssessment
        fields = [
            'id', 'visit', 'assessor', 'assessor_name', 'assessment_date', 
            'assessment_type', 'summary', 'recommendations', 
            'recommendation_status', 'conditional_notes', 'created_at', 'updated_at'
        ]
    
    def get_assessor_name(self, obj):
        if obj.assessor:
            return f"{obj.assessor.first_name} {obj.assessor.last_name}".strip() or obj.assessor.username
        return None


class CaseRiskSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    child_name = serializers.SerializerMethodField()
    is_critical = serializers.SerializerMethodField()
    days_open = serializers.SerializerMethodField()
    
    class Meta:
        model = CaseRisk
        fields = [
            'id', 'child', 'child_name', 'created_by', 'created_by_name',
            'risk_type', 'risk_level', 'description', 'flagged_date', 
            'resolved_date', 'status', 'investigation_notes', 
            'created_at', 'updated_at', 'is_critical', 'days_open'
        ]
        read_only_fields = ['created_at', 'updated_at', 'flagged_date']
    
    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return None
    
    def get_child_name(self, obj):
        return f"{obj.child.first_name} {obj.child.last_name}".strip() if obj.child else None
    
    def get_is_critical(self, obj):
        return obj.is_critical
    
    def get_days_open(self, obj):
        from django.utils import timezone
        from datetime import timedelta
        if obj.resolved_date:
            delta = obj.resolved_date - obj.flagged_date
        else:
            delta = timezone.now() - obj.flagged_date
        return delta.days


class CaseAccessLogSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    child_name = serializers.SerializerMethodField()
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    class Meta:
        model = CaseAccessLog
        fields = [
            'id', 'user', 'user_name', 'child', 'child_name', 'action', 
            'action_display', 'resource_type', 'resource_id', 'ip_address', 
            'user_agent', 'timestamp', 'details'
        ]
        read_only_fields = ['user', 'timestamp', 'ip_address', 'user_agent']
    
    def get_user_name(self, obj):
        if obj.user:
            return f"{obj.user.first_name} {obj.user.last_name}".strip() or obj.user.username
        return None
    
    def get_child_name(self, obj):
        return f"{obj.child.first_name} {obj.child.last_name}".strip() if obj.child else None
