from rest_framework import viewsets, permissions, status
from .models import FollowUpVisit, WelfareAssessment, SocialWorkerAssignment, CaseNote, CaseRisk, CaseAccessLog
from .serializers import FollowUpVisitSerializer, WelfareAssessmentSerializer, SocialWorkerAssignmentSerializer, CaseNoteSerializer, CaseRiskSerializer, CaseAccessLogSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from django.contrib.auth.models import User
from ChildPlacement.models import Child
from accounts.permissions import user_has_role, get_user_profile
from notifications.models import Notification
import logging

logger = logging.getLogger(__name__)


class SocialWorkerAssignmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing social worker case assignments - DCS officers only"""
    queryset = SocialWorkerAssignment.objects.select_related('child', 'social_worker', 'assigned_by').all()
    serializer_class = SocialWorkerAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """DCS officers see all assignments, social workers see only their own"""
        user_profile = get_user_profile(self.request.user)
        
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        
        if user_profile and user_profile.role == 'social_worker':
            return self.queryset.filter(social_worker=self.request.user, is_active=True)
        
        return SocialWorkerAssignment.objects.none()

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        has_role = user_has_role(self.request.user, 'dcs_officer')
        
        logger.info(f"Assignment creation attempt - User: {self.request.user.username}, Profile: {user_profile}, Role: {user_profile.role if user_profile else 'None'}, Has DCS Role: {has_role}")
        
        if not has_role:
            role = user_profile.role if user_profile else 'unknown'
            logger.warning(f"User {self.request.user.username} (role: {role}) attempted to create assignment without permission")
            raise PermissionDenied("Only DCS Officer can assign social workers")
        
        serializer.save(assigned_by=self.request.user)

        # Notify the assigned social worker
        assigned_sw = serializer.instance.social_worker
        child = serializer.instance.child
        if assigned_sw:
            Notification.objects.create(
                recipient=assigned_sw,
                title="New Case Assignment",
                message=(
                    f"You have been assigned to a new case: "
                    f"{child.first_name} {child.last_name}. "
                    f"Please review the case details and schedule a follow-up visit."
                ),
                sent_at=timezone.now()
            )

    def perform_update(self, serializer):
        user_profile = get_user_profile(self.request.user)
        has_role = user_has_role(self.request.user, 'dcs_officer')
        
        logger.info(f"Assignment update attempt - User: {self.request.user.username}, Profile: {user_profile}, Role: {user_profile.role if user_profile else 'None'}, Has DCS Role: {has_role}")
        
        if not has_role:
            role = user_profile.role if user_profile else 'unknown'
            logger.warning(f"User {self.request.user.username} (role: {role}) attempted to update assignment without permission")
            raise PermissionDenied("Only DCS Officer can update assignments")
        serializer.save()

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a social worker assignment"""
        if not user_has_role(request.user, 'dcs_officer'):
            user_profile = get_user_profile(request.user)
            role = user_profile.role if user_profile else 'unknown'
            logger.warning(f"User {request.user.username} (role: {role}) attempted to deactivate assignment without permission")
            raise PermissionDenied("Only DCS Officer can deactivate assignments")
        
        assignment = self.get_object()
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
        user_profile = get_user_profile(self.request.user)
        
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
        user_profile = get_user_profile(self.request.user)
        child_id = self.request.data.get('child')
        
        # Only social workers and DCS officers can create notes
        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            logger.warning(f"User {self.request.user.username} (role: {user_profile.role if user_profile else 'unknown'}) attempted to create case note without permission")
            raise PermissionDenied("Only Social Worker or DCS Officer can create case notes")
        
        # Social workers can only create notes for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assignment = SocialWorkerAssignment.objects.filter(
                child_id=child_id,
                social_worker=self.request.user,
                is_active=True
            ).exists()
            if not assignment:
                logger.warning(f"User {self.request.user.username} attempted to create note for unassigned child {child_id}")
                raise PermissionDenied("You can only add notes to your assigned cases")
        
        serializer.save(created_by=self.request.user)


