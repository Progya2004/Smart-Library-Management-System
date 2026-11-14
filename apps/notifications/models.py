"""
notifications/models.py
Notification system for due dates, overdue alerts, reservation readiness, and fines.
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Notification(models.Model):
    TYPE_CHOICES = [
        ('due_soon', 'Due Date Approaching'),
        ('overdue', 'Book Overdue'),
        ('reservation_available', 'Reserved Book Available'),
        ('fine_added', 'Fine Assessed'),
        ('fine_paid', 'Fine Paid'),
        ('general', 'General Notice'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='general')
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f"[{self.notification_type}] {self.user.username}: {self.title}"

    @classmethod
    def send(cls, user, ntype, title, message):
        """Helper method to create an in-app notification easily."""
        return cls.objects.create(
            user=user,
            notification_type=ntype,
            title=title,
            message=message
        )
