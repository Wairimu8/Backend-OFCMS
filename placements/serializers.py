from rest_framework import serializers
from .models import (
    FosterFamily, PlacementRequest, PlacementHistory, PlacementDocument,
    AdoptionApplication, AdoptionDocument, AdoptionHistory
)
from django.contrib.auth.models import User


class UserSimpleSerializer(serializers.ModelSerializer):
    """Lightweight user serializer for nested inclusion"""
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class PlacementDocumentSerializer(serializers.ModelSerializer):
    """Serializer for supporting documents attached to placement requests"""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)
    document_file = serializers.FileField(required=True)
    
    class Meta:
        model = PlacementDocument
        fields = [
            'id', 'placement_request', 'document_type', 'document_category', 'document_file', 'file_name',
            'uploaded_by', 'uploaded_by_name', 'uploaded_date', 'description'
        ]
        read_only_fields = ['id', 'uploaded_by', 'uploaded_by_name', 'uploaded_date']


class FosterFamilySerializer(serializers.ModelSerializer):
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    registered_by_name = serializers.CharField(source='registered_by.get_full_name', read_only=True, allow_null=True)
    orphanage_name = serializers.CharField(source='orphanage.name', read_only=True, allow_null=True)
    placement_count = serializers.SerializerMethodField()
    active_placements = serializers.SerializerMethodField()
    
    class Meta:
        model = FosterFamily
        fields = [
            'id', 'family_name', 'address', 'phone', 'email', 'primary_contact',
            'approved', 'approval_status', 'approved_by', 'approved_by_name', 'approved_date',
            'rejection_reason', 'registered_by', 'registered_by_name',
            'orphanage', 'orphanage_name', 'created_at',
            'placement_count', 'active_placements'
        ]
        read_only_fields = [
            'id', 'approved', 'approval_status', 'approved_by', 'approved_by_name',
            'approved_date', 'rejection_reason', 'registered_by', 'registered_by_name',
            'orphanage', 'orphanage_name', 'created_at',
        ]
    
    def get_placement_count(self, obj):
        """Get count of active placements"""
        return obj.placement_history.filter(end_date__isnull=True).count()
    
    def get_active_placements(self, obj):
        """Get list of active placements with child details"""
        active_placements = obj.placement_history.filter(end_date__isnull=True).select_related('child')
        placement_data = []
        for placement in active_placements:
            placement_data.append({
                'id': placement.id,
                'child': placement.child.id,
                'child_name': f"{placement.child.first_name} {placement.child.last_name}",
                'child_details': {
                    'id': placement.child.id,
                    'first_name': placement.child.first_name,
                    'last_name': placement.child.last_name,
                    'registration_number': placement.child.registration_number,
                    'date_of_birth': placement.child.date_of_birth,
                    'status': placement.child.status,
                },
                'placement_date': placement.placement_date,
            })
        return placement_data


