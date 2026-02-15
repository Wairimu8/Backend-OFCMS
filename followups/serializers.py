from rest_framework import serializers
from .models import FollowUpVisit, WelfareAssessment


class FollowUpVisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = FollowUpVisit
        fields = '__all__'


class WelfareAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = WelfareAssessment
        fields = '__all__'
