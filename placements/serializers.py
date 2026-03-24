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
            'id', 'placement_request', 'document_type', 'document_file', 'file_name',
            'uploaded_by', 'uploaded_by_name', 'uploaded_date', 'description'
        ]
        read_only_fields = ['id', 'uploaded_by', 'uploaded_by_name', 'uploaded_date']


class FosterFamilySerializer(serializers.ModelSerializer):
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    placement_count = serializers.SerializerMethodField()
    
    class Meta:
        model = FosterFamily
        fields = [
            'id', 'family_name', 'address', 'phone', 'email', 'primary_contact',
            'approved', 'approved_by', 'approved_by_name', 'approved_date',
            'placement_count'
        ]
    
    def get_placement_count(self, obj):
        """Get count of active placements"""
        return obj.placement_history.filter(end_date__isnull=True).count()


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
            'requested_by', 'requested_by_name', 'status', 'requested_date',
            'reviewed_by', 'reviewed_by_name', 'reviewed_date', 'review_notes',
            'submitted_to_dcs_date', 'documents'
        ]
        read_only_fields = [
            'id', 'child_details', 'family_details', 'requested_by', 'requested_by_name',
            'status', 'requested_date', 'reviewed_by', 'reviewed_by_name',
            'reviewed_date', 'review_notes', 'submitted_to_dcs_date', 'documents'
        ]
    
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
            'status', 'application_date', 'submitted_date',
            'reviewed_by', 'reviewed_by_name', 'reviewed_date', 'review_notes',
            'motivation_letter', 'home_study_date', 'home_study_completed',
            'home_study_approved', 'court_hearing_date', 'finalization_date',
            'created_by', 'created_by_name', 'created_at', 'updated_at', 'documents'
        ]
        read_only_fields = [
            'id', 'application_date', 'child_details', 'family_details',
            'created_by', 'created_by_name', 'created_at', 'updated_at', 'documents'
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
