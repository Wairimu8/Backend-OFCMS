from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from .models import FosterFamily, PlacementRequest, PlacementHistory, PlacementDocument
from .serializers import FosterFamilySerializer, PlacementRequestSerializer, PlacementHistorySerializer, PlacementDocumentSerializer


class FosterFamilyViewSet(viewsets.ModelViewSet):
    queryset = FosterFamily.objects.all()
    serializer_class = FosterFamilySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Filter families based on user role"""
        user_profile = getattr(self.request.user, 'profile', None)
        
        # DCS officers see all families
        if user_profile and user_profile.role == 'dcs_officer':
            return self.queryset
        
        # Orphanage admins see only approved families (read-only)
        if user_profile and user_profile.role == 'orphanage_admin':
            return self.queryset.filter(approved=True)
        
        # Others see nothing
        return FosterFamily.objects.none()

    @staticmethod
    def is_authorized_to_manage(user):
        """Check if user can manage foster families (Only DCS Officer)"""
        user_profile = getattr(user, 'profile', None)
        return user_profile and user_profile.role == 'dcs_officer'

    def list(self, request, *args, **kwargs):
        """List foster families"""
        user_profile = getattr(request.user, 'profile', None)
        # Both DCS Officer and Orphanage Admin can view (but different subsets)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """Get foster family details"""
        user_profile = getattr(request.user, 'profile', None)
        if not (user_profile and user_profile.role in ['dcs_officer', 'orphanage_admin']):
            raise PermissionDenied("Only DCS Officer and Orphanage Admin can view foster families")
        return super().retrieve(request, *args, **kwargs)

    def perform_create(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only DCS Officer can create foster families")
        serializer.save()

    def perform_update(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only DCS Officer can update foster families")
        serializer.save()

    def perform_destroy(self, instance):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only DCS Officer can delete foster families")
        instance.delete()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a foster family"""
        family = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can approve foster families")
        
        family.approved = True
        family.approved_by = request.user
        family.approved_date = timezone.now().date()
        family.save()
        
        return Response(
            {'status': 'Family approved', 'family': FosterFamilySerializer(family).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a foster family"""
        family = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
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
        user_profile = getattr(self.request.user, 'profile', None)
        
        # Orphanage admin can see PENDING, APPROVED, REJECTED, and SUBMITTED_TO_DCS requests
        # But NOT CANCELLED requests
        if user_profile and user_profile.role == 'orphanage_admin':
            queryset = queryset.filter(
                status__in=['Pending', 'Approved', 'Rejected', 'Submitted to DCS']
            )
        
        return queryset

    def perform_create(self, serializer):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'orphanage_admin'):
            raise PermissionDenied("Only Orphanage Admin can create placement requests")
        serializer.save(requested_by=self.request.user)

    def perform_update(self, serializer):
        instance = serializer.save()
        user_profile = getattr(self.request.user, 'profile', None)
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
        user_profile = getattr(request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can approve placements")
        
        placement.status = 'Approved'
        placement.reviewed_by = request.user
        placement.reviewed_date = timezone.now()
        placement.save()
        
        return Response(
            {'status': 'Placement approved', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a placement request"""
        placement = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        if not (user_profile and user_profile.role == 'dcs_officer'):
            raise PermissionDenied("Only DCS Officer can reject placements")
        
        placement.status = 'Rejected'
        placement.reviewed_by = request.user
        placement.reviewed_date = timezone.now()
        placement.review_notes = request.data.get('review_notes', '')
        placement.save()
        
        return Response(
            {'status': 'Placement rejected', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def submit_to_dcs(self, request, pk=None):
        """Submit placement request with supporting documents to DCS for review"""
        placement = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        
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
        
        return Response(
            {'status': 'Request submitted to DCS', 'placement': PlacementRequestSerializer(placement).data},
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['post'])
    def upload_document(self, request, pk=None):
        """Upload supporting document to a placement request"""
        placement = self.get_object()
        user_profile = getattr(request.user, 'profile', None)
        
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
        user_profile = getattr(user, 'profile', None)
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
        user_profile = getattr(self.request.user, 'profile', None)
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can upload documents")
        serializer.save(uploaded_by=self.request.user)

    def perform_destroy(self, instance):
        user_profile = getattr(self.request.user, 'profile', None)
        if not (user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can delete documents")
        instance.delete()
