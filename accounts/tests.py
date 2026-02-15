from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from .models import UserProfile, Role


class AccountsTestCase(TestCase):
    def test_create_user_profile(self):
        user = User.objects.create_user(username='tester', password='testpass')
        profile = UserProfile.objects.create(user=user, role=Role.SOCIAL_WORKER)
        self.assertEqual(profile.user.username, 'tester')
        self.assertEqual(profile.role, Role.SOCIAL_WORKER)


class AuthAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_user(self):
        """Test user registration"""
        response = self.client.post('/api/accounts/register/', {
            'username': 'testuser',
            'password': 'testpass123',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'social_worker'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_login_user(self):
        """Test user login"""
        User.objects.create_user(username='testuser', password='testpass123')
        response = self.client.post('/api/accounts/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)

    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.client.post('/api/accounts/login/', {
            'username': 'nonexistent',
            'password': 'wrongpass'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
