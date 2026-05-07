from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, action
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
import logging

logger = logging.getLogger(__name__)
from .serializers import (
    UserSerializer, UserProfileSerializer, UserWithProfileSerializer,
    OrphanageSerializer, SocialWorkerRegistrySerializer,
    OrphanageOnboardingSerializer, SocialWorkerRegistrationSerializer,
)
from .models import UserProfile, Orphanage, SocialWorkerRegistry, Role
from .permissions import RolePermission


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserWithProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAdminUser]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]

    def check_dcs_officer_permission(self):
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def create(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can delete user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.select_related('user').all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAdminUser]
        else:
            permission_classes = [permissions.IsAuthenticated]
        return [permission() for permission in permission_classes]

    def check_dcs_officer_permission(self):
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def create(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can delete user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class OrphanageViewSet(viewsets.ModelViewSet):
    """ViewSet for managing orphanages - DCS Officers only for create/delete"""
    queryset = Orphanage.objects.all()
    serializer_class = OrphanageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def check_dcs_officer_permission(self):
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def list(self, request, *args, **kwargs):
        user_profile = getattr(request.user, 'profile', None)
        if not (request.user.is_staff or self.check_dcs_officer_permission() or 
                (user_profile and user_profile.role == 'orphanage_admin')):
            return Response(
                {'detail': 'Only DCS Officers can view orphanages'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        user_profile = getattr(request.user, 'profile', None)
        if not (request.user.is_staff or self.check_dcs_officer_permission() or 
                (user_profile and user_profile.role == 'orphanage_admin')):
            return Response(
                {'detail': 'Only DCS Officers can view orphanage details'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create orphanages'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        user_profile = getattr(request.user, 'profile', None)
        is_orphanage_admin = user_profile and user_profile.role == 'orphanage_admin'
        orphanage_id = kwargs.get('pk')
        
        if request.user.is_staff or self.check_dcs_officer_permission():
            return super().update(request, *args, **kwargs)
        
        if is_orphanage_admin and user_profile.orphanage_id == int(orphanage_id):
            return super().update(request, *args, **kwargs)
        
        return Response(
            {'detail': 'You can only update your own orphanage information'},
            status=status.HTTP_403_FORBIDDEN
        )

    def partial_update(self, request, *args, **kwargs):
        user_profile = getattr(request.user, 'profile', None)
        is_orphanage_admin = user_profile and user_profile.role == 'orphanage_admin'
        orphanage_id = kwargs.get('pk')
        
        if request.user.is_staff or self.check_dcs_officer_permission():
            return super().partial_update(request, *args, **kwargs)
        
        if is_orphanage_admin and user_profile.orphanage_id == int(orphanage_id):
            return super().partial_update(request, *args, **kwargs)
        
        return Response(
            {'detail': 'You can only update your own orphanage information'},
            status=status.HTTP_403_FORBIDDEN
        )

    def destroy(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can delete orphanages'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class SocialWorkerRegistryViewSet(viewsets.ModelViewSet):
    """DCS-managed registry of verified social workers."""
    queryset = SocialWorkerRegistry.objects.select_related('assigned_orphanage', 'added_by', 'registered_user').all()
    serializer_class = SocialWorkerRegistrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def check_dcs_officer_permission(self):
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def list(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can view the social worker registry'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can view registry entries'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can add social workers to the registry'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(added_by=self.request.user)

    def update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can update registry entries'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can update registry entries'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officers can remove registry entries'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class UserListAPIView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_view(request):
    logger.info(f"Login attempt received")
    logger.info(f"  Request data: {request.data}")
    logger.info(f"  Request method: {request.method}")
    logger.info(f"  Content-Type: {request.META.get('CONTENT_TYPE')}")
    
    username = request.data.get('username')
    password = request.data.get('password')
    
    logger.info(f"  Username: {username}")
    logger.info(f"  Password: {'*' * len(password) if password else 'None'}")
    
    # Validate that username and password are provided
    if not username or not password:
        logger.warning(f"  Missing credentials - username: {bool(username)}, password: {bool(password)}")
        return Response(
            {'detail': 'Missing username or password', 'received': {'username': username, 'password': bool(password)}},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = authenticate(request, username=username, password=password)
    logger.info(f"  Auth result: {user}")
    
    if user is not None:
        token, _ = Token.objects.get_or_create(user=user)
        logger.info(f"  Login successful for user: {user.username}")
        return Response({'token': token.key, 'user': UserWithProfileSerializer(user).data})
    
    logger.warning(f"  Login failed - Invalid credentials for username: {username}")
    return Response({'detail': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_social_worker_view(request):
    """
    Verified social worker self-registration.
    Validates against the DCS Social Worker Registry before creating an account.
    """
    serializer = SocialWorkerRegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data
    registry_entry = data['registry_entry']

    with transaction.atomic():
        user = User.objects.create_user(
            username=data['username'],
            password=data['password'],
            email=registry_entry.email,
            first_name=registry_entry.first_name,
            last_name=registry_entry.last_name,
        )
        UserProfile.objects.create(
            user=user,
            role=Role.SOCIAL_WORKER,
            orphanage=registry_entry.assigned_orphanage,
            staff_number=registry_entry.staff_number,
            id_number=registry_entry.id_number,
            is_verified=True,
        )
        registry_entry.is_registered = True
        registry_entry.registered_user = user
        registry_entry.save()

    return Response({
        'message': 'Account created successfully. You can now log in.',
        'user': UserWithProfileSerializer(user).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def current_user_view(request):
    """Return the authenticated user tied to the current token."""
    return Response({'user': UserWithProfileSerializer(request.user).data}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def onboard_orphanage_view(request):
    """
    DCS-controlled orphanage onboarding.
    Creates an orphanage and its administrator account in a single transaction.
    Only DCS Officers can perform this action.
    """
    user_profile = getattr(request.user, 'profile', None)
    is_dcs = user_profile and user_profile.role == 'dcs_officer'
    if not (request.user.is_staff or is_dcs):
        return Response(
            {'detail': 'Only DCS Officers can onboard orphanages'},
            status=status.HTTP_403_FORBIDDEN
        )

    serializer = OrphanageOnboardingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    with transaction.atomic():
        orphanage = Orphanage.objects.create(
            name=data['orphanage_name'],
            registration_number=data.get('registration_number') or None,
            address=data.get('address', ''),
            county=data.get('county', ''),
            sub_county=data.get('sub_county', ''),
            phone=data.get('orphanage_phone', ''),
            email=data.get('orphanage_email', ''),
            contact_person=data.get('contact_person', ''),
            contact_phone=data.get('contact_phone', ''),
        )
        admin_user = User.objects.create_user(
            username=data['admin_username'],
            password=data['admin_password'],
            email=data['admin_email'],
            first_name=data['admin_first_name'],
            last_name=data['admin_last_name'],
        )
        UserProfile.objects.create(
            user=admin_user,
            role=Role.ORPHANAGE_ADMIN,
            orphanage=orphanage,
            phone=data.get('admin_phone', ''),
            id_number=data.get('admin_id_number', ''),
            is_verified=True,
        )

    return Response({
        'message': f'Orphanage "{orphanage.name}" onboarded successfully with admin account.',
        'orphanage': OrphanageSerializer(orphanage).data,
        'admin': UserWithProfileSerializer(admin_user).data,
    }, status=status.HTTP_201_CREATED)
