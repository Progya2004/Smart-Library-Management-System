"""
accounts/forms.py
All forms for authentication and student management.
Uses Django's built-in form validation — no external libraries needed.
"""
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import StudentProfile

DEPARTMENTS = [
    ('', '— Select Department —'),
    ('Computer Science', 'Computer Science'),
    ('Information Technology', 'Information Technology'),
    ('Electronics & Communication', 'Electronics & Communication'),
    ('Mechanical Engineering', 'Mechanical Engineering'),
    ('Civil Engineering', 'Civil Engineering'),
    ('Electrical Engineering', 'Electrical Engineering'),
    ('Mathematics', 'Mathematics'),
    ('Physics', 'Physics'),
    ('Chemistry', 'Chemistry'),
    ('Business Administration', 'Business Administration'),
    ('Commerce', 'Commerce'),
    ('Arts & Humanities', 'Arts & Humanities'),
    ('Other', 'Other'),
]


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'autocomplete': 'username',
            'class': 'form-input',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'autocomplete': 'current-password',
            'class': 'form-input',
        })
    )


class StudentRegistrationForm(forms.Form):
    """
    Used by students to self-register.
    Creates both User and StudentProfile records.
    """
    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'First Name', 'class': 'form-input'})
    )
    last_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Last Name', 'class': 'form-input'})
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Username', 'class': 'form-input'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'Email Address', 'class': 'form-input'})
    )
    student_id = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'placeholder': 'Student ID (e.g. STU2024001)', 'class': 'form-input'})
    )
    department = forms.ChoiceField(
        choices=DEPARTMENTS,
        widget=forms.Select(attrs={'class': 'form-input'})
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Phone (optional)', 'class': 'form-input'})
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Password', 'class': 'form-input'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm Password', 'class': 'form-input'})
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip().upper()
        if StudentProfile.objects.filter(student_id=sid).exists():
            raise forms.ValidationError('This Student ID is already registered.')
        return sid

    def clean_department(self):
        dept = self.cleaned_data['department']
        if not dept:
            raise forms.ValidationError('Please select a department.')
        return dept

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Passwords do not match.')
        if p1:
            try:
                validate_password(p1)
            except forms.ValidationError as e:
                self.add_error('password1', e)
        return cleaned


class StudentAddForm(forms.Form):
    """
    Used by librarians to manually add a student.
    Similar to registration but admin-controlled.
    """
    first_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-input'}))
    last_name  = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-input'}))
    username   = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-input'}))
    email      = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-input'}))
    student_id = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-input'}))
    department = forms.ChoiceField(choices=DEPARTMENTS, widget=forms.Select(attrs={'class': 'form-input'}))
    phone      = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    password   = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-input'}),
        help_text='Temporary password. Student should change it after first login.'
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip().upper()
        if StudentProfile.objects.filter(student_id=sid).exists():
            raise forms.ValidationError('This Student ID is already registered.')
        return sid

    def clean_department(self):
        dept = self.cleaned_data['department']
        if not dept:
            raise forms.ValidationError('Please select a department.')
        return dept


class StudentEditForm(forms.Form):
    """
    Used by librarians to update student information.
    Does not change username or password.
    """
    first_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-input'}))
    last_name  = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-input'}))
    email      = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-input'}))
    student_id = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-input'}))
    department = forms.ChoiceField(choices=DEPARTMENTS, widget=forms.Select(attrs={'class': 'form-input'}))
    phone      = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))

    def __init__(self, *args, **kwargs):
        self.instance = kwargs.pop('instance', None)
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email=email)
        if self.instance:
            qs = qs.exclude(pk=self.instance.user.pk)
        if qs.exists():
            raise forms.ValidationError('Another account with this email already exists.')
        return email

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip().upper()
        qs = StudentProfile.objects.filter(student_id=sid)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Another student has this Student ID.')
        return sid

    def clean_department(self):
        dept = self.cleaned_data['department']
        if not dept:
            raise forms.ValidationError('Please select a department.')
        return dept
