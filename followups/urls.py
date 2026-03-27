from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    FollowUpVisitViewSet, WelfareAssessmentViewSet, 
    SocialWorkerAssignmentViewSet, CaseNoteViewSet, CaseRiskViewSet, CaseAccessLogViewSet
)
from .dcs_dashboard_views import DCSDashboardViewSet, DCSOfficerManagementViewSet
from .social_worker_dashboard_views import SocialWorkerDashboardViewSet, SocialWorkerFollowUpManagementViewSet

app_name = 'followups'

router = DefaultRouter()
router.register(r'assignments', SocialWorkerAssignmentViewSet, basename='assignments')
router.register(r'visits', FollowUpVisitViewSet, basename='visits')
router.register(r'assessments', WelfareAssessmentViewSet, basename='assessments')
router.register(r'case-notes', CaseNoteViewSet, basename='case-notes')
router.register(r'case-risks', CaseRiskViewSet, basename='case-risks')
router.register(r'case-access-logs', CaseAccessLogViewSet, basename='case-access-logs')
router.register(r'dcs-dashboard', DCSDashboardViewSet, basename='dcs-dashboard')
router.register(r'dcs-management', DCSOfficerManagementViewSet, basename='dcs-management')
router.register(r'social-worker-dashboard', SocialWorkerDashboardViewSet, basename='social-worker-dashboard')
router.register(r'social-worker-management', SocialWorkerFollowUpManagementViewSet, basename='social-worker-management')

urlpatterns = [
    path('', include(router.urls)),
]
