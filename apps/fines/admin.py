"""
fines/admin.py
Django admin models configuration for Fine and FinePayment.
"""
from django.contrib import admin
from .models import Fine, FinePayment


class FinePaymentInline(admin.TabularInline):
    model = FinePayment
    extra = 0
    fields = ('amount_paid', 'payment_method', 'transaction_reference', 'processed_by', 'paid_at')
    readonly_fields = ('paid_at',)


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'amount', 'days_overdue', 'is_paid', 'is_waived', 'created_at')
    list_filter = ('is_paid', 'is_waived', 'created_at')
    search_fields = ('student__student_id', 'student__user__first_name', 'student__user__last_name')
    readonly_fields = ('created_at',)
    inlines = [FinePaymentInline]


@admin.register(FinePayment)
class FinePaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'fine', 'amount_paid', 'payment_method', 'transaction_reference', 'processed_by', 'paid_at')
    list_filter = ('payment_method', 'paid_at')
    search_fields = ('transaction_reference', 'fine__student__student_id')
    readonly_fields = ('paid_at',)
