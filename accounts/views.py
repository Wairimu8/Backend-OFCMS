from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .serializers import UserSerializer, UserProfileSerializer, UserWithProfileSerializer
from .models import UserProfile
from .permissions import RolePermission


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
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
