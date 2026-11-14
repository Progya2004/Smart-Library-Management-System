"""
reservations/admin.py
Django admin configuration for Book Reservations.
"""
from django.contrib import admin
from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('book', 'student', 'queue_position', 'status', 'reserved_at', 'expires_at')
    list_filter = ('status', 'reserved_at')
    search_fields = ('book__title', 'book__isbn', 'student__student_id', 'student__user__first_name')
    readonly_fields = ('reserved_at',)
