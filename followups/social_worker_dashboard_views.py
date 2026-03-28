"""
Social Worker Dashboard Views
Handles Social Worker-specific features like restricted case access, follow-up editing, and role-filtered notifications
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from django.db.models import Q, Count, F
from datetime import timedelta, datetime
from .models import FollowUpVisit, SocialWorkerAssignment, CaseNote, WelfareAssessment, CaseRisk
from .serializers import FollowUpVisitSerializer, CaseNoteSerializer, SocialWorkerAssignmentSerializer, WelfareAssessmentSerializer, CaseRiskSerializer
from notifications.models import Notification
from ChildPlacement.models import Child
from accounts.models import UserProfile
from accounts.permissions import get_user_profile
from placements.models import PlacementRequest, PlacementHistory, AdoptionHistory


class SocialWorkerDashboardViewSet(viewsets.ViewSet):
    """Dashboard for Social Workers with case management"""
    permission_classes = [permissions.IsAuthenticated]
    
    def list(self, request):
        """Get Social Worker dashboard overview"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can access this dashboard")
        
        today = timezone.now().date()
        
        # Get all assigned cases for this social worker
        assigned_cases = SocialWorkerAssignment.objects.filter(
            social_worker=request.user,
            is_active=True
        ).select_related('child').count()
        
        # Assigned children
        assigned_children = Child.objects.filter(
            social_worker_assignments__social_worker=request.user,
            social_worker_assignments__is_active=True
        ).distinct()
        
        # Overdue visits for this social worker
        overdue_visits = FollowUpVisit.objects.filter(
            social_worker=request.user,
            status='Scheduled'
        ).filter(
            Q(deadline_date__lt=today) | Q(scheduled_date__lt=today, deadline_date__isnull=True)
        ).select_related('child')
        
        # Visits scheduled for today
        scheduled_today = FollowUpVisit.objects.filter(
            social_worker=request.user,
            scheduled_date=today,
            status='Scheduled'
        ).select_related('child')
        
        # Visits scheduled for next week
        week_later = today + timedelta(days=7)
        scheduled_week = FollowUpVisit.objects.filter(
            social_worker=request.user,
            scheduled_date__gte=today,
            scheduled_date__lt=week_later,
            status='Scheduled'
        ).exclude(scheduled_date=today).select_related('child')
        
        # Completed visits this month
        month_start = today.replace(day=1)
        completed_this_month = FollowUpVisit.objects.filter(
            social_worker=request.user,
            status='Completed',
            completed_date__gte=month_start
        ).select_related('child')
        
        # Case notes added today
        case_notes_today = CaseNote.objects.filter(
            created_by=request.user,
            created_date__date=today
        ).select_related('child')
        
        return Response({
            'summary': {
                'assigned_cases_count': assigned_cases,
                'overdue_visits_count': overdue_visits.count(),
                'scheduled_today_count': scheduled_today.count(),
                'scheduled_week_count': scheduled_week.count(),
                'completed_this_month_count': completed_this_month.count(),
                'notes_added_today_count': case_notes_today.count(),
            },
            'assigned_children': [
                {
                    'id': child.id,
                    'name': f"{child.first_name} {child.last_name}",
                    'registration_number': child.registration_number,
                    'status': child.status,
                    'age': (today - child.date_of_birth).days // 365 if child.date_of_birth else None,
                }
                for child in assigned_children[:10]
            ],
            'overdue_visits': FollowUpVisitSerializer(overdue_visits[:5], many=True).data,
            'scheduled_today': FollowUpVisitSerializer(scheduled_today, many=True).data,
            'scheduled_this_week': FollowUpVisitSerializer(scheduled_week[:5], many=True).data,
            'recent_case_notes': CaseNoteSerializer(case_notes_today[:5], many=True).data,
        })
    
    @action(detail=False, methods=['get'])
    def assigned_children(self, request):
        """Get all children assigned to this social worker"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can access this resource")
        
        today = timezone.now().date()
        
        assigned_children = Child.objects.filter(
            social_worker_assignments__social_worker=request.user,
            social_worker_assignments__is_active=True
        ).distinct().select_related('orphanage')
        
        children_data = []
        for child in assigned_children:
            # Get latest follow-up visit
            latest_visit = FollowUpVisit.objects.filter(
                child=child,
                social_worker=request.user
            ).order_by('-scheduled_date').first()
            
            # Check if there's an overdue visit
            overdue_visit = FollowUpVisit.objects.filter(
                child=child,
                social_worker=request.user,
                status='Scheduled',
            ).filter(
                Q(deadline_date__lt=today) | Q(scheduled_date__lt=today)
            ).first()
            
            children_data.append({
                'id': child.id,
                'name': f"{child.first_name} {child.last_name}",
                'registration_number': child.registration_number,
                'status': child.status,
                'age': (today - child.date_of_birth).days // 365 if child.date_of_birth else None,
                'orphanage': child.orphanage.name if child.orphanage else 'N/A',
                'latest_visit_date': latest_visit.scheduled_date if latest_visit else None,
                'has_overdue_visit': overdue_visit is not None,
            })
        
        return Response({
            'count': len(children_data),
            'assigned_children': children_data
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def notifications(self, request):
        """Get filtered notifications relevant to this social worker"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can access this resource")
        
        # Get notifications for this social worker
        notifications = Notification.objects.filter(
            recipient=request.user
        ).filter(
            Q(message__icontains='allocation') |  # New case allocations
            Q(message__icontains='overdue') |       # Overdue visits
            Q(message__icontains='deadline') |      # Deadlines
            Q(message__icontains='assessment') |    # Assessment requests
            Q(message__icontains='completed')       # Visit completions
        ).order_by('-sent_at')[:20]
        
        notifications_data = [
            {
                'id': notif.id,
                'message': notif.message,
                'read': notif.read,
                'sent_at': notif.sent_at,
            }
            for notif in notifications
        ]
        
        return Response({
            'count': len(notifications_data),
            'notifications': notifications_data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='child-case-detail/(?P<child_id>[^/.]+)')
    def child_case_detail(self, request, child_id=None):
        """Get comprehensive case detail for an assigned child"""
        user_profile = get_user_profile(request.user)

        if not (user_profile and user_profile.role in ['social_worker', 'dcs_officer']):
            raise PermissionDenied("Access denied")

        try:
            child = Child.objects.select_related('orphanage').get(id=child_id)
        except Child.DoesNotExist:
            return Response({'error': 'Child not found'}, status=status.HTTP_404_NOT_FOUND)

        # Social workers must be assigned
        if user_profile.role == 'social_worker':
            if not SocialWorkerAssignment.objects.filter(
                social_worker=request.user, child=child, is_active=True
            ).exists():
                raise PermissionDenied("You are not assigned to this child")

        today = timezone.now().date()

        # Assignment info
        assignment = SocialWorkerAssignment.objects.filter(
            child=child, is_active=True
        ).select_related('social_worker', 'assigned_by').first()

        # Placement info
        placement_info = None
        active_placement = PlacementHistory.objects.filter(
            child=child, end_date__isnull=True
        ).select_related('family').first()
        if active_placement:
            placement_info = {
                'family_name': active_placement.family.family_name,
                'placement_date': active_placement.placement_date,
                'status': 'Active Foster Placement',
            }
        else:
            pending_request = PlacementRequest.objects.filter(
                child=child, status__in=['Pending', 'Submitted to DCS']
            ).select_related('family').first()
            if pending_request:
                placement_info = {
                    'family_name': pending_request.family.family_name,
                    'placement_date': None,
                    'status': f'Pending - {pending_request.status}',
                }

        # Adoption info
        adoption_info = None
        try:
            adoption = child.adoption_history
            adoption_info = {
                'family_name': adoption.family.family_name if adoption.family else None,
                'finalization_date': adoption.finalization_date,
                'court_order_number': adoption.court_order_number,
            }
        except Exception:
            pass

        # Visit history (all visits for this child, for the visits tab)
        visits = FollowUpVisit.objects.filter(child=child).select_related(
            'social_worker', 'scheduled_by'
        ).order_by('-scheduled_date')[:20]

        # Reportable visits: visits this social worker can submit a welfare report for
        # Includes visits assigned to them OR visits for children they're assigned to
        reportable_visits = FollowUpVisit.objects.filter(
            child=child,
            status__in=['Scheduled', 'Completed'],
        ).filter(
            Q(social_worker=request.user) | Q(social_worker__isnull=True)
        ).select_related('social_worker', 'scheduled_by').order_by('-scheduled_date')[:20]

        # Case notes
        case_notes = CaseNote.objects.filter(child=child).select_related(
            'created_by'
        ).order_by('-created_date')[:20]

        # Welfare assessments (via visits for this child)
        visit_ids = FollowUpVisit.objects.filter(child=child).values_list('id', flat=True)
        assessments = WelfareAssessment.objects.filter(
            visit_id__in=visit_ids
        ).select_related('assessor', 'visit').order_by('-assessment_date')[:10]

        # Case risks
        risks = CaseRisk.objects.filter(child=child).select_related(
            'created_by'
        ).order_by('-flagged_date')[:10]

        # Overdue visits
        overdue_count = FollowUpVisit.objects.filter(
            child=child, status='Scheduled'
        ).filter(
            Q(deadline_date__lt=today) | Q(scheduled_date__lt=today, deadline_date__isnull=True)
        ).count()

        return Response({
            'child': {
                'id': child.id,
                'first_name': child.first_name,
                'last_name': child.last_name,
                'date_of_birth': child.date_of_birth,
                'gender': child.gender,
                'registration_number': child.registration_number,
                'status': child.status,
                'orphanage_name': child.orphanage.name if child.orphanage else None,
                'admission_date': child.admission_date,
                'phone_number': child.phone_number,
                'email': child.email,
                'birth_certificate': child.birth_certificate,
                'national_id': child.national_id,
                'emergency_contact_name': child.emergency_contact_name,
                'emergency_contact_phone': child.emergency_contact_phone,
            },
            'assignment': {
                'id': assignment.id,
                'assigned_date': assignment.assigned_date,
                'assigned_by': f"{assignment.assigned_by.first_name} {assignment.assigned_by.last_name}".strip() if assignment and assignment.assigned_by else None,
                'notes': assignment.notes if assignment else None,
            } if assignment else None,
            'placement': placement_info,
            'adoption': adoption_info,
            'visits': FollowUpVisitSerializer(visits, many=True).data,
            'reportable_visits': FollowUpVisitSerializer(reportable_visits, many=True).data,
            'case_notes': CaseNoteSerializer(case_notes, many=True).data,
            'assessments': WelfareAssessmentSerializer(assessments, many=True).data,
            'risks': CaseRiskSerializer(risks, many=True).data,
            'summary': {
                'total_visits': FollowUpVisit.objects.filter(child=child).count(),
                'completed_visits': FollowUpVisit.objects.filter(child=child, status='Completed').count(),
                'overdue_visits': overdue_count,
                'total_notes': CaseNote.objects.filter(child=child).count(),
                'open_risks': CaseRisk.objects.filter(child=child, status__in=['Open', 'Investigating']).count(),
            },
        })


class SocialWorkerFollowUpManagementViewSet(viewsets.ViewSet):
    """Allow social workers to edit and update follow-up reports"""
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def update_followup_report(self, request):
        """Update follow-up visit notes and assessment"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can update follow-up reports")
        
        visit_id = request.data.get('visit_id')
        notes = request.data.get('notes')
        assessment_summary = request.data.get('assessment_summary')
        assessment_recommendations = request.data.get('assessment_recommendations')
        
        if not visit_id:
            return Response(
                {'error': 'visit_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            visit = FollowUpVisit.objects.get(id=visit_id)
        except FollowUpVisit.DoesNotExist:
            return Response(
                {'error': 'Follow-up visit not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Validate the visit belongs to the social worker or is for a child they're assigned to
        is_visit_owner = visit.social_worker == request.user
        is_assigned_to_child = SocialWorkerAssignment.objects.filter(
            social_worker=request.user, child=visit.child, is_active=True
        ).exists()
        
        if not (is_visit_owner or is_assigned_to_child):
            raise PermissionDenied("You can only submit reports for your own visits or assigned cases")
        
        # Validate visit status is eligible for reporting
        if visit.status not in ('Scheduled', 'Completed'):
            return Response(
                {'error': 'This visit is not eligible for reporting (status: %s)' % visit.status},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update notes
        if notes:
            visit.notes = notes
            visit.save()
        
        # Create or update assessment
        if assessment_summary:
            from .models import WelfareAssessment
            assessment, created = WelfareAssessment.objects.get_or_create(
                visit=visit,
                defaults={
                    'assessment_date': timezone.now().date(),
                    'assessor': request.user,
                    'summary': assessment_summary,
                    'recommendations': assessment_recommendations or "",
                }
            )
            if not created:
                assessment.assessment_date = timezone.now().date()
                assessment.summary = assessment_summary
                assessment.recommendations = assessment_recommendations or ""
                assessment.assessor = request.user
                assessment.save()
        
        # Add case note
        if notes:
            CaseNote.objects.create(
                child=visit.child,
                created_by=request.user,
                note_type='Follow-up',
                content=notes
            )
        
        # Notify DCS officers of update
        from accounts.models import UserProfile
        dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)
        for officer_id in dcs_officers:
            from django.contrib.auth.models import User
            officer = User.objects.get(id=officer_id)
            Notification.objects.create(
                recipient=officer,
                message=f"Follow-up report updated for {visit.child.first_name} {visit.child.last_name} by {request.user.get_full_name()}",
                sent_at=timezone.now()
            )
        
        return Response({
            'status': 'Follow-up report updated successfully',
            'visit': FollowUpVisitSerializer(visit).data
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'])
    def add_case_note(self, request):
        """Add a case note for an assigned child"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can add case notes")
        
        child_id = request.data.get('child_id')
        note_content = request.data.get('content')
        note_type = request.data.get('note_type', 'Follow-up')
        
        if not child_id or not note_content:
            return Response(
                {'error': 'child_id and content are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            child = Child.objects.get(id=child_id)
        except Child.DoesNotExist:
            return Response(
                {'error': 'Child not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Verify social worker is assigned to this child
        assignment = SocialWorkerAssignment.objects.filter(
            social_worker=request.user,
            child=child,
            is_active=True
        ).first()
        
        if not assignment:
            raise PermissionDenied("You are not assigned to this child")
        
        # Create case note
        case_note = CaseNote.objects.create(
            child=child,
            created_by=request.user,
            note_type=note_type,
            content=note_content
        )
        
        return Response({
            'status': 'Case note added successfully',
            'case_note': CaseNoteSerializer(case_note).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def child_case_notes(self, request):
        """Get all case notes for an assigned child"""
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'social_worker'):
            raise PermissionDenied("Only Social Workers can access case notes")
        
        child_id = request.query_params.get('child_id')
        if not child_id:
            return Response(
                {'error': 'child_id query parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            child = Child.objects.get(id=child_id)
        except Child.DoesNotExist:
            return Response(
                {'error': 'Child not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Verify access
        assignment = SocialWorkerAssignment.objects.filter(
            social_worker=request.user,
            child=child,
            is_active=True
        ).first()
        
        if not assignment:
            raise PermissionDenied("You are not assigned to this child")
        
        case_notes = CaseNote.objects.filter(child=child).order_by('-created_date')
        
        return Response({
            'child': {
                'id': child.id,
                'name': f"{child.first_name} {child.last_name}",
            },
            'notes': CaseNoteSerializer(case_notes, many=True).data
        }, status=status.HTTP_200_OK)
