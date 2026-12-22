"""
circulation/forms.py
Forms for checking out and returning books, with strict business validation.
"""
from django import forms
from datetime import date
from django.utils import timezone
from .models import IssueRecord
from apps.accounts.models import StudentProfile
from apps.books.models import BookCopy, Book, LibraryConfig


class IssueBookForm(forms.Form):
    student_id = forms.CharField(
        max_length=50,
        label="Student ID",
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter Student ID (e.g. STU2024001)',
            'autocomplete': 'off'
        })
    )
    copy_code = forms.CharField(
        max_length=50,
        label="Book Copy Barcode",
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Scan or enter copy barcode (e.g. 9780132350884-01)',
            'autocomplete': 'off'
        })
    )
    issue_date = forms.DateField(
        initial=date.today,
        widget=forms.DateInput(attrs={'class': 'form-input', 'type': 'date'})
    )
    due_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-input', 'type': 'date'})
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Optional checkout notes...'})
    )

    def __init__(self, *args, **kwargs):
        initial_book = kwargs.pop('initial_book', None)
        super().__init__(*args, **kwargs)
        if not self.is_bound and not self.initial.get('due_date'):
            self.fields['due_date'].initial = IssueRecord.calculate_default_due_date()

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip().upper()
        try:
            student = StudentProfile.objects.select_related('user').get(student_id=sid)
        except StudentProfile.DoesNotExist:
            raise forms.ValidationError(f"Student with ID '{sid}' not found.")

        if not student.account_active:
            raise forms.ValidationError("This student's library account is deactivated.")

        # Check borrowing limit
        limit_str = LibraryConfig.get('borrow_limit', '3')
        try:
            limit = int(limit_str)
        except (ValueError, TypeError):
            limit = 3

        active_count = student.issue_records.filter(status='issued').count()
        if active_count >= limit:
            raise forms.ValidationError(
                f"Student has reached the maximum borrowing limit of {limit} book(s) "
                f"(currently holding {active_count} issued books)."
            )

        self.cleaned_student = student
        return sid

    def clean_copy_code(self):
        code = self.cleaned_data['copy_code'].strip().upper()
        try:
            copy = BookCopy.objects.select_related('book').get(copy_code=code)
        except BookCopy.DoesNotExist:
            raise forms.ValidationError(f"Book copy with barcode '{code}' was not found.")

        if not copy.is_available:
            raise forms.ValidationError(
                f"This copy ({copy.copy_code}) is currently checked out or unavailable."
            )

        self.cleaned_copy = copy
        return code

    def clean(self):
        cleaned = super().clean()
        issue_d = cleaned.get('issue_date')
        due_d = cleaned.get('due_date')

        if issue_d and due_d:
            if due_d < issue_d:
                self.add_error('due_date', 'Due date cannot be before the issue date.')
        return cleaned


class ReturnBookForm(forms.Form):
    def __init__(self, *args, issue_date, **kwargs):
        self.issue_date = issue_date
        super().__init__(*args, **kwargs)

    def clean_return_date(self):
        returned = self.cleaned_data['return_date']
        if not self.issue_date <= returned <= timezone.localdate():
            raise forms.ValidationError('Choose a date from the checkout date through today.')
        return returned

    return_date = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={'class': 'form-input', 'type': 'date'})
    )
    condition = forms.ChoiceField(
        choices=BookCopy.CONDITION_CHOICES,
        label="Copy Condition upon Return",
        widget=forms.Select(attrs={'class': 'form-input'})
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Optional return remarks...'})
    )
