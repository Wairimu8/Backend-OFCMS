from rest_framework import viewsets, permissions, status
from .models import FosterFamily, PlacementRequest, PlacementHistory
from .serializers import FosterFamilySerializer, PlacementRequestSerializer, PlacementHistorySerializer
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone


class FosterFamilyViewSet(viewsets.ModelViewSet):
    queryset = FosterFamily.objects.all()
    serializer_class = FosterFamilySerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can create foster families")
        serializer.save()

    def perform_update(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can update foster families")
        serializer.save()


class PlacementRequestViewSet(viewsets.ModelViewSet):
    queryset = PlacementRequest.objects.select_related('child', 'family').all()
    serializer_class = PlacementRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can create placement requests")
        serializer.save(requested_by=self.request.user)

    def perform_update(self, serializer):
        instance = serializer.save()
        user_profile = getattr(self.request.user, 'profile', None)
        # DCS Officer approves/rejects requests
        if instance.status in ('Approved', 'Rejected') and not instance.reviewed_by:
            if not (user_profile and user_profile.role == 'dcs_officer'):
                raise PermissionDenied("Only DCS Officer can approve/reject placements")
            instance.reviewed_by = self.request.user
            instance.reviewed_date = timezone.now()
            instance.save()


class PlacementHistoryViewSet(viewsets.ModelViewSet):
    queryset = PlacementHistory.objects.select_related('child', 'family').all()
    serializer_class = PlacementHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can record placement history")
        serializer.save(placed_by=self.request.user)
