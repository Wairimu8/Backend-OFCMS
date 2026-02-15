from rest_framework import viewsets, permissions
from .models import FollowUpVisit, WelfareAssessment
from .serializers import FollowUpVisitSerializer, WelfareAssessmentSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone


class FollowUpVisitViewSet(viewsets.ModelViewSet):
    queryset = FollowUpVisit.objects.select_related('child').all()
    serializer_class = FollowUpVisitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        allowed_roles = ['social_worker', 'orphanage_admin']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Social Worker or Admin can schedule visits")
        serializer.save(scheduled_by=self.request.user)

    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        visit = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        allowed_roles = ['social_worker', 'dcs_officer', 'orphanage_admin']
        if not (request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Social Worker, DCS Officer, or Admin can mark visit complete")
        visit.status = 'Completed'
        visit.completed_date = timezone.now().date()
        visit.save()
        return Response({'status': 'completed'})


class WelfareAssessmentViewSet(viewsets.ModelViewSet):
    queryset = WelfareAssessment.objects.select_related('visit').all()
    serializer_class = WelfareAssessmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        allowed_roles = ['social_worker', 'dcs_officer']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Social Worker or DCS Officer can create assessments")
        serializer.save(assessor=self.request.user)
