from rest_framework import viewsets, permissions, status
from .models import FollowUpVisit, WelfareAssessment, SocialWorkerAssignment, CaseNote
from .serializers import FollowUpVisitSerializer, WelfareAssessmentSerializer, SocialWorkerAssignmentSerializer, CaseNoteSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from ChildPlacement.models import Child


class SocialWorkerAssignmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing social worker case assignments - DCS officers only"""
    queryset = SocialWorkerAssignment.objects.select_related('child', 'social_worker', 'assigned_by').all()
    serializer_class = SocialWorkerAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """DCS officers see all assignments, social workers see only their own"""
        user_profile = getattr(self.request.user, 'profile', None)
        
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        
        if user_profile and user_profile.role == 'social_worker':
            return self.queryset.filter(social_worker=self.request.user, is_active=True)
        
        return SocialWorkerAssignment.objects.none()

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can assign social workers")
        serializer.save(assigned_by=self.request.user)

    def perform_update(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can update assignments")
        serializer.save()

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a social worker assignment"""
        assignment = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can deactivate assignments")
        
        assignment.is_active = False
        assignment.save()
        
        return Response(
            {'status': 'Assignment deactivated', 'assignment': SocialWorkerAssignmentSerializer(assignment).data},
            status=status.HTTP_200_OK
        )


class CaseNoteViewSet(viewsets.ModelViewSet):
    """ViewSet for managing case notes"""
    queryset = CaseNote.objects.select_related('child', 'created_by').all()
    serializer_class = CaseNoteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter case notes based on user role and assignment"""
        queryset = self.queryset
        user_profile = getattr(self.request.user, 'profile', None)
        
        # DCS officers see all notes
        if user_profile and user_profile.role == 'dcs_officer':
            return queryset
        
        # Social workers see notes only for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return queryset.filter(child_id__in=assigned_children)
        
        return CaseNote.objects.none()

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        child_id = self.request.data.get('child')
        
        # Only social workers and DCS officers can create notes
        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            raise PermissionDenied("Only Social Worker or DCS Officer can create case notes")
        
        # Social workers can only create notes for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assignment = SocialWorkerAssignment.objects.filter(
                child_id=child_id,
                social_worker=self.request.user,
                is_active=True
            ).exists()
            if not assignment:
                raise PermissionDenied("You can only add notes to your assigned cases")
        
        serializer.save(created_by=self.request.user)


class FollowUpVisitViewSet(viewsets.ModelViewSet):
    queryset = FollowUpVisit.objects.select_related('child', 'social_worker', 'scheduled_by').all()
    serializer_class = FollowUpVisitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter follow-up visits based on user role and assignment"""
        queryset = self.queryset
        user_profile = getattr(self.request.user, 'profile', None)
        
        # DCS officers see all visits
        if user_profile and user_profile.role == 'dcs_officer':
            return queryset
        
        # Social workers see visits only for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return queryset.filter(child_id__in=assigned_children)
        
        # Orphanage admins should not see follow-up data
        return FollowUpVisit.objects.none()

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        child_id = self.request.data.get('child')
        
        # Only DCS officers and social workers can schedule visits
        if not (user_profile and user_profile.role in ['dcs_officer', 'social_worker']):
            raise PermissionDenied("Only DCS Officer or Social Worker can schedule visits")
        
        # Social workers can only schedule for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assignment = SocialWorkerAssignment.objects.filter(
                child_id=child_id,
                social_worker=self.request.user,
                is_active=True
            ).exists()
            if not assignment:
                raise PermissionDenied("You can only schedule visits for your assigned cases")
        
        serializer.save(scheduled_by=self.request.user, social_worker=self.request.user if user_profile and user_profile.role == 'social_worker' else None)

    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        visit = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        
        # Check if social worker is assigned to this case
        if user_profile and user_profile.role == 'social_worker':
            assignment = SocialWorkerAssignment.objects.filter(
                child=visit.child,
                social_worker=request.user,
                is_active=True
            ).exists()
            if not assignment:
                raise PermissionDenied("You can only mark complete visits for your assigned cases")
        
        allowed_roles = ['social_worker', 'dcs_officer']
        if not (request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Social Worker or DCS Officer can mark visit complete")
        
        visit.status = 'Completed'
        visit.completed_date = timezone.now().date()
        visit.save()
        return Response(FollowUpVisitSerializer(visit).data, status=status.HTTP_200_OK)


class WelfareAssessmentViewSet(viewsets.ModelViewSet):
    queryset = WelfareAssessment.objects.select_related('visit', 'assessor').all()
    serializer_class = WelfareAssessmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter assessments based on user role and assignment"""
        queryset = self.queryset
        user_profile = getattr(self.request.user, 'profile', None)
        
        # DCS officers see all assessments
        if user_profile and user_profile.role == 'dcs_officer':
            return queryset
        
        # Social workers see assessments only for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return queryset.filter(visit__child_id__in=assigned_children)
        
        return WelfareAssessment.objects.none()

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        visit_id = self.request.data.get('visit')
        
        # Only social workers and DCS officers can create assessments
        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            raise PermissionDenied("Only Social Worker or DCS Officer can create assessments")
        
        # Social workers can only create assessments for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            try:
                visit = FollowUpVisit.objects.get(id=visit_id)
                assignment = SocialWorkerAssignment.objects.filter(
                    child=visit.child,
                    social_worker=self.request.user,
                    is_active=True
                ).exists()
                if not assignment:
                    raise PermissionDenied("You can only create assessments for your assigned cases")
            except FollowUpVisit.DoesNotExist:
                raise PermissionDenied("Visit not found")
        
        serializer.save(assessor=self.request.user)
