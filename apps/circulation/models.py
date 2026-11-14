"""
circulation/models.py
IssueRecord entity: manages book checkouts, due dates, returns, and tracking.
Enforces business rules with atomic transactions.
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta, date
from apps.accounts.models import StudentProfile
from apps.books.models import BookCopy, LibraryConfig


class IssueRecord(models.Model):
    STATUS_CHOICES = [
        ('issued', 'Issued'),
        ('returned', 'Returned'),
        ('overdue', 'Overdue'),
    ]

    book_copy = models.ForeignKey(
        BookCopy,
        on_delete=models.RESTRICT,
        related_name='issue_records',
        help_text='Physical copy issued'
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.RESTRICT,
        related_name='issue_records',
        help_text='Borrowing student'
    )
    issued_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_issues',
        help_text='Librarian who approved the checkout'
    )
    issue_date = models.DateField(default=date.today)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='issued')
    remarks = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'issue_records'
        ordering = ['-issue_date', '-id']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['book_copy', 'status']),
            models.Index(fields=['due_date']),
            models.Index(fields=['status']),
        ]
        verbose_name = 'Issue Record'
        verbose_name_plural = 'Issue Records'

    def __str__(self):
        return f"{self.book_copy.copy_code} -> {self.student.student_id} ({self.status})"

    @property
    def is_currently_overdue(self):
        if self.status == 'returned':
            return False
        return date.today() > self.due_date

    @property
    def days_overdue(self):
        ref_date = self.return_date if self.return_date else date.today()
        if ref_date > self.due_date:
            return (ref_date - self.due_date).days
        return 0

    @classmethod
    def calculate_default_due_date(cls, start_date=None):
        if start_date is None:
            start_date = date.today()
        duration_str = LibraryConfig.get('loan_duration_days', '14')
        try:
            duration = int(duration_str)
        except (ValueError, TypeError):
            duration = 14
        return start_date + timedelta(days=duration)
