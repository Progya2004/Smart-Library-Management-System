"""
accounts/tests.py
Unit tests for student registration, profile extensions, and role verification.
"""
from django.test import TestCase
from django.contrib.auth.models import User
from apps.accounts.models import StudentProfile


class AccountsModelTests(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="librarian1", email="lib@lib.com", password="pass", is_staff=True
        )
        self.student_user = User.objects.create_user(
            username="stu1", email="stu@stu.com", password="pass", is_staff=False
        )
        self.profile = StudentProfile.objects.create(
            user=self.student_user,
            student_id="STU001",
            department="Computer Science"
        )

    def test_student_profile_properties(self):
        self.assertEqual(self.profile.full_name, "stu1")
        self.assertEqual(self.profile.email, "stu@stu.com")
        self.assertTrue(self.profile.account_active)
        self.assertEqual(str(self.profile), "STU001 — stu1")

    def test_role_identification(self):
        self.assertTrue(self.staff_user.is_staff)
        self.assertFalse(self.student_user.is_staff)

    def test_password_reset_email_and_single_use(self):
        from django.core import mail
        from django.urls import reverse
        from urllib.parse import urlsplit

        request_url = reverse('accounts:password_reset')
        for email in ('unknown@example.com', self.student_user.email):
            response = self.client.post(request_url, {'email': email})
            self.assertRedirects(response, reverse('accounts:password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith('http'))
        path = urlsplit(link).path
        landing = self.client.get(path)
        password = 'Library-Example-0791'
        result = self.client.post(landing.url, {'new_password1': password, 'new_password2': password})
        self.assertRedirects(result, reverse('accounts:password_reset_complete'))
        self.assertTrue(self.client.login(username='stu1', password=password))
        self.assertContains(self.client.get(path), 'already been used')
