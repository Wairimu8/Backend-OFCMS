from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FollowUpVisitViewSet, WelfareAssessmentViewSet

app_name = 'followups'

router = DefaultRouter()
router.register(r'visits', FollowUpVisitViewSet, basename='visits')
router.register(r'assessments', WelfareAssessmentViewSet, basename='assessments')

urlpatterns = [
    path('', include(router.urls)),
]
