from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import (
    FosterFamily, PlacementRequest, PlacementHistory, PlacementDocument,
    AdoptionApplication, AdoptionDocument, AdoptionHistory
)
from .serializers import (
    FosterFamilySerializer, PlacementRequestSerializer, PlacementHistorySerializer,
    PlacementDocumentSerializer, AdoptionApplicationSerializer,
    AdoptionDocumentSerializer, AdoptionHistorySerializer
)


class FosterFamilyViewSet(viewsets.ModelViewSet):
    """ViewSet for managing foster families"""
    queryset = FosterFamily.objects.all()
    serializer_class = FosterFamilySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter families based on user role"""
        user = self.request.user
        user_profile = getattr(user, 'profile', None)
        
        # DCS Officers and admin users can see all families
        if user_profile and user_profile.role in ['dcs_officer', 'admin']:
            return FosterFamily.objects.all()
        
        # Orphanage admins and social workers can only see families for their orphanage
        if user_profile and hasattr(user_profile, 'orphanage') and user_profile.orphanage:
            return FosterFamily.objects.filter(orphanage=user_profile.orphanage)
        
        return FosterFamily.objects.all()
    
    @action(detail=False, methods=['get'])
    def approved(self, request):
        """Get all approved foster families"""
        families = self.get_queryset().filter(approval_status='Approved')
        serializer = self.get_serializer(families, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending approval families"""
        families = self.get_queryset().filter(approval_status='Pending Approval')
        serializer = self.get_serializer(families, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a foster family"""
        family = self.get_object()
        family.approval_status = 'Approved'
        family.approved = True
        family.approved_by = request.user
        family.approved_date = timezone.now().date()
        family.save()
        serializer = self.get_serializer(family)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a foster family"""
        family = self.get_object()
        family.approval_status = 'Rejected'
        family.approved = False
        family.rejection_reason = request.data.get('reason', '')
        family.save()
        serializer = self.get_serializer(family)
        return Response(serializer.data)


class PlacementRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for managing placement requests"""
    queryset = PlacementRequest.objects.all()
    serializer_class = PlacementRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter placement requests based on user role"""
        user = self.request.user
        user_profile = getattr(user, 'profile', None)
        
        # DCS Officers and admin users can see all placement requests
        if user_profile and user_profile.role in ['dcs_officer', 'admin']:
            return PlacementRequest.objects.all()
        
        # Orphanage admins can only see requests for their orphanage
        if user_profile and hasattr(user_profile, 'orphanage') and user_profile.orphanage:
            return PlacementRequest.objects.filter(family__orphanage=user_profile.orphanage)
        
        # Social workers can see requests for their assigned orphanage
        if user_profile and hasattr(user_profile, 'orphanage') and user_profile.orphanage:
            return PlacementRequest.objects.filter(family__orphanage=user_profile.orphanage)
        
        return PlacementRequest.objects.all()
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending placement requests"""
        requests = self.get_queryset().filter(status='Pending')
        serializer = self.get_serializer(requests, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve a placement request"""
        placement_request = self.get_object()
        placement_request.status = 'Approved'
        placement_request.reviewed_by = request.user
        placement_request.reviewed_date = timezone.now()
        placement_request.review_notes = request.data.get('review_notes', '')
        placement_request.save()
        serializer = self.get_serializer(placement_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject a placement request"""
        placement_request = self.get_object()
        placement_request.status = 'Rejected'
        placement_request.reviewed_by = request.user
        placement_request.reviewed_date = timezone.now()
        placement_request.review_notes = request.data.get('review_notes', '')
        placement_request.save()
        serializer = self.get_serializer(placement_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def submit_to_dcs(self, request, pk=None):
        """Submit placement request to DCS"""
        placement_request = self.get_object()
        placement_request.status = 'Submitted to DCS'
        placement_request.submitted_to_dcs_date = timezone.now()
        placement_request.save()
        serializer = self.get_serializer(placement_request)
        return Response(serializer.data)


class PlacementHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for managing placement history"""
    queryset = PlacementHistory.objects.all()
    serializer_class = PlacementHistorySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter placement history based on user's orphanage"""
        user = self.request.user
        if hasattr(user, 'profile') and hasattr(user.profile, 'orphanage'):
            return PlacementHistory.objects.filter(family__orphanage=user.profile.orphanage)
        return PlacementHistory.objects.all()
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active placements"""
        placements = self.get_queryset().filter(end_date__isnull=True)
        serializer = self.get_serializer(placements, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def end_placement(self, request, pk=None):
        """End a placement"""
        placement = self.get_object()
        placement.end_date = timezone.now().date()
        placement.save()
        serializer = self.get_serializer(placement)
        return Response(serializer.data)


class PlacementDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing placement documents"""
    queryset = PlacementDocument.objects.all()
    serializer_class = PlacementDocumentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter documents based on user's orphanage"""
        user = self.request.user
        if hasattr(user, 'profile') and hasattr(user.profile, 'orphanage'):
            return PlacementDocument.objects.filter(
                placement_request__family__orphanage=user.profile.orphanage
            )
        return PlacementDocument.objects.all()
    
    def perform_create(self, serializer):
        """Set the user who uploaded the document"""
        serializer.save(uploaded_by=self.request.user)


class AdoptionApplicationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing adoption applications"""
    queryset = AdoptionApplication.objects.all()
    serializer_class = AdoptionApplicationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter adoption applications based on user's orphanage"""
        user = self.request.user
        if hasattr(user, 'profile') and hasattr(user.profile, 'orphanage'):
            return AdoptionApplication.objects.filter(
                family__orphanage=user.profile.orphanage
            )
        return AdoptionApplication.objects.all()
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get all pending adoption applications"""
        applications = self.get_queryset().filter(status='Submitted')
        serializer = self.get_serializer(applications, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve an adoption application"""
        application = self.get_object()
        application.status = 'Approved'
        application.reviewed_by = request.user
        application.reviewed_date = timezone.now()
        application.review_notes = request.data.get('review_notes', '')
        application.save()
        serializer = self.get_serializer(application)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject an adoption application"""
        application = self.get_object()
        application.status = 'Rejected'
        application.reviewed_by = request.user
        application.reviewed_date = timezone.now()
        application.review_notes = request.data.get('review_notes', '')
        application.save()
        serializer = self.get_serializer(application)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def finalize(self, request, pk=None):
        """Finalize an adoption"""
        application = self.get_object()
        application.status = 'Completed'
        application.finalization_date = timezone.now().date()
        application.save()
        
        # Create adoption history record
        AdoptionHistory.objects.update_or_create(
            adoption_application=application,
            defaults={
                'child': application.child,
                'family': application.family,
                'finalization_date': application.finalization_date,
                'finalized_by': request.user,
                'court_order_number': request.data.get('court_order_number', ''),
                'legal_name': request.data.get('legal_name', ''),
                'notes': request.data.get('notes', ''),
            }
        )
        
        serializer = self.get_serializer(application)
        return Response(serializer.data)


class AdoptionDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing adoption documents"""
    queryset = AdoptionDocument.objects.all()
    serializer_class = AdoptionDocumentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter documents based on user's orphanage"""
        user = self.request.user
        if hasattr(user, 'profile') and hasattr(user.profile, 'orphanage'):
            return AdoptionDocument.objects.filter(
                adoption_application__family__orphanage=user.profile.orphanage
            )
        return AdoptionDocument.objects.all()
    
    def perform_create(self, serializer):
        """Set the user who uploaded the document"""
        serializer.save(uploaded_by=self.request.user)


class AdoptionHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for viewing adoption history"""
    queryset = AdoptionHistory.objects.all()
    serializer_class = AdoptionHistorySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter adoption history based on user's orphanage"""
        user = self.request.user
        if hasattr(user, 'profile') and hasattr(user.profile, 'orphanage'):
            return AdoptionHistory.objects.filter(
                family__orphanage=user.profile.orphanage
            )
        return AdoptionHistory.objects.all()
