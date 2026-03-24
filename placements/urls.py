from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FosterFamilyViewSet, PlacementRequestViewSet, PlacementHistoryViewSet,
    PlacementDocumentViewSet, AdoptionApplicationViewSet, AdoptionDocumentViewSet,
    AdoptionHistoryViewSet
)

app_name = 'placements'

router = DefaultRouter()
router.register(r'families', FosterFamilyViewSet, basename='families')
router.register(r'requests', PlacementRequestViewSet, basename='requests')
router.register(r'history', PlacementHistoryViewSet, basename='history')
router.register(r'documents', PlacementDocumentViewSet, basename='documents')
router.register(r'adoptions/applications', AdoptionApplicationViewSet, basename='adoption-applications')
router.register(r'adoptions/documents', AdoptionDocumentViewSet, basename='adoption-documents')
router.register(r'adoptions/history', AdoptionHistoryViewSet, basename='adoption-history')

urlpatterns = [
    path('', include(router.urls)),
]
