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
from placements.models import PlacementRequest
from accounts.models import Orphanage
from accounts.permissions import get_user_profile
from followups.models import SocialWorkerAssignment


class ChildViewSet(viewsets.ModelViewSet):
    serializer_class = ChildSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter children based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS Officers and staff see all children
        if self.request.user.is_staff or (user_profile and user_profile.role == 'dcs_officer'):
            return Child.objects.all()
        
        # Orphanage admins see only their orphanage's children
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return Child.objects.filter(orphanage=orphanage)
            return Child.objects.none()
        
        # Social workers see ONLY children assigned to them for follow-up
        if user_profile and user_profile.role == 'social_worker':
            assigned_children = SocialWorkerAssignment.objects.filter(
                social_worker=self.request.user,
                is_active=True
            ).values_list('child_id', flat=True)
            return Child.objects.filter(id__in=assigned_children)
        
        # Deny access for unknown roles
        return Child.objects.none()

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
        if not self.is_authorized(self.request.user):
            raise PermissionDenied("Only Admin, Orphanage Admin, or DCS Officer can update child records")
        
        child = self.get_object()
        user_profile = get_user_profile(self.request.user)
        
        # Check if child is in active placement (can't edit unless DCS)
        if hasattr(child, 'placement_case'):
            case = child.placement_case
            if case.case_status in ['In Progress', 'Closed'] and not (user_profile and user_profile.role == 'dcs_officer') and not self.request.user.is_staff:
                raise PermissionDenied("Cannot edit child record after placement has started. Only DCS Officers can modify records in active placements.")
        
        # Orphanage admins can only edit their own orphanage's children
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if child.orphanage != orphanage:
                raise PermissionDenied("You can only edit children from your own orphanage")
        
        serializer.save()

    def perform_destroy(self, instance):
        user_profile = get_user_profile(self.request.user)
        
        # Check if child has placement request or history
        if hasattr(instance, 'placement_requests') and instance.placement_requests.exists():
            raise PermissionDenied("Cannot delete child with placement requests")
        
        if hasattr(instance, 'placement_history') and instance.placement_history.exists():
            raise PermissionDenied("Cannot delete child with placement history")
        
        # Orphanage admins can only delete from their own orphanage
        if user_profile and user_profile.role == 'orphanage_admin':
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
        
        return PlacementCase.objects.prefetch_related('history').all()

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
        
        # Orphanage admins see only their orphanage's children's health records
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return HealthRecord.objects.filter(child__orphanage=orphanage)
            return HealthRecord.objects.none()
        
        return HealthRecord.objects.all()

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
        
        # Orphanage admins see only their orphanage's children's education records
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return EducationDetail.objects.filter(child__orphanage=orphanage)
            return EducationDetail.objects.none()
        
        return EducationDetail.objects.all()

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
        
        # Social workers see all documents
        return qs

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
        
        # Orphanage admins see only their orphanage's case history
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return CaseHistory.objects.filter(placement_case__child__orphanage=orphanage)
            return CaseHistory.objects.none()
        
        return CaseHistory.objects.all()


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
            # Exclude children who have been placed, adopted, or transferred
            total_children = Child.objects.filter(orphanage=orphanage).exclude(status__in=['Placed', 'Adopted', 'Transferred']).count()
            active_children = Child.objects.filter(orphanage=orphanage, status='Active').count()
            placed_children = Child.objects.filter(orphanage=orphanage, status='Placed').count()
            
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
            
            # Incomplete records - children missing key documents or information
            children_needing_attention = []
            for child in Child.objects.filter(orphanage=orphanage):
                missing_items = []
                
                # Check for missing biodata
                if not child.birth_certificate or not child.national_id:
                    missing_items.append('identification_documents')
                
                # Check for missing health records
                if not child.health_records.exists():
                    missing_items.append('health_records')
                
                # Check for missing education details
                if not hasattr(child, 'education_detail'):
                    missing_items.append('education_details')
                
                # Check for missing placement case
                if not hasattr(child, 'placement_case'):
                    missing_items.append('placement_case')
                
                if missing_items:
                    children_needing_attention.append({
                        'child_id': child.id,
                        'child_name': f"{child.first_name} {child.last_name}",
                        'registration_number': child.registration_number,
                        'missing_items': missing_items
                    })
            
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
                    'placed': placed_children,
                },
                'placement_requests': {
                    'pending': pending_requests,
                    'approved': approved_requests,
                    'rejected': rejected_requests,
                    'submitted_to_dcs': submitted_requests,
                    'total': placement_requests.count(),
                },
                'adoption_applications': {
                    'draft': draft_adoptions,
                    'submitted': submitted_adoptions,
                    'approved': approved_adoptions,
                    'completed': completed_adoptions,
                    'total': adoption_apps.count(),
                },
                'foster_families': {
                    'total_registered': total_families,
                    'approved': approved_families,
                    'active_placements': active_placements,
                },
                'records_needing_attention': {
                    'count': len(children_needing_attention),
                    'children': children_needing_attention[:10],  # Limit to 10 for performance
                },
                'recent_activities': recent_activities[:10]  # Show 10 most recent activities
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
