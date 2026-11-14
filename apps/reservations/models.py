"""
reservations/models.py
Book reservation queue system with priority tracking and auto-expiry.
"""
from django.db import models
from django.utils import timezone
from datetime import timedelta
from apps.books.models import Book, LibraryConfig
from apps.accounts.models import StudentProfile


class Reservation(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active (In Queue)'),
        ('fulfilled', 'Fulfilled'),
        ('cancelled', 'Cancelled by Student'),
        ('expired', 'Expired'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='reservations')
    reserved_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    queue_position = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = 'reservations'
        ordering = ['queue_position', 'reserved_at']
        indexes = [
            models.Index(fields=['book', 'status', 'queue_position']),
            models.Index(fields=['student', 'status']),
        ]
        verbose_name = 'Reservation'
        verbose_name_plural = 'Reservations'

    def __str__(self):
        return f"{self.book.title} reserved by {self.student.student_id} [Pos: {self.queue_position}]"

    @classmethod
    def calculate_expiry(cls, from_time=None):
        if from_time is None:
            from_time = timezone.now()
        days_str = LibraryConfig.get('reservation_expiry', '7')
        try:
            days = int(days_str)
        except (ValueError, TypeError):
            days = 7
        return from_time + timedelta(days=days)

    def cancel(self):
        self.status = 'cancelled'
        self.save(update_fields=['status'])
        # Re-index queue positions for remaining active reservations on this book
        remaining = Reservation.objects.filter(book=self.book, status='active').order_by('reserved_at')
        for idx, res in enumerate(remaining, start=1):
            if res.queue_position != idx:
                res.queue_position = idx
                res.save(update_fields=['queue_position'])
