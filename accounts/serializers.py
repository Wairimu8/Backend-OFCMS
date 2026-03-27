from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile, Orphanage


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'email')


class UserWithProfileSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        # include profile data nested
        fields = ('id', 'username', 'first_name', 'last_name', 'email', 'profile')

    def get_profile(self, obj):
        try:
            return UserProfileSerializer(obj.profile).data
        except UserProfile.DoesNotExist:
            return None


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    orphanage = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ('user', 'role', 'phone', 'organisation', 'orphanage')

    def get_orphanage(self, obj):
        """Return orphanage data for orphanage admins"""
        if obj.orphanage:
            return {
                'id': obj.orphanage.id,
                'name': obj.orphanage.name,
            }
        return None


class OrphanageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Orphanage
        fields = ('id', 'name', 'registration_number', 'address', 'county', 'sub_county', 
                  'phone', 'email', 'contact_person', 'contact_phone', 'created_at', 'updated_at')
