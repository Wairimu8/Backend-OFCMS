from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import api_views

app_name = 'childplacement'

# DRF Router for API endpoints
api_router = DefaultRouter()
api_router.register(r'children', api_views.ChildViewSet, basename='child')
api_router.register(r'placement-cases', api_views.PlacementCaseViewSet, basename='placement_case')
api_router.register(r'health-records', api_views.HealthRecordViewSet, basename='health_record')
api_router.register(r'education-details', api_views.EducationDetailViewSet, basename='education_detail')
api_router.register(r'documents', api_views.PlacementDocumentViewSet, basename='document')
api_router.register(r'case-history', api_views.CaseHistoryViewSet, basename='case_history')
api_router.register(r'dashboard', api_views.DashboardViewSet, basename='dashboard')

urlpatterns = [
    # API endpoints
    path('api/', include(api_router.urls)),
    
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Child Management
    path('children/', views.ChildListView.as_view(), name='child_list'),
    path('children/<int:pk>/', views.ChildDetailView.as_view(), name='child_detail'),
    path('children/create/', views.ChildCreateView.as_view(), name='child_create'),
    path('children/<int:pk>/update/', views.ChildUpdateView.as_view(), name='child_update'),
    
    # Placement Case Management
    path('cases/<int:pk>/', views.PlacementCaseDetailView.as_view(), name='case_detail'),
    path('cases/create/', views.PlacementCaseCreateView.as_view(), name='case_create'),
    path('cases/<int:pk>/update/', views.PlacementCaseUpdateView.as_view(), name='case_update'),
    
    # Health Records
    path('children/<int:child_id>/health-records/', views.HealthRecordListView.as_view(), name='health_record_list'),
    path('children/<int:child_id>/health-records/create/', views.HealthRecordCreateView.as_view(), name='health_record_create'),
    
    # Education Details
    path('children/<int:pk>/education/', views.EducationDetailUpdateView.as_view(), name='education_update'),
    
    # Documents
    path('children/<int:child_id>/documents/', views.DocumentListView.as_view(), name='document_list'),
    path('children/<int:child_id>/documents/upload/', views.DocumentUploadView.as_view(), name='document_upload'),
    path('documents/<int:doc_id>/download/', views.download_document, name='document_download'),
]
