from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SocialWorkerAssignmentViewSet, CaseNoteViewSet, 
    FollowUpVisitViewSet, WelfareAssessmentViewSet
)
from .dcs_dashboard_views import DCSDashboardViewSet, DCSOfficerManagementViewSet
from .social_worker_dashboard_views import SocialWorkerDashboardViewSet, SocialWorkerFollowUpManagementViewSet

router = DefaultRouter()
router.register(r'assignments', SocialWorkerAssignmentViewSet, basename='assignment')
router.register(r'visits', FollowUpVisitViewSet, basename='visit')
router.register(r'assessments', WelfareAssessmentViewSet, basename='assessment')
router.register(r'case-notes', CaseNoteViewSet, basename='case-note')
router.register(r'dcs-dashboard', DCSDashboardViewSet, basename='dcs-dashboard')
router.register(r'dcs-management', DCSOfficerManagementViewSet, basename='dcs-management')
router.register(r'social-worker-dashboard', SocialWorkerDashboardViewSet, basename='social-worker-dashboard')
router.register(r'social-worker-management', SocialWorkerFollowUpManagementViewSet, basename='social-worker-management')

urlpatterns = [
    path('', include(router.urls)),
]
