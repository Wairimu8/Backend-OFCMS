from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FollowUpVisitViewSet, WelfareAssessmentViewSet, SocialWorkerAssignmentViewSet, CaseNoteViewSet

app_name = 'followups'

router = DefaultRouter()
router.register(r'assignments', SocialWorkerAssignmentViewSet, basename='assignments')
router.register(r'visits', FollowUpVisitViewSet, basename='visits')
router.register(r'assessments', WelfareAssessmentViewSet, basename='assessments')
router.register(r'case-notes', CaseNoteViewSet, basename='case-notes')

urlpatterns = [
    path('', include(router.urls)),
]
