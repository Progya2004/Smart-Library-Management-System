"""
fines/models.py
Fine calculation, payment records, and librarian waiver tracking.
"""
from decimal import Decimal
from django.db import models
from django.db.models.functions import Greatest
from django.contrib.auth.models import User
from django.utils import timezone
from apps.accounts.models import StudentProfile
from apps.circulation.models import IssueRecord
from apps.books.models import LibraryConfig


class FineQuerySet(models.QuerySet):
    def unpaid_amount(self):
        """Uncollected portion of the selected fines, including partial payments."""
        return self.annotate(
            paid=models.Sum('payments__amount_paid', default=0),
        ).aggregate(total=models.Sum(
            Greatest(models.F('amount') - models.F('paid'),
                                      models.Value(Decimal('0'))), default=0,
        ))['total']


class Fine(models.Model):
    objects = FineQuerySet.as_manager()

    issue_record = models.OneToOneField(
        IssueRecord,
        on_delete=models.CASCADE,
        related_name='fine'
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.RESTRICT,
        related_name='fines'
    )
    days_overdue = models.PositiveIntegerField(default=0)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_paid = models.BooleanField(default=False)
    is_waived = models.BooleanField(default=False)
    waived_reason = models.TextField(blank=True, default='')
    waived_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waived_fines'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'fines'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['student', 'is_paid']),
            models.Index(fields=['is_paid', 'is_waived']),
        ]
        verbose_name = 'Fine'
        verbose_name_plural = 'Fines'

    def __str__(self):
        return f"Fine: ₹{self.amount} ({self.student.student_id}) - {'Paid' if self.is_paid else 'Unpaid'}"

    @property
    def balance(self):
        if self.is_paid or self.is_waived:
            return Decimal('0.00')
        paid = self.payments.aggregate(total=models.Sum('amount_paid', default=0))['total']
        return max(Decimal('0.00'), self.amount - paid)

    @property
    def is_outstanding(self):
        return not self.is_paid and not self.is_waived

    @classmethod
    def compute_fine_amount(cls, days):
        if days <= 0:
            return 0.00
        rate_str = LibraryConfig.get('fine_per_day', '5.00')
        try:
            rate = float(rate_str)
        except (ValueError, TypeError):
            rate = 5.00
        return round(days * rate, 2)


class FinePayment(models.Model):
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('upi', 'UPI / QR'),
        ('card', 'Debit / Credit Card'),
        ('bank_transfer', 'Bank Transfer'),
        ('other', 'Other'),
    ]

    fine = models.ForeignKey(Fine, on_delete=models.CASCADE, related_name='payments')
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at = models.DateTimeField(default=timezone.now)
    processed_by = models.ForeignKey(User, on_delete=models.RESTRICT, related_name='processed_payments')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    transaction_reference = models.CharField(max_length=100, blank=True, default='', help_text='Receipt or transaction number')

    class Meta:
        db_table = 'fine_payments'
        ordering = ['-paid_at']
        verbose_name = 'Fine Payment'
        verbose_name_plural = 'Fine Payments'

    def __str__(self):
        return f"Payment ₹{self.amount_paid} for Fine #{self.fine.id} ({self.payment_method})"
