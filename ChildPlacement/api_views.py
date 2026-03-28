from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta

from .models import Child, PlacementCase, HealthRecord, EducationDetail, PlacementDocument, CaseHistory
from .serializers import (
    ChildSerializer, PlacementCaseSerializer, HealthRecordSerializer,
    EducationDetailSerializer, PlacementDocumentSerializer, CaseHistorySerializer
)
from placements.models import PlacementRequest, PlacementHistory, AdoptionHistory
from accounts.models import Orphanage
from accounts.permissions import get_user_profile
from followups.models import SocialWorkerAssignment, FollowUpVisit, CaseNote


class ChildViewSet(viewsets.ModelViewSet):
    serializer_class = ChildSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter children based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS Officers and staff see all children
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            qs = Child.objects.all()
        
        # Orphanage admins see only their orphanage's children
        elif user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                qs = Child.objects.filter(orphanage=orphanage)
            else:
                return Child.objects.none()
        
        # Social workers see ONLY children assigned to them or linked via follow-ups/notes
        elif user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            visit_ids = FollowUpVisit.objects.filter(
                social_worker=self.request.user
            ).values_list('child_id', flat=True)
            note_ids = CaseNote.objects.filter(
                created_by=self.request.user
            ).values_list('child_id', flat=True)
            all_ids = set(assigned_ids) | set(visit_ids) | set(note_ids)
            qs = Child.objects.filter(id__in=all_ids)
        else:
            # Deny access for unknown roles
            return Child.objects.none()

        # Filter to only eligible children for placement/adoption forms
        if self.request.query_params.get('eligible_for_placement') == 'true':
            # Exclude children with ineligible statuses
            qs = qs.exclude(status__in=['Pending Placement', 'Placed', 'Inactive', 'Transferred', 'Adopted'])

            # Exclude children with active (non-terminal) placement requests
            children_with_active_requests = PlacementRequest.objects.filter(
                status__in=['Pending', 'Submitted to DCS', 'Approved']
            ).values_list('child_id', flat=True)
            qs = qs.exclude(id__in=children_with_active_requests)

            # Exclude children with active placement history (currently placed)
            children_actively_placed = PlacementHistory.objects.filter(
                end_date__isnull=True
            ).values_list('child_id', flat=True)
            qs = qs.exclude(id__in=children_actively_placed)

            # Exclude children who have been adopted
            children_adopted = AdoptionHistory.objects.values_list('child_id', flat=True)
            qs = qs.exclude(id__in=children_adopted)

        return qs

    @staticmethod
    def is_authorized(user):
        """Check if user can manage child records (Admin, Orphanage Admin, or DCS Officer)"""
        user_profile = get_user_profile(user)
        return user.is_staff or (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer'])

    def perform_create(self, serializer):
        if not self.is_authorized(self.request.user):
            raise PermissionDenied("Only Admin, Orphanage Admin, or DCS Officer can create child records")
        
        # If orphanage admin, associate child with their orphanage
        user_profile = get_user_profile(self.request.user)
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if not orphanage:
                raise PermissionDenied("Orphanage admin must be associated with an orphanage")
            serializer.save(created_by=self.request.user, orphanage=orphanage)
        else:
            serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        child = self.get_object()
        user_profile = get_user_profile(self.request.user)
        role = user_profile.role if user_profile else None

        # Social workers, DCS officers, and admins can update child records
        allowed_roles = ['orphanage_admin', 'dcs_officer', 'social_worker']
        if not self.request.user.is_staff and role not in allowed_roles:
            raise PermissionDenied("You do not have permission to update child records.")

        # If child is pending placement, placed, or adopted, only social workers and DCS can edit
        if child.status in ('Pending Placement', 'Placed', 'Adopted'):
            if role == 'orphanage_admin':
                raise PermissionDenied(
                    f"Cannot edit a child record with status '{child.status}'. "
                    "Only assigned Social Workers and DCS Officers can update children in this state."
                )

        # Check if child is in active placement case
        if hasattr(child, 'placement_case'):
            case = child.placement_case
            if case.case_status in ['In Progress', 'Closed'] and role == 'orphanage_admin':
                raise PermissionDenied("Cannot edit child record after placement has started. Only Social Workers and DCS Officers can modify records in active placements.")

        # Orphanage admins can only edit their own orphanage's children
        if role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if child.orphanage != orphanage:
                raise PermissionDenied("You can only edit children from your own orphanage")

        serializer.save()

    def perform_destroy(self, instance):
        user_profile = get_user_profile(self.request.user)
        role = user_profile.role if user_profile else None

        # Only DCS officers and staff can delete placed/adopted/pending children
        if instance.status in ('Pending Placement', 'Placed', 'Adopted'):
            if not self.request.user.is_staff and role != 'dcs_officer':
                raise PermissionDenied(
                    f"Cannot delete a child record with status '{instance.status}'. "
                    "Only DCS Officers can delete children with active or completed placements."
                )

        # Check if child has placement request or history
        if hasattr(instance, 'placement_requests') and instance.placement_requests.exists():
            raise PermissionDenied("Cannot delete child with placement requests")
        
        if hasattr(instance, 'placement_history') and instance.placement_history.exists():
            raise PermissionDenied("Cannot delete child with placement history")
        
        # Orphanage admins can only delete from their own orphanage
        if role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if instance.orphanage != orphanage:
                raise PermissionDenied("You can only delete children from your own orphanage")
        
        instance.delete()


class PlacementCaseViewSet(viewsets.ModelViewSet):
    serializer_class = PlacementCaseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter placement cases based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS Officers and staff see all cases
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return PlacementCase.objects.prefetch_related('history').all()
        
        # Orphanage admins see only their orphanage's cases
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return PlacementCase.objects.filter(child__orphanage=orphanage).prefetch_related('history')
            return PlacementCase.objects.none()
        
        # Social workers see cases for their assigned children only
        if user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user, is_active=True
            ).values_list('child_id', flat=True)
            return PlacementCase.objects.filter(child_id__in=assigned_ids).prefetch_related('history')
        
        return PlacementCase.objects.none()

    @staticmethod
    def is_authorized(user):
        """Check if user can manage placement cases (Admin, Orphanage Admin, or DCS Officer)"""
        user_profile = get_user_profile(user)
        return user.is_staff or (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer'])

    def perform_create(self, serializer):
        if not self.is_authorized(self.request.user):
            raise PermissionDenied("Only Admin, Orphanage Admin, or DCS Officer can create placement cases")
        serializer.save()


class HealthRecordViewSet(viewsets.ModelViewSet):
    queryset = HealthRecord.objects.all()
    serializer_class = HealthRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter health records based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return HealthRecord.objects.all()
        
        # Orphanage admins see only their orphanage's children's health records
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return HealthRecord.objects.filter(child__orphanage=orphanage)
            return HealthRecord.objects.none()
        
        # Social workers see health records for their assigned children only
        if user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user, is_active=True
            ).values_list('child_id', flat=True)
            return HealthRecord.objects.filter(child_id__in=assigned_ids)
        
        return HealthRecord.objects.none()

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        allowed_roles = ['orphanage_admin', 'social_worker', 'dcs_officer']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Admin, Orphanage Admin, Social Worker, or DCS Officer can add health records")
        serializer.save()


