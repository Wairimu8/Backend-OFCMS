"""
Generated API endpoints for DCS Officer and Social Worker dashboards 
with comprehensive metrics, workload management, and role-based filtering
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from django.db.models import Count, Q
from datetime import timedelta
from .models import SocialWorkerAssignment, FollowUpVisit, CaseNote
from .serializers import FollowUpVisitSerializer, CaseNoteSerializer
from ChildPlacement.models import Child, Orphanage
from placements.models import FosterFamily, PlacementRequest, AdoptionApplication, PlacementHistory
from accounts.models import UserProfile
from accounts.permissions import get_user_profile
from django.contrib.auth.models import User


class RoleDashboardViewSet(viewsets.ViewSet):
    """Unified dashboard endpoint for DCS and Social Worker roles"""
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['GET'])
    def dcs_dashboard(self, request):
        """Get DCS Officer dashboard - system-wide oversight metrics"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'dcs_officer':
            return Response(
                {'error': 'Only DCS Officers can access this dashboard'},
                status=status.HTTP_403_FORBIDDEN
            )

        today = timezone.now().date()
        
        # System-wide statistics
        total_children = Child.objects.count()
        total_orphanages = Orphanage.objects.count()
        total_assignments = SocialWorkerAssignment.objects.filter(is_active=True).count()
        
        # Child distribution
        children_in_care = Child.objects.exclude(status__in=['Adopted', 'Transferred']).count()
        children_placed = Child.objects.filter(status='Placed').count()
        children_awaiting = Child.objects.exclude(status__in=['Placed', 'Adopted', 'Transferred']).count()
        
        # Placement metrics
        pending_placements = PlacementRequest.objects.filter(status='Pending').count()
        approved_placements = PlacementRequest.objects.filter(status='Approved').count()
        active_placements = PlacementHistory.objects.filter(end_date__isnull=True).count()
        
        # Adoption metrics  
        adoption_draft = AdoptionApplication.objects.filter(status='Draft').count()
        adoption_submitted = AdoptionApplication.objects.filter(status='Submitted').count()
        adoption_approved = AdoptionApplication.objects.filter(status='Approved').count()
        adoption_completed = AdoptionApplication.objects.filter(status='Completed').count()
        
        # Follow-up metrics with overdue detection
        followup_total = FollowUpVisit.objects.count()
        followup_scheduled = FollowUpVisit.objects.filter(status='Scheduled').count()
        followup_overdue = FollowUpVisit.objects.filter(
            status__in=['Scheduled', 'Missed'],
            completed_date__isnull=True
        ).count()
        followup_completed_week = FollowUpVisit.objects.filter(
            status='Completed',
            completed_date__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        # Workload distribution
        assignment_counts = SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .values('social_worker_name')\
            .annotate(count=Count('id'))\
            .order_by('-count')[:10]
        
        # Critical alerts
        alerts = []
        if followup_overdue > 0:
            alerts.append({
                'type': 'warning',
                'title': 'Overdue Follow-up Visits',
                'count': followup_overdue,
                'message': f'{followup_overdue} follow-up visits need attention'
            })
        if pending_placements > 0:
            alerts.append({
                'type': 'info',
                'title': 'Pending Placement Requests',
                'count': pending_placements,
                'message': f'{pending_placements} requests awaiting approval'
            })
        
        return Response({
            'role': 'dcs_officer',
            'system_overview': {
                'total_children': total_children,
                'total_orphanages': total_orphanages,
                'active_assignments': total_assignments,
                'foster_families': FosterFamily.objects.filter(approved=True).count(),
            },
            'children_distribution': {
                'in_care': children_in_care,
                'placed': children_placed,
                'awaiting_placement': children_awaiting,
                'adopted': Child.objects.filter(status='Adopted').count(),
            },
            'placement_metrics': {
                'pending_requests': pending_placements,
                'approved_requests': approved_placements,
                'active_placements': active_placements,
            },
            'adoption_metrics': {
                'draft_applications': adoption_draft,
                'submitted_applications': adoption_submitted,
                'approved_applications': adoption_approved,
                'completed_adoptions': adoption_completed,
            },
            'followup_metrics': {
                'total_visits': followup_total,
                'scheduled': followup_scheduled,
                'overdue': followup_overdue,
                'completed_last_7_days': followup_completed_week,
            },
            'worker_caseload': list(assignment_counts),
            'alerts': alerts,
        })

    @action(detail=False, methods=['GET'])
    def social_worker_dashboard(self, request):
        """Get Social Worker personalized dashboard"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'social_worker':
            return Response(
                {'error': 'Only Social Workers can access this dashboard'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get assignments for this social worker
        sw_name = f"{request.user.first_name} {request.user.last_name}"
        my_assignments = SocialWorkerAssignment.objects.filter(social_worker_name=sw_name)
        
        if not my_assignments.exists():
            return Response(
                {'error': 'No assignments found for this social worker'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.now().date()
        
        # Personal workload
        active_cases = my_assignments.filter(is_active=True).count()
        total_assigned = my_assignments.count()
        
        # Follow-up visits for this worker
        my_visits = FollowUpVisit.objects.filter(child__socialworkerassignment__social_worker_name=sw_name)
        visits_scheduled = my_visits.filter(status='Scheduled').count()
        visits_overdue = my_visits.exclude(status='Completed').count()
        visits_completed_week = my_visits.filter(
            status='Completed',
            completed_date__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        # Assigned children
        assigned_child_ids = my_assignments.values_list('child_id', flat=True)
        children_in_care = Child.objects.filter(id__in=assigned_child_ids).exclude(status__in=['Adopted', 'Transferred'])
        
        children_summary = {
            'total_assigned': children_in_care.count(),
            'in_foster_care': children_in_care.filter(status='Placed').count(),
            'awaiting_placement': children_in_care.exclude(status='Placed').count(),
        }
        
        # Recent case notes
        recent_notes = CaseNote.objects.filter(
            child__id__in=assigned_child_ids
        ).order_by('-created_at')[:5]
        
        # Overdue visits that need attention
        overdue_visits = my_visits.exclude(status='Completed').order_by('scheduled_date')[:5]
        
        # Alerts for the social worker
        alerts = []
        if visits_overdue > 0:
            alerts.append({
                'type': 'error',
                'title': 'Follow-up Visits Needing Completion',
                'count': visits_overdue,
                'message': f'{visits_overdue} visits still need to be completed'
            })
        
        return Response({
            'role': 'social_worker',
            'worker': {
                'name': sw_name,
                'email': request.user.email,
            },
            'workload': {
                'active_cases': active_cases,
                'total_assigned': total_assigned,
            },
            'followup_visits': {
                'scheduled': visits_scheduled,
                'pending_completion': visits_overdue,
                'completed_last_7_days': visits_completed_week,
            },
            'children_summary': children_summary,
            'recent_case_notes': CaseNoteSerializer(recent_notes, many=True).data,
            'pending_visits': FollowUpVisitSerializer(overdue_visits, many=True).data,
            'alerts': alerts,
        })


class EnhancedFollowUpVisitViewSet(viewsets.ModelViewSet):
    """Enhanced follow-up visit management with overdue tracking"""
    serializer_class = FollowUpVisitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter based on user role"""
        user_profile = get_user_profile(self.request.user)
        if not user_profile:
            return FollowUpVisit.objects.none()

        queryset = FollowUpVisit.objects.all()
        
        if user_profile.role == 'social_worker':
            # Social workers see only their assignments' visits
            sw_name = f"{self.request.user.first_name} {self.request.user.last_name}"
            queryset = queryset.filter(child__socialworkerassignment__social_worker_name=sw_name)
        elif user_profile.role != 'dcs_officer':
            # Only DCS officers can see all visits
            return FollowUpVisit.objects.none()
        
        return queryset

    @action(detail=False, methods=['GET'])
    def pending_completion(self, request):
        """Get all visits not yet marked as completed"""
        queryset = self.get_queryset().exclude(status='Completed').order_by('scheduled_date')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })

    def perform_update(self, serializer):
        """Allow social workers to update their own visits"""
        user_profile = get_user_profile(self.request.user)
        
        if user_profile and user_profile.role == 'social_worker':
            # Social workers can only update their own assignments
            sw_name = f"{self.request.user.first_name} {self.request.user.last_name}"
            if serializer.instance.child.socialworkerassignment_set.filter(social_worker_name=sw_name).exists():
                serializer.save()
            else:
                raise PermissionDenied("You can only update your own assignments")
        else:
            serializer.save()



