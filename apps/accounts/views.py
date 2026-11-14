"""
accounts/views.py
Full implementation — authentication + complete student management.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import Http404

from .models import StudentProfile
from .forms import LoginForm, StudentRegistrationForm, StudentAddForm, StudentEditForm


# ─── Role helpers ─────────────────────────────────────────────────────────────

def is_librarian(user):
    """Returns True only for staff/admin users."""
    return user.is_authenticated and user.is_staff


def librarian_required(view_func):
    """Decorator: restricts view to librarians/admins only."""
    return user_passes_test(is_librarian, login_url='accounts:login')(view_func)


# ─── Authentication ───────────────────────────────────────────────────────────

def login_view(request):
    """
    Custom login view.
    - Redirects already-authenticated users directly to dashboard.
    - Differentiates between admin and student redirect targets.
    """
    if request.user.is_authenticated:
        return redirect('dashboard:index')

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username']
        password = form.cleaned_data['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, 'Your account has been deactivated. Please contact the library.')
                return render(request, 'accounts/login.html', {'form': form})
            # Block students whose profile is deactivated
            if not user.is_staff:
                try:
                    if not user.student_profile.account_active:
                        messages.error(request, 'Your library account is deactivated. Contact the librarian.')
                        return render(request, 'accounts/login.html', {'form': form})
                except StudentProfile.DoesNotExist:
                    pass  # Staff without profile is fine
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.GET.get('next', '')
            return redirect(next_url if next_url else 'dashboard:index')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    """Log out and redirect to login page."""
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


def register_view(request):
    """
    Student self-registration.
    Creates User + StudentProfile atomically.
    New accounts are is_staff=False by default.
    """
    if request.user.is_authenticated:
        return redirect('dashboard:index')

    form = StudentRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=d['username'],
                    email=d['email'],
                    password=d['password1'],
                    first_name=d['first_name'],
                    last_name=d['last_name'],
                    is_staff=False,
                )
                StudentProfile.objects.create(
                    user=user,
                    student_id=d['student_id'],
                    department=d['department'],
                    phone=d.get('phone', ''),
                )
            messages.success(request, 'Registration successful! You can now log in.')
            return redirect('accounts:login')
        except Exception as e:
            messages.error(request, f'Registration failed: {e}')

    return render(request, 'accounts/register.html', {'form': form})


# ─── Student Management (Librarian only) ─────────────────────────────────────

@login_required
@librarian_required
def student_list(request):
    """
    List all students with search and filter.
    Searches by name, email, student_id, or department.
    """
    query = request.GET.get('q', '').strip()
    dept  = request.GET.get('dept', '').strip()
    status = request.GET.get('status', '').strip()

    students = StudentProfile.objects.select_related('user').order_by('-registered_at')

    if query:
        students = students.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__email__icontains=query) |
            Q(student_id__icontains=query)
        )
    if dept:
        students = students.filter(department=dept)
    if status == 'active':
        students = students.filter(account_active=True)
    elif status == 'inactive':
        students = students.filter(account_active=False)

    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(students, 15)
    page_obj  = paginator.get_page(request.GET.get('page'))

    # Distinct departments for filter dropdown
    departments = StudentProfile.objects.values_list(
        'department', flat=True
    ).distinct().order_by('department')

    context = {
        'page_obj': page_obj,
        'query': query,
        'dept': dept,
        'status': status,
        'departments': departments,
        'total_count': students.count(),
    }
    return render(request, 'accounts/student_list.html', context)


@login_required
@librarian_required
def student_add(request):
    """Librarian adds a student manually."""
    form = StudentAddForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=d['username'],
                    email=d['email'],
                    password=d['password'],
                    first_name=d['first_name'],
                    last_name=d['last_name'],
                    is_staff=False,
                )
                StudentProfile.objects.create(
                    user=user,
                    student_id=d['student_id'],
                    department=d['department'],
                    phone=d.get('phone', ''),
                )
            messages.success(request, f'Student {d["first_name"]} {d["last_name"]} added successfully.')
            return redirect('accounts:student_list')
        except Exception as e:
            messages.error(request, f'Failed to add student: {e}')

    return render(request, 'accounts/student_form.html', {
        'form': form,
        'action': 'Add',
        'title': 'Add New Student',
    })


@login_required
@librarian_required
def student_detail(request, pk):
    """View full profile of a student, including their borrow history."""
    profile = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)
    # Fetch recent activity — issue_records related_name defined in circulation models
    try:
        active_issues = profile.issue_records.filter(
            status='issued'
        ).select_related('book_copy__book').order_by('-issue_date')[:5]
        recent_history = profile.issue_records.filter(
            status='returned'
        ).select_related('book_copy__book').order_by('-return_date')[:5]
    except Exception:
        active_issues = []
        recent_history = []

    try:
        pending_fines = profile.fines.filter(is_paid=False, is_waived=False)
    except Exception:
        pending_fines = []

    context = {
        'profile': profile,
        'active_issues': active_issues,
        'recent_history': recent_history,
        'pending_fines': pending_fines,
    }
    return render(request, 'accounts/student_detail.html', context)


@login_required
@librarian_required
def student_edit(request, pk):
    """Librarian edits student info (not password)."""
    profile = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)

    initial = {
        'first_name': profile.user.first_name,
        'last_name':  profile.user.last_name,
        'email':      profile.user.email,
        'student_id': profile.student_id,
        'department': profile.department,
        'phone':      profile.phone,
    }
    form = StudentEditForm(request.POST or None, initial=initial, instance=profile)

    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        try:
            with transaction.atomic():
                profile.user.first_name = d['first_name']
                profile.user.last_name  = d['last_name']
                profile.user.email      = d['email']
                profile.user.save(update_fields=['first_name', 'last_name', 'email'])

                profile.student_id = d['student_id']
                profile.department = d['department']
                profile.phone      = d.get('phone', '')
                profile.save(update_fields=['student_id', 'department', 'phone'])

            messages.success(request, 'Student information updated successfully.')
            return redirect('accounts:student_detail', pk=pk)
        except Exception as e:
            messages.error(request, f'Update failed: {e}')

    return render(request, 'accounts/student_form.html', {
        'form': form,
        'action': 'Edit',
        'title': f'Edit — {profile.full_name}',
        'profile': profile,
    })


@login_required
@librarian_required
def student_toggle(request, pk):
    """Toggle a student's account_active status (activate / deactivate)."""
    if request.method != 'POST':
        return redirect('accounts:student_list')
    profile = get_object_or_404(StudentProfile, pk=pk)
    profile.account_active = not profile.account_active
    profile.save(update_fields=['account_active'])
    action = 'activated' if profile.account_active else 'deactivated'
    messages.success(request, f'Account for {profile.full_name} has been {action}.')
    return redirect('accounts:student_detail', pk=pk)


@login_required
@librarian_required
def student_delete(request, pk):
    """
    Delete a student account permanently.
    Only allowed via POST (confirmation form in template).
    Blocks deletion if student has active issues.
    """
    if request.method != 'POST':
        return redirect('accounts:student_list')

    profile = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)

    # Safety check — cannot delete if books are still out
    try:
        active_count = profile.issue_records.filter(status='issued').count()
        if active_count > 0:
            messages.error(
                request,
                f'Cannot delete student — they have {active_count} book(s) still issued.'
            )
            return redirect('accounts:student_detail', pk=pk)
    except Exception:
        pass

    name = profile.full_name
    profile.user.delete()   # CASCADE deletes the StudentProfile too
    messages.success(request, f'Student account for "{name}" has been permanently deleted.')
    return redirect('accounts:student_list')


@login_required
def profile_view(request):
    """
    Self-profile view.
    Admins see their admin info; students see their library info.
    """
    context = {'user': request.user}
    if not request.user.is_staff:
        try:
            context['profile'] = request.user.student_profile
        except StudentProfile.DoesNotExist:
            pass
    return render(request, 'accounts/profile.html', context)