class EducationDetailViewSet(viewsets.ModelViewSet):
    queryset = EducationDetail.objects.all()
    serializer_class = EducationDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter education records based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return EducationDetail.objects.all()
        
        # Orphanage admins see only their orphanage's children's education records
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return EducationDetail.objects.filter(child__orphanage=orphanage)
            return EducationDetail.objects.none()
        
        # Social workers see education details for their assigned children only
        if user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user, is_active=True
            ).values_list('child_id', flat=True)
            return EducationDetail.objects.filter(child_id__in=assigned_ids)
        
        return EducationDetail.objects.none()

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        allowed_roles = ['orphanage_admin', 'dcs_officer']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Admin, Orphanage Admin, or DCS Officer can add education details")
        serializer.save()


class PlacementDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = PlacementDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    # document types that are considered social-worker generated reports;
    # orphanage admins should never see or upload these
    _restricted_types = ['Welfare Report', 'Home Visit Report', 'Assessment Report']

    def get_queryset(self):
        """Filter documents based on user role and document type"""
        user_profile = get_user_profile(self.request.user)
        qs = PlacementDocument.objects.all()
        
        # DCS Officers can see all documents (system custodian oversight)
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return qs
        
        # Orphanage admins cannot see social worker reports and only their orphanage's docs
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            qs = qs.exclude(document_type__in=self._restricted_types)
            if orphanage:
                return qs.filter(child__orphanage=orphanage)
            return qs.none()
        
        # Social workers see documents for their assigned children only
        if user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user, is_active=True
            ).values_list('child_id', flat=True)
            return qs.filter(child_id__in=assigned_ids)
        
        return qs.none()

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        allowed_roles = ['orphanage_admin', 'social_worker', 'dcs_officer']
        if not (self.request.user.is_staff or (user_profile and user_profile.role in allowed_roles)):
            raise PermissionDenied("Only Admin, Orphanage Admin, Social Worker, or DCS Officer can upload documents")
        
        # enforce that admins cannot upload documents that are meant for social workers
        if user_profile and user_profile.role == 'orphanage_admin':
            doc_type = serializer.validated_data.get('document_type')
            if doc_type in self._restricted_types:
                raise PermissionDenied("Orphanage administrators cannot upload social worker reports")
        
        serializer.save()


class CaseHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CaseHistory.objects.all()
    serializer_class = CaseHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter case history based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return CaseHistory.objects.all()
        
        # Orphanage admins see only their orphanage's case history
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return CaseHistory.objects.filter(placement_case__child__orphanage=orphanage)
            return CaseHistory.objects.none()
        
        # Social workers see case history for their assigned children only
        if user_profile and user_profile.role == 'social_worker':
            assigned_ids = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user, is_active=True
            ).values_list('child_id', flat=True)
            return CaseHistory.objects.filter(placement_case__child_id__in=assigned_ids)
        
        return CaseHistory.objects.none()


class DashboardViewSet(viewsets.ViewSet):
    """Dashboard statistics for orphanage admins"""
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['GET'])
    def orphanage_summary(self, request):
        """Get enhanced dashboard summary for orphanage admin's dashboard"""
        from placements.models import FosterFamily, PlacementRequest, PlacementHistory, AdoptionApplication
        
        user_profile = get_user_profile(request.user)
        
        # Check if user has a profile
        if not user_profile:
            return Response(
                {'error': 'User profile not found. Please contact system administrator.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        is_orphanage_admin = user_profile.role == 'orphanage_admin'
        is_staff = request.user.is_staff
        
        if is_orphanage_admin:
            orphanage = user_profile.get_managed_orphanage()
            if not orphanage:
                return Response(
                    {'error': f'Orphanage admin profile not linked to any orphanage. Current role: {user_profile.role}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get statistics for this orphanage
            all_children = Child.objects.filter(orphanage=orphanage)
            total_children = all_children.count()
            active_children = all_children.filter(status='Active').count()
            pending_placement_children = all_children.filter(status='Pending Placement').count()
            placed_children = all_children.filter(status='Placed').count()
            adopted_children = all_children.filter(status='Adopted').count()
            
            # Placement requests statistics
            placement_requests = PlacementRequest.objects.filter(child__orphanage=orphanage)
            pending_requests = placement_requests.filter(status='Pending').count()
            approved_requests = placement_requests.filter(status='Approved').count()
            rejected_requests = placement_requests.filter(status='Rejected').count()
            submitted_requests = placement_requests.filter(status='Submitted to DCS').count()
            
            # Adoption applications statistics
            adoption_apps = AdoptionApplication.objects.filter(child__orphanage=orphanage)
            draft_adoptions = adoption_apps.filter(status='Draft').count()
            submitted_adoptions = adoption_apps.filter(status='Submitted').count()
            approved_adoptions = adoption_apps.filter(status='Approved').count()
            completed_adoptions = adoption_apps.filter(status='Completed').count()
            
            # Foster families statistics
            total_families = FosterFamily.objects.count()
            approved_families = FosterFamily.objects.filter(approved=True).count()
            active_placements = PlacementHistory.objects.filter(end_date__isnull=True).count()
            
            # Alerts: concise counts only
            incomplete_records_count = 0
            for child in all_children:
                if (not child.birth_certificate or not child.national_id
                        or not child.health_records.exists()
                        or not hasattr(child, 'education_detail')
                        or not hasattr(child, 'placement_case')):
                    incomplete_records_count += 1

            # Unread notifications for this user
            from notifications.models import Notification
            unread_notifications = Notification.objects.filter(
                recipient=request.user, read=False
            ).count()
            
            # Recent activities
            recent_requests = placement_requests.order_by('-requested_date')[:5]
            recent_activities = [
                {
                    'type': 'placement_request',
                    'status': req.status,
                    'child': f"{req.child.first_name} {req.child.last_name}",
                    'family': req.family.family_name,
                    'date': req.requested_date,
                    'id': req.id
                }
                for req in recent_requests
            ]
            
            recent_adoptions = adoption_apps.order_by('-created_at')[:3]
            for adoption in recent_adoptions:
                recent_activities.append({
                    'type': 'adoption_application',
                    'status': adoption.status,
                    'child': f"{adoption.child.first_name} {adoption.child.last_name}",
                    'family': adoption.family.family_name,
                    'date': adoption.created_at,
                    'id': adoption.id
                })
            
            # Sort by date, most recent first
            recent_activities.sort(key=lambda x: x['date'], reverse=True)
            
            return Response({
                'orphanage': {
                    'id': orphanage.id,
                    'name': orphanage.name,
                    'location': f"{orphanage.sub_county}, {orphanage.county}" if orphanage.sub_county and orphanage.county else orphanage.county or "N/A"
                },
                'children_summary': {
                    'total': total_children,
                    'active': active_children,
                    'pending_placement': pending_placement_children,
                    'placed': placed_children,
                    'adopted': adopted_children,
                },
                'placement_requests': {
                    'pending': pending_requests,
                    'approved': approved_requests,
                    'rejected': rejected_requests,
                    'submitted_to_dcs': submitted_requests,
                    'total': placement_requests.count(),
                },
                'alerts': {
                    'pending_approvals': pending_requests + submitted_requests,
                    'incomplete_records': incomplete_records_count,
                    'unread_notifications': unread_notifications,
                },
                'recent_activities': recent_activities[:5]
            })
        elif is_staff:
            # System admin dashboard - show all statistics
            from placements.models import FosterFamily, PlacementRequest, AdoptionApplication, PlacementHistory
            
            total_children = Child.objects.count()
            total_orphanages = Orphanage.objects.count()
            placement_requests = PlacementRequest.objects.all()
            adoption_apps = AdoptionApplication.objects.all()
            
            return Response({
                'system_overview': {
                    'total_children': total_children,
                    'total_orphanages': total_orphanages,
                    'total_foster_families': FosterFamily.objects.count(),
                    'approved_families': FosterFamily.objects.filter(approved=True).count(),
                    'active_placements': PlacementHistory.objects.filter(end_date__isnull=True).count(),
                },
                'placement_requests': {
                    'pending': placement_requests.filter(status='Pending').count(),
                    'approved': placement_requests.filter(status='Approved').count(),
                    'rejected': placement_requests.filter(status='Rejected').count(),
                    'submitted_to_dcs': placement_requests.filter(status='Submitted to DCS').count(),
                    'total': placement_requests.count(),
                },
                'adoption_applications': {
                    'draft': adoption_apps.filter(status='Draft').count(),
                    'submitted': adoption_apps.filter(status='Submitted').count(),
                    'under_review': adoption_apps.filter(status='Under Review').count(),
                    'approved': adoption_apps.filter(status='Approved').count(),
                    'completed': adoption_apps.filter(status='Completed').count(),
                    'total': adoption_apps.count(),
                }
            })
        else:
            return Response(
                {'error': f'User role "{user_profile.role}" does not have access to dashboard'},
                status=status.HTTP_403_FORBIDDEN
            )
