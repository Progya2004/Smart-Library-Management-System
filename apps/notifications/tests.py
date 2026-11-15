"""
notifications/tests.py
Unit tests for notification creation and cron endpoint authentication.
"""
from django.test import TestCase, Client
from django.contrib.auth.models import User
from unittest.mock import patch
from apps.notifications.models import Notification


class NotificationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="notify_user", password="secretpassword")
        self.client = Client()

    def test_send_notification(self):
        note = Notification.send(
            user=self.user,
            ntype="general",
            title="Welcome",
            message="Welcome to Smart Library!"
        )
        self.assertEqual(note.title, "Welcome")
        self.assertFalse(note.is_read)
        self.assertEqual(self.user.notifications.count(), 1)

    def test_cron_endpoint_unauthorized(self):
        """Unauthenticated requests must be rejected with 403."""
        with patch('apps.notifications.views.config', return_value="prod-cron-secret"):
            res = self.client.get('/notifications/cron/send-overdue/')
            self.assertEqual(res.status_code, 403)

    def test_cron_endpoint_authorized(self):
        """Requests with valid Authorization Bearer token must succeed."""
        with patch('apps.notifications.views.config', return_value="prod-cron-secret"):
            res = self.client.get(
                '/notifications/cron/send-overdue/',
                HTTP_AUTHORIZATION='Bearer prod-cron-secret'
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()['status'], 'success')
