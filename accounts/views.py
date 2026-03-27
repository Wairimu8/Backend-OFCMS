from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .serializers import UserSerializer, UserProfileSerializer, UserWithProfileSerializer, OrphanageSerializer
from .models import UserProfile, Orphanage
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
        """Check if user is DCS Officer (System Custodian)"""
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def create(self, request, *args, **kwargs):
        """DCS Officers and Django admins can create users"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        """DCS Officers and Django admins can update users"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """DCS Officers and Django admins can partially update users"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user accounts'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """DCS Officers and Django admins can delete users"""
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
        """Check if user is DCS Officer (System Custodian)"""
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def create(self, request, *args, **kwargs):
        """DCS Officers and Django admins can create profiles"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        """DCS Officers and Django admins can update profiles"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """DCS Officers and Django admins can partially update profiles"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can update user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """DCS Officers and Django admins can delete profiles"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can delete user profiles'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class OrphanageViewSet(viewsets.ModelViewSet):
    """ViewSet for managing orphanages - DCS Officers only"""
    queryset = Orphanage.objects.all()
    serializer_class = OrphanageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def check_dcs_officer_permission(self):
        """Check if user is DCS Officer (System Custodian)"""
        user_profile = getattr(self.request.user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def list(self, request, *args, **kwargs):
        """DCS Officers and Orphanage Admins can view orphanages"""
        user_profile = getattr(request.user, 'profile', None)
        if not (request.user.is_staff or self.check_dcs_officer_permission() or 
                (user_profile and user_profile.role == 'orphanage_admin')):
            return Response(
                {'detail': 'Only DCS Officers can view orphanages'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """DCS Officers and Orphanage Admins can retrieve orphanage details"""
        user_profile = getattr(request.user, 'profile', None)
        if not (request.user.is_staff or self.check_dcs_officer_permission() or 
                (user_profile and user_profile.role == 'orphanage_admin')):
            return Response(
                {'detail': 'Only DCS Officers can view orphanage details'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """Only DCS Officers and Django admins can create orphanages"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can create orphanages'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        """DCS Officers, Django admins, and orphanage admins can update their own orphanage"""
        user_profile = getattr(request.user, 'profile', None)
        is_orphanage_admin = user_profile and user_profile.role == 'orphanage_admin'
        orphanage_id = kwargs.get('pk')
        
        # Allow if DCS Officer or Admin
        if request.user.is_staff or self.check_dcs_officer_permission():
            return super().update(request, *args, **kwargs)
        
        # Allow orphanage admin to update only their own orphanage
        if is_orphanage_admin and user_profile.orphanage_id == int(orphanage_id):
            return super().update(request, *args, **kwargs)
        
        return Response(
            {'detail': 'You can only update your own orphanage information'},
            status=status.HTTP_403_FORBIDDEN
        )

    def partial_update(self, request, *args, **kwargs):
        """DCS Officers, Django admins, and orphanage admins can partially update their own orphanage"""
        user_profile = getattr(request.user, 'profile', None)
        is_orphanage_admin = user_profile and user_profile.role == 'orphanage_admin'
        orphanage_id = kwargs.get('pk')
        
        # Allow if DCS Officer or Admin
        if request.user.is_staff or self.check_dcs_officer_permission():
            return super().partial_update(request, *args, **kwargs)
        
        # Allow orphanage admin to partially update only their own orphanage
        if is_orphanage_admin and user_profile.orphanage_id == int(orphanage_id):
            return super().partial_update(request, *args, **kwargs)
        
        return Response(
            {'detail': 'You can only update your own orphanage information'},
            status=status.HTTP_403_FORBIDDEN
        )

    def destroy(self, request, *args, **kwargs):
        """Only DCS Officers and Django admins can delete orphanages"""
        if not (request.user.is_staff or self.check_dcs_officer_permission()):
            return Response(
                {'detail': 'Only DCS Officer or Administrator can delete orphanages'},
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
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(request, username=username, password=password)
    if user is not None:
        token, _ = Token.objects.get_or_create(user=user)
        # return nested profile with role, phone etc
        return Response({'token': token.key, 'user': UserWithProfileSerializer(user).data})
    return Response({'detail': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email')
    first_name = request.data.get('first_name')
    last_name = request.data.get('last_name')
    role = request.data.get('role')

    if not username or not password:
        return Response({'detail': 'username and password required'}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=username).exists():
        return Response({'detail': 'username taken'}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(username=username, password=password, email=email, first_name=first_name, last_name=last_name)
    profile = UserProfile.objects.create(user=user, role=role)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key, 'user': UserWithProfileSerializer(user).data})
