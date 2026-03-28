from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile, Orphanage, SocialWorkerRegistry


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
        fields = ('user', 'role', 'phone', 'organisation', 'orphanage', 'staff_number', 'id_number', 'is_verified')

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


class SocialWorkerRegistrySerializer(serializers.ModelSerializer):
    assigned_orphanage_name = serializers.CharField(source='assigned_orphanage.name', read_only=True, default=None)
    added_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SocialWorkerRegistry
        fields = (
            'id', 'first_name', 'last_name', 'email', 'staff_number', 'id_number',
            'phone', 'assigned_orphanage', 'assigned_orphanage_name', 'status',
            'is_registered', 'registered_user', 'added_by', 'added_by_name',
            'created_at', 'updated_at',
        )
        read_only_fields = ('is_registered', 'registered_user', 'added_by', 'added_by_name', 'created_at', 'updated_at')

    def get_added_by_name(self, obj):
        if obj.added_by:
            return f"{obj.added_by.first_name} {obj.added_by.last_name}".strip() or obj.added_by.username
        return None


class OrphanageOnboardingSerializer(serializers.Serializer):
    """Serializer for DCS to onboard an orphanage with its admin account."""
    # Orphanage fields
    orphanage_name = serializers.CharField(max_length=250)
    registration_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    county = serializers.CharField(max_length=100, required=False, allow_blank=True)
    sub_county = serializers.CharField(max_length=100, required=False, allow_blank=True)
    orphanage_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    orphanage_email = serializers.EmailField(required=False, allow_blank=True)
    contact_person = serializers.CharField(max_length=200, required=False, allow_blank=True)
    contact_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    # Admin account fields
    admin_username = serializers.CharField(max_length=150)
    admin_password = serializers.CharField(max_length=128, write_only=True)
    admin_email = serializers.EmailField()
    admin_first_name = serializers.CharField(max_length=150)
    admin_last_name = serializers.CharField(max_length=150)
    admin_phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    admin_id_number = serializers.CharField(max_length=50, required=False, allow_blank=True)

    def validate_orphanage_name(self, value):
        if Orphanage.objects.filter(name=value).exists():
            raise serializers.ValidationError('An orphanage with this name already exists.')
        return value

    def validate_admin_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value

    def validate_admin_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value

    def validate_registration_number(self, value):
        if value and Orphanage.objects.filter(registration_number=value).exists():
            raise serializers.ValidationError('This registration number is already in use.')
        return value


class SocialWorkerRegistrationSerializer(serializers.Serializer):
    """Serializer for social worker self-registration with DCS registry verification."""
    email = serializers.EmailField()
    staff_number = serializers.CharField(max_length=50)
    id_number = serializers.CharField(max_length=50)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, write_only=True)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value

    def validate(self, data):
        # Verify against DCS Social Worker Registry
        try:
            registry_entry = SocialWorkerRegistry.objects.get(
                email=data['email'],
                staff_number=data['staff_number'],
                id_number=data['id_number'],
            )
        except SocialWorkerRegistry.DoesNotExist:
            raise serializers.ValidationError({
                'verification': 'No matching record found in the DCS Social Worker Registry. '
                                'Please ensure your email, staff number, and ID number match your DCS records. '
                                'Contact your DCS officer if you need assistance.'
            })

        if registry_entry.status != 'Active':
            raise serializers.ValidationError({
                'verification': 'Your registry entry is inactive. Contact your DCS officer.'
            })

        if registry_entry.is_registered:
            raise serializers.ValidationError({
                'verification': 'An account has already been created for this registry entry.'
            })

        data['registry_entry'] = registry_entry
        return data
