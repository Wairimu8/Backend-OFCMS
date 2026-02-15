from rest_framework import serializers
from .models import Child, PlacementCase, HealthRecord, EducationDetail, PlacementDocument, CaseHistory


class ChildSerializer(serializers.ModelSerializer):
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