class PlacementRequestSerializer(serializers.ModelSerializer):
    child_details = serializers.SerializerMethodField()
    family_details = FosterFamilySerializer(source='family', read_only=True)
    requested_by_name = serializers.CharField(source='requested_by.get_full_name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True, allow_null=True)
    documents = PlacementDocumentSerializer(many=True, read_only=True)
    
    class Meta:
        model = PlacementRequest
        fields = [
            'id', 'child', 'child_details', 'family', 'family_details',
            'request_type', 'requested_by', 'requested_by_name', 'status', 'requested_date',
            'reviewed_by', 'reviewed_by_name', 'reviewed_date', 'review_notes',
            'submitted_to_dcs_date', 'documents',
            # Adoption-specific fields
            'motivation_letter', 'home_study_date', 'home_study_completed',
            'home_study_approved', 'court_hearing_date', 'finalization_date',
        ]
        read_only_fields = [
            'id', 'child_details', 'family_details', 'requested_by', 'requested_by_name',
            'status', 'requested_date', 'reviewed_by', 'reviewed_by_name',
            'reviewed_date', 'submitted_to_dcs_date', 'documents',
        ]

    def to_internal_value(self, data):
        # Normalize blank optional date values so API clients can send empty strings safely.
        mutable_data = data.copy()
        for field in ['home_study_date', 'court_hearing_date', 'finalization_date']:
            if mutable_data.get(field) == '':
                mutable_data.pop(field, None)
        return super().to_internal_value(mutable_data)
    
    def get_child_details(self, obj):
        """Get child biodata"""
        if obj.child:
            return {
                'id': obj.child.id,
                'first_name': obj.child.first_name,
                'last_name': obj.child.last_name,
                'date_of_birth': obj.child.date_of_birth,
                'gender': obj.child.gender,
                'registration_number': obj.child.registration_number,
                'status': obj.child.status
            }
        return None


class PlacementHistorySerializer(serializers.ModelSerializer):
    child_details = serializers.SerializerMethodField()
    family_details = FosterFamilySerializer(source='family', read_only=True)
    placed_by_name = serializers.CharField(source='placed_by.get_full_name', read_only=True)
    duration_days = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = PlacementHistory
        fields = [
            'id', 'child', 'child_details', 'family', 'family_details',
            'placed_by', 'placed_by_name', 'placement_date', 'end_date',
            'duration_days', 'is_active', 'notes'
        ]
        read_only_fields = [
            'id', 'child_details', 'family_details', 'placed_by', 'placed_by_name',
            'duration_days', 'is_active'
        ]
    
    def get_child_details(self, obj):
        """Get child biodata"""
        if obj.child:
            return {
                'id': obj.child.id,
                'first_name': obj.child.first_name,
                'last_name': obj.child.last_name,
                'registration_number': obj.child.registration_number,
            }
        return None
    
    def get_duration_days(self, obj):
        """Calculate placement duration in days"""
        from datetime import date
        if obj.end_date:
            return (obj.end_date - obj.placement_date).days
        return (date.today() - obj.placement_date).days
    
    def get_is_active(self, obj):
        """Check if placement is currently active"""
        return obj.end_date is None


class AdoptionDocumentSerializer(serializers.ModelSerializer):
    """Serializer for adoption application documents"""
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)
    
    class Meta:
        model = AdoptionDocument
        fields = [
            'id', 'adoption_application', 'document_type', 'document_file', 
            'file_name', 'uploaded_by', 'uploaded_by_name', 'uploaded_date', 'description'
        ]
        read_only_fields = ['id', 'uploaded_by', 'uploaded_by_name', 'uploaded_date']


class AdoptionApplicationSerializer(serializers.ModelSerializer):
    """Serializer for adoption applications with full details"""
    child_details = serializers.SerializerMethodField()
    family_details = FosterFamilySerializer(source='family', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True, allow_null=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    documents = AdoptionDocumentSerializer(many=True, read_only=True)
    
    class Meta:
        model = AdoptionApplication
        fields = [
            'id', 'child', 'child_details', 'family', 'family_details',
            'placement_request', 'status', 'application_date', 'submitted_date',
            'reviewed_by', 'reviewed_by_name', 'reviewed_date', 'review_notes',
            'motivation_letter', 'home_study_date', 'home_study_completed',
            'home_study_approved', 'court_hearing_date', 'finalization_date',
            'created_by', 'created_by_name', 'created_at', 'updated_at', 'documents'
        ]
        read_only_fields = [
            'id', 'application_date', 'child_details', 'family_details',
            'placement_request', 'created_by', 'created_by_name', 'created_at', 'updated_at', 'documents'
        ]
    
    def get_child_details(self, obj):
        """Get child information"""
        if obj.child:
            return {
                'id': obj.child.id,
                'first_name': obj.child.first_name,
                'last_name': obj.child.last_name,
                'date_of_birth': obj.child.date_of_birth,
                'gender': obj.child.gender,
                'registration_number': obj.child.registration_number
            }
        return None


class AdoptionHistorySerializer(serializers.ModelSerializer):
    """Serializer for finalized adoptions"""
    child_details = serializers.SerializerMethodField()
    family_details = FosterFamilySerializer(source='family', read_only=True)
    finalized_by_name = serializers.CharField(source='finalized_by.get_full_name', read_only=True)
    
    class Meta:
        model = AdoptionHistory
        fields = [
            'id', 'child', 'child_details', 'family', 'family_details',
            'adoption_application', 'finalization_date', 'finalized_by',
            'finalized_by_name', 'court_order_number', 'legal_name', 'notes', 'created_at'
        ]
        read_only_fields = [
            'id', 'child_details', 'family_details', 'finalized_by', 'finalized_by_name', 'created_at'
        ]
    
    def get_child_details(self, obj):
        """Get child information"""
        if obj.child:
            return {
                'id': obj.child.id,
                'first_name': obj.child.first_name,
                'last_name': obj.child.last_name,
                'registration_number': obj.child.registration_number
            }
        return None