class RoleDashboardViewSet(viewsets.ViewSet):
    """Unified dashboard endpoint for DCS and Social Worker roles"""
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=['GET'])
    def dcs_dashboard(self, request):
        """Get DCS Officer dashboard - system-wide oversight metrics"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'dcs_officer':
            return Response(
                {'error': 'Only DCS Officers can access this dashboard'},
                status=status.HTTP_403_FORBIDDEN
            )

        today = timezone.now().date()
        
        # System-wide statistics
        total_children = Child.objects.count()
        total_orphanages = Orphanage.objects.count()
        total_workers = SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .values('social_worker')\
            .distinct().count()
        
        # Child distribution
        children_in_care = Child.objects.exclude(status__in=['Adopted', 'Transferred']).count()
        children_placed = Child.objects.filter(status='Placed').count()
        children_awaiting = Child.objects.exclude(status__in=['Placed', 'Adopted', 'Transferred']).count()
        
        # Placement metrics
        pending_placements = PlacementRequest.objects.filter(status='Pending').count()
        approved_placements = PlacementRequest.objects.filter(status='Approved').count()
        active_placements = PlacementHistory.objects.filter(end_date__isnull=True).count()
        
        # Adoption metrics  
        adoption_draft = AdoptionApplication.objects.filter(status='Draft').count()
        adoption_submitted = AdoptionApplication.objects.filter(status='Submitted').count()
        adoption_approved = AdoptionApplication.objects.filter(status='Approved').count()
        adoption_completed = AdoptionApplication.objects.filter(status='Completed').count()
        
        # Follow-up metrics with overdue detection
        followup_total = FollowUpVisit.objects.count()
        followup_scheduled = FollowUpVisit.objects.filter(status='Scheduled').count()
        followup_overdue = FollowUpVisit.objects.filter(
            status__in=['Scheduled', 'Missed'],
            deadline_date__lt=today
        ).count()
        followup_completed_week = FollowUpVisit.objects.filter(
            status='Completed',
            updated_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        # Workload distribution - social workers with most overdue visits
        worker_load = list(
            SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .values('social_worker__user__id', 'social_worker__user__first_name', 'social_worker__user__last_name')\
            .annotate(
                case_count=Count('id'),
                overdue_visits=Count(
                    'visits',
                    filter=Q(visits__status__in=['Scheduled', 'Missed'], visits__deadline_date__lt=today)
                )
            )\
            .order_by('-overdue_visits')[:10]
        )
        
        # Critical alerts
        alerts = []
        if followup_overdue > 0:
            alerts.append({
                'type': 'warning',
                'title': 'Overdue Follow-up Visits',
                'count': followup_overdue,
                'message': f'{followup_overdue} follow-up visits past deadline'
            })
        if pending_placements > 0:
            alerts.append({
                'type': 'info',
                'title': 'Pending Placement Requests',
                'count': pending_placements,
                'message': f'{pending_placements} requests awaiting approval'
            })
        
        return Response({
            'role': 'dcs_officer',
            'system_overview': {
                'total_children': total_children,
                'total_orphanages': total_orphanages,
                'active_social_workers': total_workers,
                'foster_families': FosterFamily.objects.filter(approved=True).count(),
            },
            'children_distribution': {
                'in_care': children_in_care,
                'placed': children_placed,
                'awaiting_placement': children_awaiting,
                'adopted': Child.objects.filter(status='Adopted').count(),
            },
            'placement_metrics': {
                'pending_requests': pending_placements,
                'approved_requests': approved_placements,
                'active_placements': active_placements,
            },
            'adoption_metrics': {
                'draft_applications': adoption_draft,
                'submitted_applications': adoption_submitted,
                'approved_applications': adoption_approved,
                'completed_adoptions': adoption_completed,
            },
            'followup_metrics': {
                'total_visits': followup_total,
                'scheduled': followup_scheduled,
                'overdue': followup_overdue,
                'completed_last_7_days': followup_completed_week,
            },
            'worker_workload': worker_load,
            'alerts': alerts,
        })

    @action(detail=False, methods=['GET'])
    def social_worker_dashboard(self, request):
        """Get Social Worker personalized dashboard"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'social_worker':
            return Response(
                {'error': 'Only Social Workers can access this dashboard'},
                status=status.HTTP_403_FORBIDDEN
            )

        social_worker = SocialWorker.objects.filter(user=request.user).first()
        if not social_worker:
            return Response(
                {'error': 'Social Worker profile not found'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.now().date()
        
        # Personal workload
        active_cases = SocialWorkerAssignment.objects.filter(
            social_worker=social_worker,
            is_active=True
        ).count()
        
        total_assigned = SocialWorkerAssignment.objects.filter(
            social_worker=social_worker
        ).count()
        
        # Follow-up visits for this worker
        my_visits = FollowUpVisit.objects.filter(case__social_worker=social_worker)
        visits_scheduled = my_visits.filter(status='Scheduled').count()
        visits_overdue = my_visits.filter(
            status__in=['Scheduled', 'Missed'],
            deadline_date__lt=today
        ).count()
        visits_due_week = my_visits.filter(
            status='Scheduled',
            deadline_date__range=[today, today + timedelta(days=7)]
        ).count()
        visits_completed_week = my_visits.filter(
            status='Completed',
            updated_at__gte=timezone.now() - timedelta(days=7)
        ).count()
        
        # Assigned children
        assigned_children = SocialWorkerAssignment.objects.filter(
            social_worker=social_worker,
            is_active=True
        ).values_list('child', flat=True)
        
        children_in_care = Child.objects.filter(id__in=assigned_children).exclude(status__in=['Adopted', 'Transferred'])
        children_summary = {
            'total_assigned': children_in_care.count(),
            'in_foster_care': children_in_care.filter(status='Placed').count(),
            'awaiting_placement': children_in_care.exclude(status='Placed').count(),
        }
        
        # Recent case notes
        recent_notes = CaseNote.objects.filter(
            child__id__in=assigned_children
        ).order_by('-created_at')[:5]
        
        # Overdue visits that need attention
        overdue_visits = my_visits.filter(
            status__in=['Scheduled', 'Missed'],
            deadline_date__lt=today
        ).select_related('case__child').order_by('deadline_date')[:5]
        
        # Alerts for the social worker
        alerts = []
        if visits_overdue > 0:
            alerts.append({
                'type': 'error',
                'title': 'Overdue Follow-up Visits',
                'count': visits_overdue,
                'message': f'{visits_overdue} visits are overdue. Action required!'
            })
        if visits_due_week > 0:
            alerts.append({
                'type': 'warning',
                'title': 'Upcoming Visits',
                'count': visits_due_week,
                'message': f'{visits_due_week} visits due this week'
            })
        
        return Response({
            'role': 'social_worker',
            'worker': {
                'name': social_worker.user.get_full_name(),
                'id': social_worker.id,
                'email': social_worker.user.email,
            },
            'workload': {
                'active_cases': active_cases,
                'total_assigned': total_assigned,
            },
            'followup_visits': {
                'scheduled': visits_scheduled,
                'overdue': visits_overdue,
                'due_this_week': visits_due_week,
                'completed_last_7_days': visits_completed_week,
            },
            'children_summary': children_summary,
            'recent_case_notes': CaseNoteSerializer(recent_notes, many=True).data,
            'overdue_visits': FollowUpVisitSerializer(overdue_visits, many=True).data,
            'alerts': alerts,
        })

    @action(detail=False, methods=['GET'])
    def followup_stats(self, request):
        """Get detailed follow-up visit statistics"""
        user_profile = get_user_profile(request.user)
        if not user_profile:
            return Response({'error': 'User profile not found'}, status=status.HTTP_400_BAD_REQUEST)

        today = timezone.now().date()
        
        if user_profile.role == 'social_worker':
            social_worker = SocialWorker.objects.filter(user=request.user).first()
            if not social_worker:
                return Response({'error': 'Social Worker profile not found'}, status=status.HTTP_400_BAD_REQUEST)
            
            visits_query = FollowUpVisit.objects.filter(case__social_worker=social_worker)
        elif user_profile.role == 'dcs_officer':
            visits_query = FollowUpVisit.objects.all()
        else:
            return Response({'error': 'Insufficient permissions'}, status=status.HTTP_403_FORBIDDEN)

        stats = {
            'by_status': {
                'scheduled': visits_query.filter(status='Scheduled').count(),
                'completed': visits_query.filter(status='Completed').count(),
                'missed': visits_query.filter(status='Missed').count(),
                'overdue': visits_query.filter(status__in=['Scheduled', 'Missed'], deadline_date__lt=today).count(),
            },
            'by_deadline': {
                'overdue': visits_query.filter(deadline_date__lt=today).exclude(status='Completed').count(),
                'due_today': visits_query.filter(deadline_date=today).exclude(status='Completed').count(),
                'due_7_days': visits_query.filter(deadline_date__range=[today+timedelta(days=1), today+timedelta(days=7)]).count(),
                'due_30_days': visits_query.filter(deadline_date__range=[today+timedelta(days=8), today+timedelta(days=30)]).count(),
            },
            'completion_rate': {
                'completion_rate_30_days': 0,
                'completion_rate_7_days': 0,
            }
        }
        
        # Calculate completion rates
        visits_last_7 = visits_query.filter(updated_at__gte=timezone.now() - timedelta(days=7))
        if visits_last_7.count() > 0:
            completed_7 = visits_last_7.filter(status='Completed').count()
            stats['completion_rate']['completion_rate_7_days'] = int((completed_7 / visits_last_7.count()) * 100)
        
        visits_last_30 = visits_query.filter(updated_at__gte=timezone.now() - timedelta(days=30))
        if visits_last_30.count() > 0:
            completed_30 = visits_last_30.filter(status='Completed').count()
            stats['completion_rate']['completion_rate_30_days'] = int((completed_30 / visits_last_30.count()) * 100)
        
        return Response(stats)


# Update FollowUpVisitViewSet to include new endpoints
class EnhancedFollowUpVisitViewSet(viewsets.ModelViewSet):
    """Enhanced follow-up visit management with overdue tracking"""
    serializer_class = FollowUpVisitSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter based on user role"""
        user_profile = get_user_profile(self.request.user)
        if not user_profile:
            return FollowUpVisit.objects.none()

        queryset = FollowUpVisit.objects.select_related('case')
        
        if user_profile.role == 'social_worker':
            # Social workers see only their visits
            social_worker = SocialWorker.objects.filter(user=self.request.user).first()
            if not social_worker:
                return FollowUpVisit.objects.none()
            queryset = queryset.filter(case__social_worker=social_worker)
        elif user_profile.role != 'dcs_officer':
            # Only DCS officers can see all visits; others see none
            return FollowUpVisit.objects.none()
        
        return queryset

    @action(detail=False, methods=['GET'])
    def overdue_list(self, request):
        """Get all overdue visits for the user"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(
            status__in=['Scheduled', 'Missed'],
            deadline_date__lt=today
        ).order_by('deadline_date')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })

    @action(detail=False, methods=['GET'])
    def due_soon(self, request):
        """Get visits due in the next 7 days"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(
            status='Scheduled',
            deadline_date__range=[today, today + timedelta(days=7)]
        ).order_by('deadline_date')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'results': serializer.data
        })

    def perform_update(self, serializer):
        """Allow social workers to update their own visits"""
        user_profile = get_user_profile(self.request.user)
        
        if user_profile and user_profile.role == 'social_worker':
            # Social workers can only update their own visits
            social_worker = SocialWorker.objects.filter(user=self.request.user).first()
            if not social_worker or serializer.instance.case.social_worker != social_worker:
                raise PermissionDenied("You can only update your own assignments")
        
        serializer.save()