class FollowUpVisitViewSet(viewsets.ModelViewSet):
    queryset = FollowUpVisit.objects.select_related('child', 'social_worker', 'scheduled_by').all()
    serializer_class = FollowUpVisitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter follow-up visits based on user role and assignment"""
        queryset = self.queryset
        user_profile = get_user_profile(self.request.user)
        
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
        user_profile = get_user_profile(self.request.user)
        child_id = self.request.data.get('child')
        
        # Only DCS officers and social workers can schedule visits
        if not (user_profile and user_profile.role in ['dcs_officer', 'social_worker']):
            logger.warning(f"User {self.request.user.username} (role: {user_profile.role if user_profile else 'unknown'}) attempted to schedule visit without permission")
            raise PermissionDenied("Only DCS Officer or Social Worker can schedule visits")
        
        # Social workers can only schedule for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assignment = SocialWorkerAssignment.objects.filter(
                child_id=child_id,
                social_worker=self.request.user,
                is_active=True
            ).exists()
            if not assignment:
                logger.warning(f"User {self.request.user.username} attempted to schedule visit for unassigned child {child_id}")
                raise PermissionDenied("You can only schedule visits for your assigned cases")
        
        serializer.save(scheduled_by=self.request.user, social_worker=self.request.user if user_profile and user_profile.role == 'social_worker' else None)

        # If a DCS officer scheduled the visit, notify the assigned social worker
        if user_profile and user_profile.role == 'dcs_officer':
            visit = serializer.instance
            child = visit.child
            # Find the active social worker assigned to this child
            assignment = SocialWorkerAssignment.objects.filter(
                child=child, is_active=True
            ).select_related('social_worker').first()
            if assignment and assignment.social_worker:
                Notification.objects.create(
                    recipient=assignment.social_worker,
                    title="Follow-Up Visit Scheduled",
                    message=(
                        f"A follow-up visit has been scheduled for "
                        f"{child.first_name} {child.last_name} "
                        f"on {visit.scheduled_date}. Please prepare your visit report."
                    ),
                    sent_at=timezone.now()
                )

    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        """Mark a follow-up visit as completed - ONLY social workers can do this"""
        visit = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only social workers can mark visits complete
        if not (user_profile and user_profile.role == 'social_worker'):
            logger.warning(f"User {request.user.username} (role: {user_profile.role if user_profile else 'unknown'}) attempted to mark visit complete - DCS officers cannot do this")
            raise PermissionDenied("Only Social Workers can mark visits as complete")
        
        # Social worker must be assigned to this case
        assignment = SocialWorkerAssignment.objects.filter(
            child=visit.child,
            social_worker=request.user,
            is_active=True
        ).exists()
        if not assignment:
            logger.warning(f"User {request.user.username} attempted to mark complete visit for unassigned case")
            raise PermissionDenied("You can only mark complete visits for your assigned cases")
        
        visit.status = 'Completed'
        visit.social_worker = request.user  # Set the social worker if not already set
        visit.completed_date = timezone.now().date()
        visit.save()

        # Notify all DCS officers that the visit has been completed
        from accounts.models import UserProfile
        dcs_user_ids = UserProfile.objects.filter(role='dcs_officer').values_list('user_id', flat=True)
        for officer in User.objects.filter(id__in=dcs_user_ids):
            Notification.objects.create(
                recipient=officer,
                title="Follow-Up Visit Completed",
                message=(
                    f"Social worker {request.user.get_full_name() or request.user.username} "
                    f"completed a follow-up visit for "
                    f"{visit.child.first_name} {visit.child.last_name} "
                    f"on {visit.completed_date}."
                ),
                sent_at=timezone.now()
            )

        return Response(FollowUpVisitSerializer(visit).data, status=status.HTTP_200_OK)


class WelfareAssessmentViewSet(viewsets.ModelViewSet):
    queryset = WelfareAssessment.objects.select_related('visit', 'assessor').all()
    serializer_class = WelfareAssessmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter assessments based on user role and assignment"""
        queryset = self.queryset
        user_profile = get_user_profile(self.request.user)
        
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
        user_profile = get_user_profile(self.request.user)
        visit_id = self.request.data.get('visit')
        
        # Only social workers and DCS officers can create assessments
        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            logger.warning(f"User {self.request.user.username} (role: {user_profile.role if user_profile else 'unknown'}) attempted to create assessment without permission")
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
                    logger.warning(f"User {self.request.user.username} attempted to create assessment for unassigned case")
                    raise PermissionDenied("You can only create assessments for your assigned cases")
            except FollowUpVisit.DoesNotExist:
                logger.warning(f"Visit {visit_id} not found when creating assessment")
                raise PermissionDenied("Visit not found")
        
        serializer.save(assessor=self.request.user)


