from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from .models import (
    FosterFamily, PlacementRequest, PlacementHistory, PlacementDocument,
    AdoptionApplication, AdoptionDocument, AdoptionHistory
)
from .serializers import (
    FosterFamilySerializer, PlacementRequestSerializer, PlacementHistorySerializer,
    PlacementDocumentSerializer, AdoptionApplicationSerializer, AdoptionDocumentSerializer,
    AdoptionHistorySerializer
)
from notifications.models import Notification
from accounts.permissions import get_user_profile, user_has_role


class FosterFamilyViewSet(viewsets.ModelViewSet):
    queryset = FosterFamily.objects.all()
    serializer_class = FosterFamilySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter families based on user role.
        
        - DCS officers: see ALL families (for review/approval workflow)
        - Orphanage admins: see approved families + families they registered
        """
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all families
        if user_profile and user_profile.role == 'dcs_officer':
            qs = self.queryset.all()
            # Allow filtering by approval_status query param
            approval_status = self.request.query_params.get('approval_status')
            if approval_status:
                qs = qs.filter(approval_status=approval_status)
            return qs
        
        # Orphanage admins see approved families + families they registered (any status)
        if user_profile and user_profile.role == 'orphanage_admin':
            from django.db.models import Q
            orphanage = user_profile.get_managed_orphanage() if hasattr(user_profile, 'get_managed_orphanage') else user_profile.orphanage
            return self.queryset.filter(
                Q(approval_status='Approved') |
                Q(registered_by=self.request.user) |
                Q(orphanage=orphanage)
            ).distinct()
        
        # Others see nothing
        return FosterFamily.objects.none()

    def list(self, request, *args, **kwargs):
        """List foster families"""
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """Get foster family details"""
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().retrieve(request, *args, **kwargs)

    def perform_create(self, serializer):
        """Orphanage Admin registers new families (status: Pending Approval).
        DCS Officers cannot directly register families."""
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("Only Orphanage Admin can register new foster/adoptive families")
        
        orphanage = user_profile.get_managed_orphanage() if hasattr(user_profile, 'get_managed_orphanage') else user_profile.orphanage
        serializer.save(
            registered_by=self.request.user,
            orphanage=orphanage,
            approval_status='Pending Approval',
            approved=False,
        )

    def perform_update(self, serializer):
        """Orphanage Admin can update families they registered (if still pending).
        DCS Officers cannot edit families directly — use approve/reject actions."""
        user_profile = get_user_profile(self.request.user)
        instance = self.get_object()

        if user_profile and user_profile.role == 'orphanage_admin':
            if instance.registered_by != self.request.user:
                raise PermissionDenied("You can only edit families you registered")
            if instance.approval_status != 'Pending Approval':
                raise PermissionDenied("Only families with 'Pending Approval' status can be edited")
            serializer.save()
            return

        if user_profile and user_profile.role == 'dcs_officer':
            raise PermissionDenied("DCS Officers cannot edit families directly. Use approve/reject actions.")

        raise PermissionDenied("You don't have permission to update foster families")

    def perform_destroy(self, instance):
        """Only Orphanage Admin can delete families they registered (if still pending)."""
        user_profile = get_user_profile(self.request.user)
        if user_profile and user_profile.role == 'orphanage_admin':
            if instance.registered_by != self.request.user:
                raise PermissionDenied("You can only delete families you registered")
            if instance.approval_status != 'Pending Approval':
                raise PermissionDenied("Only families with 'Pending Approval' status can be deleted")
            instance.delete()
            return
        raise PermissionDenied("Only Orphanage Admin can delete pending family applications")

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """DCS Officer approves a pending family application"""
        family = self.get_object()
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can approve foster families")
        
        if family.approval_status == 'Approved':
            return Response(
                {'error': 'Family is already approved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        family.approved = True
        family.approval_status = 'Approved'
        family.approved_by = request.user
        family.approved_date = timezone.now().date()
        family.rejection_reason = None
        family.save()
        
        # Notify the orphanage admin who registered the family
        if family.registered_by:
            Notification.objects.create(
                recipient=family.registered_by,
                message=f"Family application APPROVED: {family.family_name} is now eligible for placements.",
                sent_at=timezone.now()
            )
        
        # Notify DCS officer for their records
        Notification.objects.create(
            recipient=request.user,
            message=f"You approved family application: {family.family_name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Family approved', 'family': FosterFamilySerializer(family).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """DCS Officer rejects a pending family application"""
        family = self.get_object()
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can reject foster families")
        
        if family.approval_status == 'Rejected':
            return Response(
                {'error': 'Family is already rejected'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        family.approved = False
        family.approval_status = 'Rejected'
        family.approved_date = None
        family.rejection_reason = request.data.get('rejection_reason', '')
        family.save()
        
        # Notify the orphanage admin who registered the family
        if family.registered_by:
            Notification.objects.create(
                recipient=family.registered_by,
                message=f"Family application REJECTED: {family.family_name}. Reason: {family.rejection_reason or 'Not specified'}",
                sent_at=timezone.now()
            )
        
        return Response(
            {'status': 'Family rejected', 'family': FosterFamilySerializer(family).data},
            status=status.HTTP_200_OK
        )


class PlacementRequestViewSet(viewsets.ModelViewSet):
    queryset = PlacementRequest.objects.select_related('child', 'family', 'requested_by', 'reviewed_by').all()
    serializer_class = PlacementRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter placement requests based on user role"""
        queryset = self.queryset
        user_profile = get_user_profile(self.request.user)
        
        # Orphanage admin can see only their own children's placement requests
        if user_profile and user_profile.role == 'orphanage_admin':
            # Filter by children in their orphanage
            if user_profile.orphanage:
                queryset = queryset.filter(
                    child__orphanage=user_profile.orphanage,
                    status__in=['Pending', 'Approved', 'Rejected', 'Submitted to DCS']
                )
            else:
                queryset = queryset.none()
        # DCS officers see all placement requests
        elif user_profile and user_profile.role == 'dcs_officer':
            pass  # DCS sees all
        else:
            queryset = queryset.none()
        
        # Optional filter by request_type (e.g. ?request_type=Adoption)
        request_type = self.request.query_params.get('request_type')
        if request_type:
            queryset = queryset.filter(request_type=request_type)
        
        return queryset

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("Only Orphanage Admin can create placement requests")

        child = serializer.validated_data.get('child')
        if child:
            # Reject if child status is not eligible
            if child.status in ('Pending Placement', 'Placed', 'Inactive', 'Transferred', 'Adopted'):
                raise PermissionDenied(
                    f"Child '{child}' is not eligible for placement (status: {child.status})."
                )
            # Reject if child has an active (non-terminal) placement request
            active_request = PlacementRequest.objects.filter(
                child=child,
                status__in=['Pending', 'Submitted to DCS', 'Approved']
            ).exists()
            if active_request:
                raise PermissionDenied(
                    f"Child '{child}' already has an active placement request."
                )
            # Reject if child has an active placement (currently placed)
            active_placement = PlacementHistory.objects.filter(
                child=child,
                end_date__isnull=True
            ).exists()
            if active_placement:
                raise PermissionDenied(
                    f"Child '{child}' is currently in an active placement."
                )
            # Reject if child has been adopted
            if AdoptionHistory.objects.filter(child=child).exists():
                raise PermissionDenied(
                    f"Child '{child}' has already been adopted."
                )

        instance = serializer.save(requested_by=self.request.user)

        # Mark child as "Pending Placement"
        child = instance.child
        child.status = 'Pending Placement'
        child.save(update_fields=['status'])

    def perform_update(self, serializer):
        instance = serializer.save()
        user_profile = get_user_profile(self.request.user)
        # DCS Officer approves/rejects requests
        if instance.status in ('Approved', 'Rejected') and not instance.reviewed_by:
            if not (user_profile and user_profile.role == 'dcs_officer'):
                raise PermissionDenied("Only DCS Officer can approve/reject placements")
            instance.reviewed_by = self.request.user
            instance.reviewed_date = timezone.now()
            instance.save()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a placement request"""
        placement = self.get_object()
        
        # Safely access user profile - it may not be eagerly loaded
        try:
            user_profile = request.user.profile
        except Exception:
            # If profile doesn't exist, try to get it from database
            from accounts.models import UserProfile
            try:
                user_profile = UserProfile.objects.get(user=request.user)
            except UserProfile.DoesNotExist:
                user_profile = None
        
        # Check if user is DCS officer
        if not user_profile or user_profile.role != 'dcs_officer':
            raise PermissionDenied("Only DCS Officer can approve placements")
        
        # Check if request is in a state that can be approved
        if placement.status not in ['Submitted to DCS', 'Pending']:
            raise PermissionDenied(f"Cannot approve placement with status {placement.status}")
        
        placement.status = 'Approved'
        placement.reviewed_by = request.user
        placement.reviewed_date = timezone.now()
        placement.save()
        
        # Create PlacementHistory record when placement is approved
        placement_date = request.data.get('placement_date')
        if not placement_date:
            placement_date = timezone.now().date()
        
        # Check if a placement history already exists for this child-family pair
        existing_placement = PlacementHistory.objects.filter(
            child=placement.child,
            family=placement.family,
            end_date__isnull=True
        ).first()
        
        # Only create if no active placement exists
        if not existing_placement:
            PlacementHistory.objects.create(
                child=placement.child,
                family=placement.family,
                placed_by=request.user,
                placement_date=placement_date,
                notes=f"Auto-created from approved placement request {placement.id}"
            )
        
        # Update the child's status to "Placed" and record placement date
        child = placement.child
        child.status = 'Placed'
        child.placement_date = placement_date
        child.save(update_fields=['status', 'placement_date'])
        
        # Create notification for orphanage admin who submitted the request
        if placement.requested_by:
            notification_message = (
                f"✓ Placement request APPROVED: "
                f"{placement.child.first_name} {placement.child.last_name} "
                f"has been approved for placement with {placement.family.family_name}. "
                f"Review notes: {placement.review_notes or 'None'}"
            )
            Notification.objects.create(
                recipient=placement.requested_by,
                message=notification_message,
                sent_at=timezone.now()
            )
        
        # Create notification for DCS officer who approved
        Notification.objects.create(
            recipient=request.user,
            message=(
                f"✓ You approved placement: {placement.child.first_name} {placement.child.last_name} "
                f"→ {placement.family.family_name}"
            ),
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Placement approved', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a placement request"""
        placement = self.get_object()
        
        # Safely access user profile - it may not be eagerly loaded
        try:
            user_profile = request.user.profile
        except Exception:
            # If profile doesn't exist, try to get it from database
            from accounts.models import UserProfile
            try:
                user_profile = UserProfile.objects.get(user=request.user)
            except UserProfile.DoesNotExist:
                user_profile = None
        
        # Check if user is DCS officer
        if not user_profile or user_profile.role != 'dcs_officer':
            raise PermissionDenied("Only DCS Officer can reject placements")
        
        # Check if request is in a state that can be rejected
        if placement.status not in ['Submitted to DCS', 'Pending']:
            raise PermissionDenied(f"Cannot reject placement with status {placement.status}")
        
        placement.status = 'Rejected'
        placement.reviewed_by = request.user
        placement.reviewed_date = timezone.now()
        placement.review_notes = request.data.get('review_notes', '')
        placement.save()

        # Revert child status back to Active if no other active requests
        child = placement.child
        other_active = PlacementRequest.objects.filter(
            child=child,
            status__in=['Pending', 'Submitted to DCS', 'Approved']
        ).exclude(id=placement.id).exists()
        if not other_active and child.status == 'Pending Placement':
            child.status = 'Active'
            child.save(update_fields=['status'])
        
        # Create notification for orphanage admin who submitted the request
        if placement.requested_by:
            notification_message = (
                f"✗ Placement request REJECTED: "
                f"The placement request for {placement.child.first_name} {placement.child.last_name} "
                f"with {placement.family.family_name} has been rejected. "
                f"Reason: {placement.review_notes or 'No reason provided'}"
            )
            Notification.objects.create(
                recipient=placement.requested_by,
                message=notification_message,
                sent_at=timezone.now()
            )
        
        # Create notification for DCS officer who rejected
        Notification.objects.create(
            recipient=request.user,
            message=(
                f"✗ You rejected placement request: {placement.child.first_name} {placement.child.last_name} "
                f"(Reason: {placement.review_notes or 'Not specified'})"
            ),
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Placement rejected', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def submit_to_dcs(self, request, pk=None):
        """Submit placement request with supporting documents to DCS for review"""
        placement = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only orphanage admin can submit to DCS
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("Only Orphanage Admin can submit placements to DCS")
        
        # Request must be in Pending status to submit
        if placement.status != 'Pending':
            return Response(
                {'error': f'Cannot submit request with status {placement.status}. Only Pending requests can be submitted.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        placement.status = 'Submitted to DCS'
        placement.submitted_to_dcs_date = timezone.now()
        placement.save()
        
        # Notify DCS officers that a placement needs review
        from accounts.models import UserProfile
        dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)[:1]
        if dcs_officers:
            from django.contrib.auth.models import User
            officer = User.objects.get(id=dcs_officers[0])
            Notification.objects.create(
                recipient=officer,
                message=(
                    f"📋 Placement request submitted for review: {placement.child.first_name} {placement.child.last_name} "
                    f"→ {placement.family.family_name}"
                ),
                sent_at=timezone.now()
            )
        
        return Response(
            {'status': 'Request submitted to DCS', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def upload_document(self, request, pk=None):
        """Upload supporting document to a placement request"""
        placement = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only orphanage admin or DCS officer can upload documents
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can upload documents")
        
        serializer = PlacementDocumentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(placement_request=placement, uploaded_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PlacementHistoryViewSet(viewsets.ModelViewSet):
    queryset = PlacementHistory.objects.select_related('child', 'family', 'placed_by').all()
    serializer_class = PlacementHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user_profile = get_user_profile(self.request.user)
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                return self.queryset.filter(child__orphanage=orphanage)
        return PlacementHistory.objects.none()

    @staticmethod
    def is_authorized_to_manage(user):
        """Check if user can manage placement history (Orphanage Admin or DCS Officer)"""
        user_profile = get_user_profile(user)
        return user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']

    def perform_create(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can record placement history")
        serializer.save(placed_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def end_placement(self, request, pk=None):
        """Record end date for a placement"""
        placement = self.get_object()
        if not self.is_authorized_to_manage(request.user):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can end placements")
        
        end_date = request.data.get('end_date')
        if not end_date:
            return Response(
                {'error': 'end_date is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        placement.end_date = end_date
        placement.save()
        
        return Response(
            {'status': 'Placement ended', 'placement': PlacementHistorySerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active placements"""
        active_placements = self.queryset.filter(end_date__isnull=True)
        serializer = self.get_serializer(active_placements, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def ended(self, request):
        """Get all ended placements"""
        ended_placements = self.queryset.filter(end_date__isnull=False)
        serializer = self.get_serializer(ended_placements, many=True)
        return Response(serializer.data)


class PlacementDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing placement request documents"""
    queryset = PlacementDocument.objects.all()
    serializer_class = PlacementDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter documents by placement request, scoped to user's orphanage"""
        user_profile = get_user_profile(self.request.user)
        queryset = self.queryset

        if user_profile and user_profile.role == 'dcs_officer':
            pass  # DCS sees all
        elif user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            if orphanage:
                queryset = queryset.filter(placement_request__child__orphanage=orphanage)
            else:
                return PlacementDocument.objects.none()
        else:
            return PlacementDocument.objects.none()

        placement_request_id = self.request.query_params.get('placement_request_id')
        if placement_request_id:
            queryset = queryset.filter(placement_request_id=placement_request_id)

        return queryset

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can upload documents")
        serializer.save(uploaded_by=self.request.user)

    def perform_destroy(self, instance):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can delete documents")
        instance.delete()


class AdoptionApplicationViewSet(viewsets.ModelViewSet):
    """ViewSet for adoption applications
    
    Workflow:
    - Orphanage Admin: Creates applications from family submissions, edits drafts, submits to DCS
    - DCS Officer: Reviews submitted applications, approves/rejects/finalizes (read-only except for status changes)
    """
    queryset = AdoptionApplication.objects.select_related('child', 'family', 'created_by', 'reviewed_by').all()
    serializer_class = AdoptionApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter adoption applications based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all Submitted/Under Review/Approved/Rejected applications (not drafts)
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset.exclude(status='Draft')
        
        # Orphanage admins see their own orphanage's applications
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            return self.queryset.filter(child__orphanage=orphanage)
        
        # Others see nothing
        return AdoptionApplication.objects.none()

    def perform_create(self, serializer):
        from accounts.models import UserProfile
        user_profile = get_user_profile(self.request.user)
        
        # Only orphanage admin can create adoption applications
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("❌ Only Orphanage Admin can create adoption applications")
        
        serializer.save(created_by=self.request.user)
        
        # Create notification for creator
        notification_message = f"📝 Adoption application created for {serializer.instance.child.first_name}"
        Notification.objects.create(
            recipient=self.request.user,
            message=notification_message,
            sent_at=timezone.now()
        )

    def perform_update(self, serializer):
        """Only orphanage admins can edit draft applications. DCS cannot edit."""
        user_profile = get_user_profile(self.request.user)
        application = self.get_object()
        
        # DCS officers cannot edit any applications
        if user_profile and user_profile.role == 'dcs_officer':
            raise PermissionDenied("❌ DCS Officers cannot edit adoption applications. Use approve/reject/finalize actions only.")
        
        # Orphanage admins can only edit draft applications they created
        if user_profile and user_profile.role == 'orphanage_admin':
            if application.status != 'Draft':
                raise PermissionDenied("❌ Orphanage Admin can only edit draft adoption applications")
            if application.created_by != self.request.user:
                raise PermissionDenied("❌ You can only edit your own adoption applications")
            serializer.save()
            return
        
        raise PermissionDenied("❌ You don't have permission to edit adoption applications")

    def perform_destroy(self, instance):
        """Only orphanage admins can delete their own draft applications"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers cannot delete
        if user_profile and user_profile.role == 'dcs_officer':
            raise PermissionDenied("❌ DCS Officers cannot delete adoption applications")
        
        # Orphanage admins can only delete their own draft applications
        if user_profile and user_profile.role == 'orphanage_admin':
            if instance.status != 'Draft':
                raise PermissionDenied("❌ You can only delete draft adoption applications")
            if instance.created_by != self.request.user:
                raise PermissionDenied("❌ You can only delete your own adoption applications")
            instance.delete()
            return
        
        raise PermissionDenied("❌ You don't have permission to delete adoption applications")
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit adoption application for DCS review and create placement request
        
        This action:
        1. Changes application status from Draft to Submitted
        2. Creates a PlacementRequest to be sent to DCS
        3. Notifies all DCS officers
        
        Only orphanage admin who created the application can submit.
        """
        from accounts.models import UserProfile
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only orphanage admin who created the application can submit
        if not (user_profile and user_profile.role == 'orphanage_admin' and request.user == application.created_by):
            raise PermissionDenied("❌ Only the Orphanage Admin who created this application can submit it")
        
        if application.status != 'Draft':
            return Response(
                {'error': 'Only draft applications can be submitted'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create or get existing placement request
        placement_request, created = PlacementRequest.objects.get_or_create(
            child=application.child,
            family=application.family,
            defaults={
                'requested_by': request.user,
                'status': 'Submitted to DCS',
                'requested_date': timezone.now(),
                'submitted_to_dcs_date': timezone.now(),
            }
        )
        
        if not created:
            # Update existing placement request
            placement_request.status = 'Submitted to DCS'
            placement_request.submitted_to_dcs_date = timezone.now()
            placement_request.save()
        
        # Link adoption application to placement request
        application.placement_request = placement_request
        application.status = 'Submitted'
        application.submitted_date = timezone.now()
        application.save()
        
        # Notify the creator (orphanage admin)
        Notification.objects.create(
            recipient=application.created_by,
            message=f"✓ Adoption application for {application.child.first_name} has been submitted to DCS through placement request",
            sent_at=timezone.now()
        )
        
        # Notify all DCS officers
        dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)
        if dcs_officers:
            from django.contrib.auth.models import User
            for officer_id in dcs_officers:
                officer = User.objects.get(id=officer_id)
                Notification.objects.create(
                    recipient=officer,
                    message=f"📋 Adoption request submitted: {application.child.first_name} → {application.family.family_name} (via placement request) - Review needed",
                    sent_at=timezone.now()
                )
        
        return Response(
            {
                'status': 'Application submitted',
                'message': 'Adoption application submitted to DCS through placement request',
                'application': AdoptionApplicationSerializer(application).data,
                'placement_request_id': placement_request.id
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve adoption application"""
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can approve adoption applications")
        
        application.status = 'Approved'
        application.reviewed_by = request.user
        application.reviewed_date = timezone.now()
        application.review_notes = request.data.get('review_notes', '')
        application.save()
        
        # Create notification for application creator
        if application.created_by:
            Notification.objects.create(
                recipient=application.created_by,
                message=f"✓ Adoption application APPROVED for {application.child.first_name}. Next: Finalize adoption in system.",
                sent_at=timezone.now()
            )
        
        # Notify the approving DCS officer
        Notification.objects.create(
            recipient=request.user,
            message=f"✓ Adoption application APPROVED for {application.child.first_name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Application approved', 'application': AdoptionApplicationSerializer(application).data},
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject adoption application"""
        from accounts.models import UserProfile
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can reject adoption applications")
        
        application.status = 'Rejected'
        application.reviewed_by = request.user
        application.reviewed_date = timezone.now()
        application.review_notes = request.data.get('review_notes', '')
        application.save()
        
        # Create notification for application creator
        if application.created_by:
            Notification.objects.create(
                recipient=application.created_by,
                message=f"✗ Adoption application REJECTED for {application.child.first_name}. Reason: {application.review_notes}",
                sent_at=timezone.now()
            )
        
        # Notify the rejecting DCS officer
        Notification.objects.create(
            recipient=request.user,
            message=f"✗ Adoption application REJECTED for {application.child.first_name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Application rejected', 'application': AdoptionApplicationSerializer(application).data},
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def finalize(self, request, pk=None):
        """Finalize adoption - mark application as completed and create adoption history record"""
        from ChildRegistration.models import Child
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can finalize adoptions")
        
        if application.status != 'Approved':
            return Response(
                {'error': 'Only approved applications can be finalized'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        application.status = 'Completed'
        application.finalization_date = timezone.now()
        application.save()
        
        # Create adoption history record
        court_order_number = request.data.get('court_order_number', '')
        legal_name = request.data.get('legal_name', '')
        notes = request.data.get('notes', '')
        
        adoption_history = AdoptionHistory.objects.create(
            child=application.child,
            family=application.family,
            adoption_application=application,
            finalization_date=timezone.now(),
            court_order_number=court_order_number,
            legal_name=legal_name or application.child.first_name,
            finalized_by=request.user,
            notes=notes
        )
        
        # Update child status to "Adopted"
        application.child.status = 'Adopted'
        application.child.save()
        
        # Notify orphanage admin of finalization
        if application.created_by:
            Notification.objects.create(
                recipient=application.created_by,
                message=f"✓ Adoption FINALIZED for {application.child.first_name} with {application.family.family_name}. Court Order: {court_order_number}",
                sent_at=timezone.now()
            )
        
        # Notify foster family
        if application.family.primary_contact:
            Notification.objects.create(
                recipient=application.family.primary_contact,
                message=f"Congratulations! Adoption finalized for {application.child.first_name}. Court Order: {court_order_number}",
                sent_at=timezone.now()
            )
        
        # Notify orphanage staff
        if application.child.orphanage:
            from accounts.models import UserProfile
            orphanage_admins = UserProfile.objects.filter(
                role='orphanage_admin',
                orphanage=application.child.orphanage
            ).values_list('user', flat=True)
            for admin_id in orphanage_admins:
                from django.contrib.auth.models import User
                admin = User.objects.get(id=admin_id)
                if admin != application.created_by:
                    Notification.objects.create(
                        recipient=admin,
                        message=f"Adoption finalized: {application.child.first_name} has been adopted by {application.family.family_name}",
                        sent_at=timezone.now()
                    )
        
        return Response(
            {
                'status': 'Adoption finalized',
                'application': AdoptionApplicationSerializer(application).data,
                'adoption_history': AdoptionHistorySerializer(adoption_history).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def upload_document(self, request, pk=None):
        """Upload supporting document to adoption application (Orphanage Admin only)"""
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only orphanage admins can upload documents
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("❌ Only Orphanage Admin can upload documents")
        
        serializer = AdoptionDocumentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(adoption_application=application, uploaded_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdoptionDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for adoption application documents
    
    Only Orphanage Admins can upload/delete documents
    """
    queryset = AdoptionDocument.objects.all()
    serializer_class = AdoptionDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("❌ Only Orphanage Admin can upload documents")
        serializer.save(uploaded_by=self.request.user)

    def perform_destroy(self, instance):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("❌ Only Orphanage Admin can delete documents")
        instance.delete()


class AdoptionHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for finalized adoptions"""
    queryset = AdoptionHistory.objects.select_related('child', 'family', 'finalized_by').all()
    serializer_class = AdoptionHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter adoption histories based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers and orphanage admins can view
        if user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']:
            if user_profile.role == 'orphanage_admin':
                orphanage = user_profile.get_managed_orphanage()
                return self.queryset.filter(child__orphanage=orphanage)
            return self.queryset
        
        return AdoptionHistory.objects.none()

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can finalize adoptions")
        serializer.save(finalized_by=self.request.user)
