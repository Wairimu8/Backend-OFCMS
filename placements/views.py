from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from .models import FosterFamily, PlacementRequest, PlacementHistory
from .serializers import FosterFamilySerializer, PlacementRequestSerializer, PlacementHistorySerializer


class FosterFamilyViewSet(viewsets.ModelViewSet):
    queryset = FosterFamily.objects.all()
    serializer_class = FosterFamilySerializer
    permission_classes = [permissions.IsAuthenticated]

    @staticmethod
    def is_authorized_to_manage(user):
        """Check if user can manage foster families (Orphanage Admin or DCS Officer)"""
        user_profile = getattr(user, 'profile', None)
        return user_profile and user_profile.role in ['orphanage_admin', 'dcs_officer']

    def perform_create(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can create foster families")
        serializer.save()

    def perform_update(self, serializer):
        if not self.is_authorized_to_manage(self.request.user):
            raise PermissionDenied("Only Orphanage Admin or DCS Officer can update foster families")
        serializer.save()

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
