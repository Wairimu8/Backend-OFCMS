from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from rest_framework.authtoken import views as drf_views

app_name = 'accounts'

router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='users')
router.register(r'profiles', views.UserProfileViewSet, basename='profiles')
router.register(r'orphanages', views.OrphanageViewSet, basename='orphanages')

urlpatterns = [
    path('', include(router.urls)),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('user-list/', views.UserListAPIView.as_view(), name='user_list'),
    path('token-auth/', drf_views.obtain_auth_token, name='token_auth'),
]
