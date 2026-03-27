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
        """Filter families based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all families
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        
        # Orphanage admins see only APPROVED families
        if user_profile and user_profile.role == 'orphanage_admin':
            return self.queryset.filter(approved=True)
        
        # Others see nothing
        return FosterFamily.objects.none()

    @staticmethod
    def is_authorized_to_manage(user):
        """Check if user can manage foster families (DCS Officer ONLY)"""
        user_profile = get_user_profile(user)
        return user_profile and user_profile.role == 'dcs_officer'

    def list(self, request, *args, **kwargs):
        """List foster families - DCS sees all, Orphanage Admin sees approved only"""
        user_profile = get_user_profile(request.user)
        # Both DCS Officer and Orphanage Admin can view (but get_queryset filters appropriately)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """Get foster family details - DCS sees all, Orphanage Admin sees approved only"""
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().retrieve(request, *args, **kwargs)

    def perform_create(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("⛔ Only DCS Officer can create foster families")
        serializer.save()

    def perform_update(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("⛔ Only DCS Officer can update foster families")
        serializer.save()

    def perform_destroy(self, instance):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("⛔ Only DCS Officer can delete foster families")
        instance.delete()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a foster family"""
        family = self.get_object()
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can approve foster families")
        
        family.approved = True
        family.approved_by = request.user
        family.approved_date = timezone.now().date()
        family.save()
        
        # Notify the DCS officer who approved it (for their records)
        Notification.objects.create(
            recipient=request.user,
            message=f"✓ Foster family APPROVED: {family.family_name}",
            sent_at=timezone.now()
        )
        
        return Response(
            {'status': 'Family approved', 'family': FosterFamilySerializer(family).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a foster family"""
        family = self.get_object()
        user_profile = get_user_profile(request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can reject foster families")
        
        family.approved = False
        family.approved_date = None
        family.save()
        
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
                # No orphanage set, show no requests
                queryset = queryset.none()
        # DCS officers see all placement requests
        elif user_profile and user_profile.role == 'dcs_officer':
            pass  # DCS sees all
        else:
            queryset = queryset.none()
        
        return queryset

    def perform_create(self, serializer):
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("Only Orphanage Admin can create placement requests")
        serializer.save(requested_by=self.request.user)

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
        
        # Check if at least one document is attached
        if not placement.documents.exists():
            return Response(
                {'error': 'At least one supporting document must be attached before submitting to DCS'},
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
        """Filter documents by placement request"""
        queryset = self.queryset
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
    """ViewSet for adoption applications"""
    queryset = AdoptionApplication.objects.select_related('child', 'family', 'created_by', 'reviewed_by').all()
    serializer_class = AdoptionApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter adoption applications based on user role"""
        user_profile = get_user_profile(self.request.user)
        
        # DCS officers see all applications
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        
        # Orphanage admins see their own applications
        if user_profile and user_profile.role == 'orphanage_admin':
            orphanage = user_profile.get_managed_orphanage()
            return self.queryset.filter(child__orphanage=orphanage)
        
        # Others see nothing
        return AdoptionApplication.objects.none()

    def perform_create(self, serializer):
        from accounts.models import UserProfile
        user_profile = get_user_profile(self.request.user)
        
        # Only orphanage admin and DCS officer can create
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can create adoption applications")
        
        serializer.save(created_by=self.request.user)
        
        # Create notification for creator
        notification_message = f"📝 Adoption application created for {serializer.instance.child.first_name}"
        Notification.objects.create(
            recipient=self.request.user,
            message=notification_message,
            sent_at=timezone.now()
        )

    def perform_update(self, serializer):
        """Orphanage admins can only edit draft applications"""
        user_profile = get_user_profile(self.request.user)
        application = self.get_object()
        
        # DCS officers can edit all applications
        if user_profile and user_profile.role == 'dcs_officer':
            serializer.save()
            return
        
        # Orphanage admins can only edit draft applications they created
        if user_profile and user_profile.role == 'orphanage_admin':
            if application.status != 'Draft':
                raise PermissionDenied("⛔ Orphanage Admin can only edit draft adoption applications")
            if application.created_by != self.request.user:
                raise PermissionDenied("⛔ You can only edit your own adoption applications")
            serializer.save()
            return
        
        raise PermissionDenied("You don't have permission to edit adoption applications")

    def perform_destroy(self, instance):
        """Only DCS officers can delete adoption applications"""
        user_profile = get_user_profile(self.request.user)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can delete adoption applications")
        instance.delete()
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """Submit adoption application for review"""
        from accounts.models import UserProfile
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        # Only creator or DCS officer can submit
        if not (request.user == application.created_by or (user_profile and user_profile.role == 'dcs_officer')):
            raise PermissionDenied("Only application creator or DCS Officer can submit")
        
        if application.status != 'Draft':
            return Response(
                {'error': 'Only draft applications can be submitted'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        application.status = 'Submitted'
        application.submitted_date = timezone.now()
        application.save()
        
        # Notify the creator
        Notification.objects.create(
            recipient=application.created_by,
            message=f"✓ Adoption application for {application.child.first_name} has been submitted for DCS review",
            sent_at=timezone.now()
        )
        
        # Notify first available DCS officer (or assigned DCS officer if system supports assignment)
        dcs_officers = UserProfile.objects.filter(role='dcs_officer').values_list('user', flat=True)[:1]
        if dcs_officers:
            from django.contrib.auth.models import User
            officer = User.objects.get(id=dcs_officers[0])
            if officer != application.created_by:  # Don't duplicate notification
                Notification.objects.create(
                    recipient=officer,
                    message=f"📋 Adoption application submitted for {application.child.first_name} - Review needed",
                    sent_at=timezone.now()
                )
        
        return Response(
            {'status': 'Application submitted', 'application': AdoptionApplicationSerializer(application).data},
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
        """Upload supporting document to adoption application"""
        application = self.get_object()
        user_profile = get_user_profile(request.user)
        
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can upload documents")
        
        serializer = AdoptionDocumentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(adoption_application=application, uploaded_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdoptionDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for adoption application documents"""
    queryset = AdoptionDocument.objects.all()
    serializer_class = AdoptionDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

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
