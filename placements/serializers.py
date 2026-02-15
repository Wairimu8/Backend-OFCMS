from rest_framework import serializers
from .models import FosterFamily, PlacementRequest, PlacementHistory


class FosterFamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = FosterFamily
        fields = '__all__'


class PlacementRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacementRequest
        fields = '__all__'


class PlacementHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlacementHistory
        fields = '__all__'
