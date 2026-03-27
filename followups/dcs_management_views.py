"""
DCS Officer Management endpoints - for managing social workers, assignments, and partner administration
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db.models import Count, Q
from .models import SocialWorkerAssignment, FollowUpVisit
from .serializers import SocialWorkerAssignmentSerializer
from ChildPlacement.models import Child
from accounts.models import UserProfile
from accounts.permissions import get_user_profile
from django.contrib.auth.models import User
from placements.models import PlacementRequest
from notifications.models import Notification
from django.utils import timezone


class DCSOfficerManagementViewSet(viewsets.ViewSet):
    """DCS Officer management endpoints for system administration"""
    permission_classes = [permissions.IsAuthenticated]

    def _check_dcs_permission(self, request):
        """Verify user is a DCS Officer"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'dcs_officer':
            raise PermissionDenied("Only DCS Officers can access this endpoint")

    @action(detail=False, methods=['GET'])
    def unassigned_placed_children(self, request):
        """Get children in foster care placement with unassigned cases (no social worker follow-ups)"""
        self._check_dcs_permission(request)
        
        # Get placed children (in foster care)
        placed_children = Child.objects.filter(status='Placed')
        
        # Get children already assigned to social workers
        assigned_child_ids = SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .values_list('child_id', flat=True)\
            .distinct()
        
        # Unassigned placed children
        unassigned = placed_children.exclude(id__in=assigned_child_ids)
        
        # Include placement request details
        placement_requests = PlacementRequest.objects.filter(
            child_id__in=unassigned.values_list('id', flat=True),
            status='Approved'
        ).select_related('child', 'family')
        
        from ChildPlacement.serializers import ChildSerializer
        from placements.serializers import PlacementRequestSerializer
        
        data = {
            'total_unassigned': unassigned.count(),
            'children': ChildSerializer(unassigned, many=True).data,
            'placement_details': PlacementRequestSerializer(placement_requests, many=True).data,
        }
        return Response(data)

    @action(detail=False, methods=['GET', 'POST'])
    def assign_case_to_worker(self, request):
        """Assign a child to a social worker"""
        self._check_dcs_permission(request)
        
        if request.method == 'GET':
            # Get all social worker assignments summary
            assignments =  SocialWorkerAssignment.objects.values('social_worker_name').annotate(
                count=Count('id'),
                active=Count('id', filter=Q(is_active=True))
            )
            return Response({
                'available_assignments': list(assignments)
            })
        
        # POST - create or update assignment
        child_id = request.data.get('child_id')
        worker_name = request.data.get('worker_name')  # Expected format: "First Last"
        
        if not child_id or not worker_name:
            return Response(
                {'error': 'child_id and worker_name required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            child = Child.objects.get(id=child_id)
        except Child.DoesNotExist:
            return Response(
                {'error': 'Child not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # End any existing active assignments for this child
        existing = SocialWorkerAssignment.objects.filter(child=child, is_active=True)
        existing.update(is_active=False)
        
        # Create new assignment
        assignment, created = SocialWorkerAssignment.objects.get_or_create(
            child=child,
            social_worker_name=worker_name,
            defaults={'is_active': True}
        )
        
        if not created:
            assignment.is_active = True
            assignment.save()
        
        # Try to find and notify the social worker
        try:
            # Split name to find user
            first_name, last_name = worker_name.split(maxsplit=1)
            user = User.objects.get(first_name=first_name, last_name=last_name)
            
            # Create notification
            Notification.objects.create(
                recipient=user,
                message=f"New assignment: {child.first_name} {child.last_name} has been assigned to you",
                sent_at=timezone.now()
            )
        except (ValueError, User.DoesNotExist):
            pass  # Silently continue if user not found
        
        return Response(
            {
                'status': 'assigned',
                'assignment': SocialWorkerAssignmentSerializer(assignment).data
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['GET'])
    def case_workload(self, request):
        """Get workload distribution across all social worker assignments"""
        self._check_dcs_permission(request)
        
        assignments = SocialWorkerAssignment.objects\
            .values('social_worker_name')\
            .annotate(
                total_cases=Count('id'),
                active_cases=Count('id', filter=Q(is_active=True)),
                pending_visits=Count('child__followupvisit', filter=Q(child__followupvisit__status__ne='Completed'))
            )\
            .order_by('-active_cases')
        
        return Response({
            'total_social_workers': len(list(assignments)),
            'workload_distribution': list(assignments)
        })

    @action(detail=False, methods=['POST'])
    def set_followup_deadline(self, request):
        """DCS Officer sets follow-up visit deadline"""
        self._check_dcs_permission(request)
        
        visit_id = request.data.get('visit_id')
        new_deadline = request.data.get('deadline_date')
        
        if not visit_id or not new_deadline:
            return Response(
                {'error': 'visit_id and deadline_date required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = FollowUpVisit.objects.get(id=visit_id)
        except FollowUpVisit.DoesNotExist:
            return Response(
                {'error': 'Follow-up visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Store deadline in metadata or notes field (since we might not have a dedicated deadline field yet)
        old_notes = visit.notes or ''
        if 'DEADLINE:' not in old_notes:
            visit.notes = f"{old_notes}\nDEADLINE: {new_deadline}"
            visit.save()
        
        # Notify the assigned social worker
        sw_assignments = SocialWorkerAssignment.objects.filter(child=visit.child, is_active=True)
        for assignment in sw_assignments:
            try:
                # Find user by name
                first_name, last_name = assignment.social_worker_name.split(maxsplit=1)
                worker_user = User.objects.get(first_name=first_name, last_name=last_name)
                
                Notification.objects.create(
                    recipient=worker_user,
                    message=f"Follow-up deadline set to {new_deadline} for {visit.child.first_name}",
                    sent_at=timezone.now()
                )
            except (ValueError, User.DoesNotExist):
                pass
        
        return Response(
            {
                'status': 'deadline_set',
                'visit_id': visit.id,
                'deadline': new_deadline
            }
        )

    @action(detail=False, methods=['POST'])
    def send_overdue_notifications(self, request):
        """Send notifications to social workers about overdue cases"""
        self._check_dcs_permission(request)
        
        # Get all assignments with pending visits
        pending_assignments = SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .annotate(
                pending_count=Count('child__followupvisit', filter=Q(child__followupvisit__status__ne='Completed'))
            )\
            .filter(pending_count__gt=0)\
            .distinct()
        
        sent_count = 0
        for assignment in pending_assignments:
            try:
                # Find user by name
                first_name, last_name = assignment.social_worker_name.split(maxsplit=1)
                worker_user = User.objects.get(first_name=first_name, last_name=last_name)
                
                # Check if already notified today
                today = timezone.now().date()
                already_notified = Notification.objects\
                    .filter(
                        recipient=worker_user,
                        created_at__date=today
                    ).exists()
                
                if not already_notified:
                    Notification.objects.create(
                        recipient=worker_user,
                        message=f"⚠️ You have {assignment.pending_count} pending follow-up visits. Please complete them.",
                        sent_at=timezone.now()
                    )
                    sent_count += 1
            except (ValueError, User.DoesNotExist):
                pass
        
        return Response({
            'status': 'notifications_sent',
            'workers_notified': sent_count
        })

    @action(detail=False, methods=['GET', 'POST'])
    def manage_partner_admins(self, request):
        """View and manage partner orphanage admins"""
        self._check_dcs_permission(request)
        
        if request.method == 'GET':
            # List all partner orphanage admins
            admins = UserProfile.objects\
                .filter(role='orphanage_admin')\
                .select_related('user', 'orphanage')\
                .values(
                    'id',
                    'user__id',
                    'user__first_name',
                    'user__last_name',
                    'user__email',
                    'orphanage__name',
                    'orphanage__id'
                )
            
            return Response({
                'total_admins': len(list(admins)),
                'admins': list(admins)
            })
        
        # POST - add new orphanage admin
        user_id = request.data.get('user_id')
        orphanage_id = request.data.get('orphanage_id')
        
        if not user_id or not orphanage_id:
            return Response(
                {'error': 'user_id and orphanage_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(id=user_id)
            from ChildPlacement.models import Orphanage
            orphanage = Orphanage.objects.get(id=orphanage_id)
        except (User.DoesNotExist, Orphanage.DoesNotExist):
            return Response(
                {'error': 'User or Orphanage not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create profile if not exists
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'orphanage_admin',
                'orphanage': orphanage
            }
        )
        
        if not created:
            profile.role = 'orphanage_admin'
            profile.orphanage = orphanage
            profile.save()
        
        # Notify the admin
        Notification.objects.create(
            recipient=user,
            message=f"You have been assigned as Orphanage Admin for {orphanage.name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {
                'status': 'admin_added',
                'user': {
                    'id': user.id,
                    'name': user.get_full_name(),
                    'email': user.email,
                    'orphanage': orphanage.name
                }
            },
            status=status.HTTP_201_CREATED
        )



class DCSOfficerManagementViewSet(viewsets.ViewSet):
    """DCS Officer management endpoints for system administration"""
    permission_classes = [permissions.IsAuthenticated]

    def _check_dcs_permission(self, request):
        """Verify user is a DCS Officer"""
        user_profile = get_user_profile(request.user)
        if not user_profile or user_profile.role != 'dcs_officer':
            raise PermissionDenied("Only DCS Officers can access this endpoint")

    @action(detail=False, methods=['GET'])
    def unassigned_cases(self, request):
        """Get children under foster care with no assigned social worker (Placement listing)"""
        self._check_dcs_permission(request)
        
        # Get placed children (in foster care)
        placed_children = Child.objects.filter(status='Placed')
        
        # Get children assigned to social workers
        assigned_child_ids = SocialWorkerAssignment.objects\
            .filter(is_active=True)\
            .values_list('child_id', flat=True)
        
        # Unassigned placed children
        unassigned = placed_children.exclude(id__in=assigned_child_ids)
        
        # Include placement request details
        placement_requests = PlacementRequest.objects.filter(
            child_id__in=unassigned.values_list('id', flat=True),
            status='Approved'
        ).select_related('child', 'family')
        
        from ChildPlacement.serializers import ChildSerializer
        from placements.serializers import PlacementRequestSerializer
        
        data = {
            'total_unassigned': unassigned.count(),
            'children': ChildSerializer(unassigned, many=True).data,
            'placement_details': PlacementRequestSerializer(placement_requests, many=True).data,
        }
        return Response(data)

    @action(detail=False, methods=['GET', 'POST'])
    def assign_case(self, request):
        """Assign or reassign a child to a social worker"""
        self._check_dcs_permission(request)
        
        if request.method == 'GET':
            # Get available social workers
            workers = SocialWorker.objects.all().values('id', 'user__first_name', 'user__last_name')
            return Response({
                'available_workers': list(workers)
            })
        
        # POST - create assignment
        child_id = request.data.get('child_id')
        worker_id = request.data.get('worker_id')
        
        if not child_id or not worker_id:
            return Response(
               {'error': 'child_id and worker_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            child = Child.objects.get(id=child_id)
            worker = SocialWorker.objects.get(id=worker_id)
        except (Child.DoesNotExist, SocialWorker.DoesNotExist):
            return Response(
                {'error': 'Child or Social Worker not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # End any existing active assignments for this child
        existing = SocialWorkerAssignment.objects.filter(child=child, is_active=True)
        existing.update(is_active=False)
        
        # Create new assignment
        assignment, created = SocialWorkerAssignment.objects.get_or_create(
            child=child,
            social_worker=worker,
            defaults={'is_active': True}
        )
        
        if not created:
            assignment.is_active = True
            assignment.save()
        
        from notifications.models import Notification
        from django.utils import timezone
        
        # Notify the social worker
        Notification.objects.create(
            recipient=worker.user,
            message=f"New assignment: {child.first_name} {child.last_name} has been assigned to you",
            sent_at=timezone.now()
        )
        
        return Response(
            {
                'status': 'assigned',
                'assignment': SocialWorkerAssignmentSerializer(assignment).data
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['GET'])
    def social_workers_list(self, request):
        """Get all social workers with their workload and performance metrics"""
        self._check_dcs_permission(request)
        
        from django.utils import timezone
        from datetime import timedelta
        
        today = timezone.now().date()
        workers = SocialWorker.objects.all()
        
        worker_data = []
        for worker in workers:
            active_cases = SocialWorkerAssignment.objects\
                .filter(social_worker=worker, is_active=True).count()
            
            total_assignments = SocialWorkerAssignment.objects\
                .filter(social_worker=worker).count()
            
            # Get overdue visits
            from followups.models import FollowUpVisit
            overdue_visits = FollowUpVisit.objects\
                .filter(
                    case__social_worker=worker,
                    status__in=['Scheduled', 'Missed'],
                    deadline_date__lt=today
                ).count()
            
            # Completion rate last 7 days
            visits_7_days = FollowUpVisit.objects.filter(
                case__social_worker=worker,
                updated_at__gte=timezone.now() - timedelta(days=7)
            )
            completion_rate = 0
            if visits_7_days.count() > 0:
                completed = visits_7_days.filter(status='Completed').count()
                completion_rate = int((completed / visits_7_days.count()) * 100)
            
            worker_data.append({
                'id': worker.id,
                'name': worker.user.get_full_name(),
                'email': worker.user.email,
                'phone': worker.phone if hasattr(worker, 'phone') else 'N/A',
                'active_cases': active_cases,
                'total_assignments': total_assignments,
                'overdue_visits': overdue_visits,
                'completion_rate_7_days': completion_rate,
            })
        
        return Response({
            'total_workers': len(worker_data),
            'workers': worker_data
        })

    @action(detail=False, methods=['GET', 'POST'])
    def partner_orphanage_admins(self, request):
        """View and manage partner orphanage admins"""
        self._check_dcs_permission(request)
        
        if request.method == 'GET':
            # List all partner orphanage admins
            admins = UserProfile.objects\
                .filter(role='orphanage_admin')\
                .select_related('user', 'orphanage')\
                .values(
                    'id',
                    'user__id',
                    'user__first_name',
                    'user__last_name',
                    'user__email',
                    'orphanage__name',
                    'orphanage__id'
                )
            
            return Response({
                'total_admins': len(list(admins)),
                'admins': list(admins)
            })
        
        # POST - add new orphanage admin
        user_id = request.data.get('user_id')
        orphanage_id = request.data.get('orphanage_id')
        
        if not user_id or not orphanage_id:
            return Response(
                {'error': 'user_id and orphanage_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(id=user_id)
            from ChildPlacement.models import Orphanage
            orphanage = Orphanage.objects.get(id=orphanage_id)
        except (User.DoesNotExist, Orphanage.DoesNotExist):
            return Response(
                {'error': 'User or Orphanage not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create profile if not exists
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'orphanage_admin',
                'orphanage': orphanage
            }
        )
        
        if not created and profile.role != 'orphanage_admin':
            profile.role = 'orphanage_admin'
            profile.orphanage = orphanage
            profile.save()
        
        from notifications.models import Notification
        from django.utils import timezone
        
        # Notify the admin
        Notification.objects.create(
            recipient=user,
            message=f"You have been assigned as Orphanage Admin for {orphanage.name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {
                'status': 'admin_added',
                'user': {
                    'id': user.id,
                    'name': user.get_full_name(),
                    'email': user.email,
                    'orphanage': orphanage.name
                }
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['POST'])
    def set_followup_deadline(self, request):
        """DCS Officer sets follow-up visit deadline"""
        self._check_dcs_permission(request)
        
        from followups.models import FollowUpVisit
        
        visit_id = request.data.get('visit_id')
        new_deadline = request.data.get('deadline_date')
        
        if not visit_id or not new_deadline:
            return Response(
                {'error': 'visit_id and deadline_date required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = FollowUpVisit.objects.get(id=visit_id)
        except FollowUpVisit.DoesNotExist:
            return Response(
                {'error': 'Follow-up visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        visit.deadline_date = new_deadline
        visit.save()
        
        # Notify the assigned social worker
        from notifications.models import Notification
        from django.utils import timezone
        
        Notification.objects.create(
            recipient=visit.case.social_worker.user,
            message=f"Follow-up visit deadline updated to {new_deadline} for {visit.case.child.first_name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {
                'status': 'deadline_updated',
                'visit_id': visit.id,
                'new_deadline': new_deadline
            }
        )

    @action(detail=False, methods=['POST'])
    def send_overdue_reminders(self, request):
        """Send reminders to social workers about overdue follow-up visits"""
        self._check_dcs_permission(request)
        
        from followups.models import FollowUpVisit
        from notifications.models import Notification
        from django.utils import timezone
        
        today = timezone.now().date()
        overdue_visits = FollowUpVisit.objects\
            .filter(
                status__in=['Scheduled', 'Missed'],
                deadline_date__lt=today
            )\
            .select_related('case__social_worker__user')\
            .distinct('case__social_worker')
        
        sent_count = 0
        for visit in overdue_visits:
            worker_user = visit.case.social_worker.user
            
            #  Check if already notified today
            already_notified = Notification.objects\
                .filter(
                    recipient=worker_user,
                    message__icontains='overdue',
                    created_at__date=today
                ).exists()
            
            if not already_notified:
                Notification.objects.create(
                    recipient=worker_user,
                    message=f"⚠️ You have overdue follow-up visits. Please complete them as soon as possible.",
                    sent_at=timezone.now()
                )
                sent_count += 1
        
        return Response({
            'status': 'reminders_sent',
            'workers_notified': sent_count
        })
