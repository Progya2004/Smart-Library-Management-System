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
