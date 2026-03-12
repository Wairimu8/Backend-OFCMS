from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserProfile, Role
from .models import Child, PlacementDocument


class PlacementDocumentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.child = Child.objects.create(
            first_name='Test',
            last_name='Child',
            date_of_birth='2017-05-05',
            gender='M',
            registration_number='CH100'
        )
        # create admin profile
        self.admin_user = User.objects.create_user(username='admin', password='adminpass')
        self.admin_user.is_staff = False
        self.admin_user.save()
        UserProfile.objects.create(user=self.admin_user, role=Role.ORPHANAGE_ADMIN)
        # create social worker for control
        self.sw_user = User.objects.create_user(username='sw', password='swpass')
        UserProfile.objects.create(user=self.sw_user, role=Role.SOCIAL_WORKER)

    def test_admin_cannot_upload_social_worker_report(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/childplacement/documents/', {
            'child': self.child.id,
            'document_type': 'Welfare Report',
            'document_title': 'Fake report',
            # minimal required fields except file; use blank for simplicity
            'document_date': '2026-01-01'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_social_worker_can_upload_social_worker_report(self):
        self.client.force_authenticate(user=self.sw_user)
        response = self.client.post('/api/childplacement/documents/', {
            'child': self.child.id,
            'document_type': 'Welfare Report',
            'document_title': 'Legit report',
            'document_date': '2026-01-01'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