class CaseRiskViewSet(viewsets.ModelViewSet):
    """ViewSet for managing identified risks in child cases"""
    queryset = CaseRisk.objects.select_related('child', 'created_by').all()
    serializer_class = CaseRiskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter risks based on user role and assignment"""
        queryset = self.queryset
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all risks
        if user_profile and user_profile.role == 'dcs_officer':
            return queryset
        
        # Social workers see risks only for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return queryset.filter(child_id__in=assigned_children)
        
        return CaseRisk.objects.none()

    def perform_create(self, serializer):
        """Only social workers and DCS officers can flag risks"""
        user_profile = get_user_profile(self.request.user)
        
        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            logger.warning(f"User {self.request.user.username} attempted to flag risk without permission")
            raise PermissionDenied("Only Social Workers or DCS Officers can flag risks")
        
        # Social workers can only flag risks for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            child_id = self.request.data.get('child')
            try:
                assignment = SocialWorkerAssignment.objects.filter(
                    child_id=child_id,
                    social_worker=self.request.user,
                    is_active=True
                ).exists()
                if not assignment:
                    logger.warning(f"User {self.request.user.username} attempted to flag risk for unassigned case")
                    raise PermissionDenied("You can only flag risks for your assigned cases")
            except Exception as e:
                logger.error(f"Error checking assignment for risk flagging: {str(e)}")
                raise PermissionDenied("Unable to verify case assignment")
        
        serializer.save(created_by=self.request.user)
        
        # Notify DCS officers when a high or critical risk is flagged
        risk_level = serializer.instance.risk_level
        if risk_level in ('High', 'Critical'):
            from accounts.models import UserProfile
            dcs_user_ids = UserProfile.objects.filter(role='dcs_officer').values_list('user_id', flat=True)
            child = serializer.instance.child
            risk_type = serializer.instance.risk_type
            for officer in User.objects.filter(id__in=dcs_user_ids):
                Notification.objects.create(
                    recipient=officer,
                    title=f"{risk_level} Risk Flagged",
                    message=(
                        f"A {risk_level.lower()} risk has been flagged: '{risk_type}' "
                        f"for {child.first_name} {child.last_name}. Immediate attention may be required."
                    ),
                    sent_at=timezone.now()
                )

    def perform_update(self, serializer):
        """Log risk status changes"""
        instance = self.get_object()
        old_status = instance.status
        new_status = serializer.validated_data.get('status', old_status)
        
        if old_status != new_status and new_status == 'Resolved':
            serializer.save(resolved_date=timezone.now())
        else:
            serializer.save()


class CaseAccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing case access audit logs - read-only for compliance"""
    queryset = CaseAccessLog.objects.select_related('user', 'child').all()
    serializer_class = CaseAccessLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter access logs based on user role and assignment"""
        queryset = self.queryset
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all access logs
        if user_profile and user_profile.role == 'dcs_officer':
            return queryset
        
        # Social workers see logs only for their assigned cases
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return queryset.filter(child_id__in=assigned_children)
        
        # Other roles cannot view access logs
        return CaseAccessLog.objects.none()

