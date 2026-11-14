"""
circulation/admin.py
Django admin interface for IssueRecord.
"""
from django.contrib import admin
from .models import IssueRecord


@admin.register(IssueRecord)
class IssueRecordAdmin(admin.ModelAdmin):
    list_display = ('book_copy', 'student', 'issue_date', 'due_date', 'return_date', 'status')
    list_filter = ('status', 'issue_date', 'due_date')
    search_fields = (
        'book_copy__copy_code', 'book_copy__book__title',
        'student__student_id', 'student__user__first_name', 'student__user__last_name'
    )
    date_hierarchy = 'issue_date'
