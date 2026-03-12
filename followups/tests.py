from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from accounts.models import UserProfile, Role
from ChildPlacement.models import Child
from .models import FollowUpVisit


class FollowUpAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create social worker
        self.sw_user = User.objects.create_user(username='sw', password='swpass')
        UserProfile.objects.create(user=self.sw_user, role=Role.SOCIAL_WORKER)
        
        # Create admin
        self.admin_user = User.objects.create_user(username='admin', password='adminpass')
        self.admin_user.is_staff = True
        self.admin_user.save()
        UserProfile.objects.create(user=self.admin_user, role=Role.ORPHANAGE_ADMIN)
        
        # Create test child
        self.child = Child.objects.create(
            first_name='Jane',
            last_name='Smith',
            date_of_birth='2016-01-01',
            gender='F',
            registration_number='CH002'
        )

    def test_create_followup_visit(self):
        """Test creating follow-up visit"""
        self.client.force_authenticate(user=self.sw_user)
        
        response = self.client.post('/api/followups/visits/', {
            'child': self.child.id,
            'scheduled_date': '2026-03-01',
            'notes': 'Regular check-in'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_mark_visit_completed(self):
        """Test marking visit as completed"""
        visit = FollowUpVisit.objects.create(
            child=self.child,
            scheduled_by=self.sw_user,
            scheduled_date='2026-02-20',
            status='Scheduled'
        )
        
        self.client.force_authenticate(user=self.sw_user)
        response = self.client.post(f'/api/followups/visits/{visit.id}/mark_completed/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'completed')

    def test_admin_cannot_schedule_visit(self):
        """Orphanage administrator should be blocked from scheduling visits"""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/followups/visits/', {
            'child': self.child.id,
            'scheduled_date': '2026-03-01',
            'notes': 'Attempt by admin'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_cannot_mark_visit_completed(self):
        """Orphanage administrator should not be allowed to change visit status"""
        visit = FollowUpVisit.objects.create(
            child=self.child,
            scheduled_by=self.sw_user,
            scheduled_date='2026-02-20',
            status='Scheduled'
        )
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(f'/api/followups/visits/{visit.id}/mark_completed/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dcs_cannot_schedule_visit(self):
        """DCS officers should not be able to schedule new visits"""
        dcs_user = User.objects.create_user(username='dcs2', password='dcspass2')
        UserProfile.objects.create(user=dcs_user, role=Role.DCS_OFFICER)
        self.client.force_authenticate(user=dcs_user)
        response = self.client.post('/api/followups/visits/', {
            'child': self.child.id,
            'scheduled_date': '2026-04-01',
            'notes': 'DCS attempt'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dcs_can_mark_visit_completed(self):
        """DCS officer may mark visit completed"""
        visit = FollowUpVisit.objects.create(
            child=self.child,
            scheduled_by=self.sw_user,
            scheduled_date='2026-02-20',
            status='Scheduled'
        )
        dcs_user = User.objects.create_user(username='dcs3', password='dcspass3')
        UserProfile.objects.create(user=dcs_user, role=Role.DCS_OFFICER)
        self.client.force_authenticate(user=dcs_user)
        response = self.client.post(f'/api/followups/visits/{visit.id}/mark_completed/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'completed')
