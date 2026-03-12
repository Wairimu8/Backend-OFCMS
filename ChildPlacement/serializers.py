from rest_framework import serializers
from .models import Child, PlacementCase, HealthRecord, EducationDetail, PlacementDocument, CaseHistory
from accounts.models import Orphanage


class OrphanageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Orphanage
        fields = ['id', 'name', 'registration_number', 'address', 'county', 'sub_county', 'phone', 'email', 'contact_person', 'contact_phone']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ChildSerializer(serializers.ModelSerializer):
    orphanage_details = OrphanageSerializer(source='orphanage', read_only=True)
    
    class Meta:
        model = Child
        fields = '__all__'


class HealthRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = HealthRecord
        fields = '__all__'


class EducationDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationDetail
        fields = '__all__'


class PlacementDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacementDocument
        fields = '__all__'


class CaseHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CaseHistory
        fields = '__all__'


class PlacementCaseSerializer(serializers.ModelSerializer):
    history = CaseHistorySerializer(many=True, read_only=True)

    class Meta:
        model = PlacementCase
        fields = '__all__'
