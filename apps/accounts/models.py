"""
accounts/models.py
Defines StudentProfile which extends Django's built-in User model.
One-to-one relationship: every student has exactly one User record + one StudentProfile.
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class StudentProfile(models.Model):
    """
    Extends Django's User with student-specific fields.
    The User record holds: username, email, password, first_name, last_name, is_active.
    StudentProfile holds: student_id, phone, department, registered_at.
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile'
    )
    student_id = models.CharField(
        max_length=20,
        unique=True,
        help_text='Unique student identifier (e.g. STU2024001)'
    )
    phone = models.CharField(max_length=20, blank=True, default='')
    department = models.CharField(max_length=100)
    account_active = models.BooleanField(
        default=True,
        help_text='Deactivate to block library access without deleting the account'
    )
    registered_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'student_profiles'
        ordering = ['-registered_at']
        indexes = [
            models.Index(fields=['student_id']),
            models.Index(fields=['department']),
        ]
        verbose_name = 'Student Profile'
        verbose_name_plural = 'Student Profiles'

    def __str__(self):
        return f'{self.student_id} — {self.user.get_full_name()}'

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username

    @property
    def email(self):
        return self.user.email

    def get_active_issues_count(self):
        return self.issue_records.filter(status='issued').count()

    def get_pending_fines_total(self):
        from django.db.models import Sum
        total = self.fines.filter(is_paid=False, is_waived=False).aggregate(
            total=Sum('amount')
        )['total']
        return total or 0
