from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from notifications.models import Notification


class NotificationAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user1 = User.objects.create_user(username='alice', password='pass')
        self.user2 = User.objects.create_user(username='bob', password='pass')
        # create notifications for both
        Notification.objects.create(recipient=self.user1, message='Hello Alice')
        Notification.objects.create(recipient=self.user2, message='Hello Bob')

    def test_user_sees_only_their_notifications(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/api/notifications/notifications/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['recipient'], self.user1.id)
        self.assertEqual(data[0]['message'], 'Hello Alice')

    def test_mark_as_read_and_delete(self):
        self.client.force_authenticate(user=self.user1)
        notif = Notification.objects.create(recipient=self.user1, message='Unread test')
        # mark as read
        resp = self.client.patch(f'/api/notifications/notifications/{notif.id}/', {'read': True}, format='json')
        self.assertEqual(resp.status_code, 200)
        notif.refresh_from_db()
        self.assertTrue(notif.read)
        # delete
        resp = self.client.delete(f'/api/notifications/notifications/{notif.id}/')
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Notification.objects.filter(id=notif.id).exists())

    def test_anonymous_cannot_access(self):
        response = self.client.get('/api/notifications/notifications/')
        # permission class returns 403 for unauthenticated users
        self.assertEqual(response.status_code, 403)
