"""
DCS Officer Dashboard Views
Handles DCS-specific features like deadline management, overdue tracking, and orphanage admin management
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from django.db.models import Q, Count, F
from datetime import timedelta, datetime
from .models import FollowUpVisit, SocialWorkerAssignment
from .serializers import FollowUpVisitSerializer, SocialWorkerAssignmentSerializer
from notifications.models import Notification
from ChildPlacement.models import Child
from accounts.models import UserProfile
from accounts.permissions import get_user_profile
from placements.models import PlacementRequest, FosterFamily
from django.contrib.auth.models import User


class DCSDashboardViewSet(viewsets.ViewSet):
    """Dashboard for DCS Officers with comprehensive case management"""
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Get DCS dashboard overview"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can access this dashboard")
        
        today = timezone.now().date()
        
        # Overdue visits
        overdue_visits = FollowUpVisit.objects.filter(
            status='Scheduled'
        ).filter(
            Q(deadline_date__lt=today) | Q(scheduled_date__lt=today, deadline_date__isnull=True)
        ).select_related('child', 'social_worker')
        
        # Visits scheduled for today
        scheduled_today = FollowUpVisit.objects.filter(
            scheduled_date=today,
            status='Scheduled'
        ).select_related('child', 'social_worker')
        
        # Visits scheduled for next week
        week_later = today + timedelta(days=7)
        scheduled_week = FollowUpVisit.objects.filter(
            scheduled_date__gte=today,
            scheduled_date__lt=week_later,
            status='Scheduled'
        ).exclude(scheduled_date=today).select_related('child', 'social_worker')
        
        # Incomplete placement cases
        pending_placements = PlacementRequest.objects.filter(
            status='Submitted to DCS'
        ).select_related('child', 'family')
        
        # Unassigned cases (children not yet placed)
        unassigned_cases = Child.objects.filter(
            status='Active',
            placement_status__isnull=True
        ).annotate(
            assignment_count=Count('socialworkerassignment', filter=Q(socialworkerassignment__is_active=True))
        ).filter(assignment_count=0)
        
        # Foster families pending approval
        pending_families = FosterFamily.objects.filter(approved=False).select_related('primary_contact')
        
        # Social workers overview
        sw_assignments = SocialWorkerAssignment.objects.filter(
            is_active=True
        ).values('social_worker').annotate(
            case_count=Count('child'),
            overdue_count=Count(
                'child__follow_up_visits',
                filter=Q(
                    child__follow_up_visits__status='Scheduled',
                    child__follow_up_visits__scheduled_date__lt=today
                )
            )
        )
        
        return Response({
            'summary': {
                'overdue_visits_count': overdue_visits.count(),
                'scheduled_today_count': scheduled_today.count(),
                'scheduled_week_count': scheduled_week.count(),
                'pending_placements_count': pending_placements.count(),
                'pending_families_count': pending_families.count(),
                'unassigned_cases_count': unassigned_cases.count(),
            },
            'overdue_visits': FollowUpVisitSerializer(overdue_visits[:10], many=True).data,
            'scheduled_today': FollowUpVisitSerializer(scheduled_today, many=True).data,
            'scheduled_this_week': FollowUpVisitSerializer(scheduled_week[:5], many=True).data,
            'pending_placements': [
                {
                    'id': pr.id,
                    'child_name': f"{pr.child.first_name} {pr.child.last_name}",
                    'family_name': pr.family.family_name,
                    'status': pr.status,
                    'requested_date': pr.requested_date,
                }
                for pr in pending_placements[:5]
            ],
            'pending_families': [
                {
                    'id': ff.id,
                    'family_name': ff.family_name,
                    'primary_contact': ff.primary_contact.get_full_name() if ff.primary_contact else 'N/A',
                    'created_date': ff.created_date,
                }
                for ff in pending_families[:5]
            ],
            'social_workers_overview': list(sw_assignments),
            'unassigned_cases_count': unassigned_cases.count(),
        })
    
    @action(detail=False, methods=['post'])
    def send_overdue_reminders(self, request):
        """Send reminder notifications to social workers with overdue visits"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can send reminders")
        
        today = timezone.now().date()
        
        # Get overdue visits not yet notified
        overdue_visits = FollowUpVisit.objects.filter(
            status='Scheduled',
            is_overdue_notified=False
        ).filter(
            Q(deadline_date__lt=today) | Q(scheduled_date__lt=today, deadline_date__isnull=True)
        ).select_related('social_worker', 'child')
        
        sent_count = 0
        for visit in overdue_visits:
            if visit.social_worker:
                days_overdue = visit.days_overdue
                Notification.objects.create(
                    recipient=visit.social_worker,
                    message=f"⚠️ OVERDUE: Follow-up visit for {visit.child.first_name} {visit.child.last_name} is {days_overdue} days overdue. Please complete immediately.",
                    sent_at=timezone.now()
                )
                visit.is_overdue_notified = True
                visit.save()
                sent_count += 1
        
        # Also notify DCS officers about remaining overdue visits
        dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)
        for officer_id in dcs_officers:
            officer = User.objects.get(id=officer_id)
            if officer != request.user and sent_count > 0:
                Notification.objects.create(
                    recipient=officer,
                    message=f"Overdue visit reminders have been sent to social workers. ({sent_count} visits)",
                    sent_at=timezone.now()
                )
        
        return Response({
            'status': 'Reminders sent',
            'reminders_sent': sent_count,
            'message': f'Sent {sent_count} overdue reminders to social workers'
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def unassigned_cases(self, request):
        """Get children already placed but without social worker assignment"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can access this resource")
        
        # Get children with active placement status but no active social worker assignment
        placed_children = Child.objects.filter(
            status='Placed'
        ).annotate(
            active_assignment_count=Count(
                'socialworkerassignment',
                filter=Q(socialworkerassignment__is_active=True)
            )
        ).filter(active_assignment_count=0)
        
        children_data = [
            {
                'id': child.id,
                'name': f"{child.first_name} {child.last_name}",
                'registration_number': child.registration_number,
                'status': child.status,
                'orphanage': child.orphanage.name if child.orphanage else 'N/A',
            }
            for child in placed_children
        ]
        
        return Response({
            'count': len(children_data),
            'unassigned_placed_children': children_data
        }, status=status.HTTP_200_OK)


class DCSOfficerManagementViewSet(viewsets.ViewSet):
    """Management endpoints for DCS Officers (partner orphanage admins, social workers)"""
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """List partner orphanage admins managed by this DCS officer"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can manage partners")
        
        # Get all orphanage admins
        orphanage_admins = UserProfile.objects.filter(
            role='orphanage_admin'
        ).select_related('user', 'orphanage')
        
        admins_data = [
            {
                'id': admin.user.id,
                'name': admin.user.get_full_name(),
                'email': admin.user.email,
                'orphanage': admin.orphanage.name if admin.orphanage else 'Not assigned',
                'orphanage_id': admin.orphanage.id if admin.orphanage else None,
            }
            for admin in orphanage_admins
        ]
        
        return Response({
            'count': len(admins_data),
            'partner_admins': admins_data
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'])
    def add_partner_orphanage_admin(self, request):
        """Add or link a partner orphanage admin"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can manage partners")
        
        from ChildRegistration.models import Orphanage
        
        user_id = request.data.get('user_id')
        orphanage_id = request.data.get('orphanage_id')
        
        if not user_id or not orphanage_id:
            return Response(
                {'error': 'user_id and orphanage_id are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(id=user_id)
            orphanage = Orphanage.objects.get(id=orphanage_id)
        except (User.DoesNotExist, Orphanage.DoesNotExist):
            return Response(
                {'error': 'User or Orphanage not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get or create user profile
        admin_profile, created = UserProfile.objects.get_or_create(user=user)
        admin_profile.role = 'orphanage_admin'
        admin_profile.orphanage = orphanage
        admin_profile.save()
        
        # Notify the admin
        Notification.objects.create(
            recipient=user,
            message=f"You have been assigned as admin for {orphanage.name} by a DCS Officer",
            sent_at=timezone.now()
        )
        
        return Response({
            'status': 'Partner added successfully',
            'admin': {
                'id': user.id,
                'name': user.get_full_name(),
                'email': user.email,
                'orphanage': orphanage.name,
                'role': 'orphanage_admin'
            }
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'])
    def remove_partner_orphanage_admin(self, request):
        """Remove a partner orphanage admin"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officers can manage partners")
        
        user_id = request.data.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            admin_profile = UserProfile.objects.get(user_id=user_id, role='orphanage_admin')
            admin_profile.orphanage = None
            admin_profile.save()
            
            # Notify the admin
            Notification.objects.create(
                recipient=admin_profile.user,
                message="Your assignment as orphanage admin has been removed",
                sent_at=timezone.now()
            )
            
            return Response({
                'status': 'Partner removed successfully'
            }, status=status.HTTP_200_OK)
        except UserProfile.DoesNotExist:
            return Response(
                {'error': 'Admin profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
