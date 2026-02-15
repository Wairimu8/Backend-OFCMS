from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Child, PlacementCase, HealthRecord, EducationDetail, PlacementDocument, CaseHistory
from .serializers import (
    ChildSerializer, PlacementCaseSerializer, HealthRecordSerializer,
    EducationDetailSerializer, PlacementDocumentSerializer, CaseHistorySerializer
)


class ChildViewSet(viewsets.ModelViewSet):
    queryset = Child.objects.all()
    serializer_class = ChildSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        # Only admins can create child records
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can create child records")
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        # Only admins can update
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can update child records")
        serializer.save()


class PlacementCaseViewSet(viewsets.ModelViewSet):
    queryset = PlacementCase.objects.prefetch_related('history').all()
    serializer_class = PlacementCaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can create placement cases")
        serializer.save()


class HealthRecordViewSet(viewsets.ModelViewSet):
    queryset = HealthRecord.objects.all()
    serializer_class = HealthRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        allowed_roles = ['orphanage_admin', 'social_worker']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Admin or Social Worker can add health records")
        serializer.save()


class EducationDetailViewSet(viewsets.ModelViewSet):
    queryset = EducationDetail.objects.all()
    serializer_class = EducationDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (self.request.user.is_staff or (user_profile and user_profile.role == 'orphanage_admin')):
            raise PermissionDenied("Only Admin can add education details")
        serializer.save()


class PlacementDocumentViewSet(viewsets.ModelViewSet):
    queryset = PlacementDocument.objects.all()
    serializer_class = PlacementDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        allowed_roles = ['orphanage_admin', 'social_worker']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Admin or Social Worker can upload documents")
        serializer.save(uploaded_by=self.request.user)


class CaseHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CaseHistory.objects.all()
    serializer_class = CaseHistorySerializer
    permission_classes = [permissions.IsAuthenticated]
