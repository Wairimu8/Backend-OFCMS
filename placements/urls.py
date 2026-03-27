from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FosterFamilyViewSet, PlacementRequestViewSet, PlacementHistoryViewSet

app_name = 'placements'

router = DefaultRouter()
router.register(r'families', FosterFamilyViewSet, basename='families')
router.register(r'requests', PlacementRequestViewSet, basename='requests')
router.register(r'history', PlacementHistoryViewSet, basename='history')

urlpatterns = [
    path('', include(router.urls)),
]
