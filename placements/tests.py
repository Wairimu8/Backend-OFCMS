from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserProfile, Role
from placements.models import FosterFamily, PlacementRequest
from ChildPlacement.models import Child


class PlacementAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create admin user
        self.admin_user = User.objects.create_user(username='admin', password='adminpass')
        self.admin_user.is_staff = True
        self.admin_user.save()
        UserProfile.objects.create(user=self.admin_user, role=Role.ORPHANAGE_ADMIN)
        
        # Create DCS officer
        self.dcs_user = User.objects.create_user(username='dcs', password='dcspass')
        UserProfile.objects.create(user=self.dcs_user, role=Role.DCS_OFFICER)
        
        # Create test child
        self.child = Child.objects.create(
            first_name='John',
            last_name='Doe',
            date_of_birth='2015-01-01',
            gender='M',
            registration_number='CH001'
        )

    def test_create_foster_family_unauthorized(self):
        """Test unauthorized user cannot create foster family"""
        user = User.objects.create_user(username='social_worker', password='swpass')
        UserProfile.objects.create(user=user, role=Role.SOCIAL_WORKER)
        self.client.force_authenticate(user=user)
        
        response = self.client.post('/api/placements/families/', {
            'family_name': 'Smith Family',
            'address': '123 Main St',
            'phone': '1234567890'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_foster_family_authorized(self):
        """Test admin can create foster family"""
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.post('/api/placements/families/', {
            'family_name': 'Smith Family',
            'address': '123 Main St',
            'phone': '1234567890',
            'email': 'smith@example.com'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_placement_request(self):
        """Test creating placement request"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Create foster family first
        family = FosterFamily.objects.create(
            family_name='Test Family',
            phone='1234567890'
        )
        
        response = self.client.post('/api/placements/requests/', {
            'child': self.child.id,
            'family': family.id
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_approve_placement_request(self):
        """Test DCS officer approves placement request"""
        family = FosterFamily.objects.create(
            family_name='Test Family',
            phone='1234567890'
        )
        request_obj = PlacementRequest.objects.create(
            child=self.child,
            family=family,
            requested_by=self.admin_user,
            status='Pending'
        )
        
        self.client.force_authenticate(user=self.dcs_user)
        response = self.client.patch(f'/api/placements/requests/{request_obj.id}/', {
            'status': 'Approved'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
