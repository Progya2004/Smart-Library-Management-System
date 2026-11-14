"""
dashboard/views.py
Comprehensive metrics, real-time analytics, Chart.js APIs, and role-based views.
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import date, timedelta
import calendar

from apps.books.models import Book, BookCopy, Category
from apps.accounts.models import StudentProfile
from apps.circulation.models import IssueRecord
from apps.fines.models import Fine, FinePayment
from apps.reservations.models import Reservation
from apps.notifications.models import Notification


@login_required
def dashboard_redirect(request):
    """Direct users to their designated role dashboard."""
    if request.user.is_staff:
        return redirect('dashboard:admin')
    return redirect('dashboard:student')


@login_required
def admin_dashboard(request):
    """
    Admin/Librarian command center.
    Provides real-time statistics cards, quick circulation actions,
    overdue alerts, and interactive Chart.js visualizations.
    """
    if not request.user.is_staff:
        return redirect('dashboard:student')

    today = date.today()

    # Core Metric Counts
    total_books = Book.objects.count()
    total_copies = BookCopy.objects.count()
    total_students = StudentProfile.objects.count()
    issued_copies = IssueRecord.objects.filter(status='issued').count()
    available_copies = BookCopy.objects.filter(is_available=True).count()
    overdue_count = IssueRecord.objects.filter(status='issued', due_date__lt=today).count()

    # Financial Metrics
    pending_fines = Fine.objects.filter(is_paid=False, is_waived=False).aggregate(s=Sum('amount'))['s'] or 0
    collected_fines = FinePayment.objects.aggregate(s=Sum('amount_paid'))['s'] or 0

    # Top Most Borrowed Books
    top_books = Book.objects.annotate(
        borrow_count=Count('copies__issue_records')
    ).filter(borrow_count__gt=0).order_by('-borrow_count')[:6]

    # Most Active Borrowing Students
    active_students = StudentProfile.objects.annotate(
        borrow_count=Count('issue_records')
    ).filter(borrow_count__gt=0).order_by('-borrow_count')[:6]

    # Recent Issues & Overdue watchlist
    recent_issues = IssueRecord.objects.select_related(
        'book_copy__book', 'student__user'
    ).order_by('-issue_date')[:6]

    recent_overdue = IssueRecord.objects.filter(
        status='issued',
        due_date__lt=today
    ).select_related('book_copy__book', 'student__user').order_by('due_date')[:6]

    context = {
        'total_books': total_books,
        'total_copies': total_copies,
        'total_students': total_students,
        'issued_copies': issued_copies,
        'available_copies': available_copies,
        'overdue_count': overdue_count,
        'pending_fines': pending_fines,
        'collected_fines': collected_fines,
        'top_books': top_books,
        'active_students': active_students,
        'recent_issues': recent_issues,
        'recent_overdue': recent_overdue,
        'today': today,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


@login_required
def student_dashboard(request):
    """
    Student personal library portal.
    Shows current checkouts, countdowns to due date, fine liabilities,
    waitlist reservations, and recent notifications.
    """
    if request.user.is_staff:
        return redirect('dashboard:admin')

    today = date.today()

    try:
        profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        profile = None

    if profile:
        # Currently borrowed books
        current_issues = IssueRecord.objects.filter(
            student=profile,
            status='issued'
        ).select_related('book_copy__book').order_by('due_date')

        # Check for any overdue loans
        has_overdue = current_issues.filter(due_date__lt=today).exists()

        # Fines
        pending_fines = Fine.objects.filter(
            student=profile,
            is_paid=False,
            is_waived=False
        ).aggregate(s=Sum('amount'))['s'] or 0

        # Active Reservations
        reservations = Reservation.objects.filter(
            student=profile,
            status='active'
        ).select_related('book').order_by('queue_position')

        # Recent history
        borrowing_history = IssueRecord.objects.filter(
            student=profile,
            status='returned'
        ).select_related('book_copy__book').order_by('-return_date')[:5]

        # Recent notifications
        recent_notifications = Notification.objects.filter(
            user=request.user
        ).order_by('-created_at')[:4]

    else:
        current_issues = []
        has_overdue = False
        pending_fines = 0
        reservations = []
        borrowing_history = []
        recent_notifications = []

    context = {
        'profile': profile,
        'current_issues': current_issues,
        'has_overdue': has_overdue,
        'pending_fines': pending_fines,
        'reservations': reservations,
        'borrowing_history': borrowing_history,
        'recent_notifications': recent_notifications,
        'today': today,
    }
    return render(request, 'dashboard/student_dashboard.html', context)


# ─── Chart.js JSON APIs ───────────────────────────────────────────────────────

@login_required
def api_monthly_issues(request):
    """Returns issues and returns aggregated by month for the last 6 months."""
    today = date.today()
    labels = []
    issues_data = []
    returns_data = []

    for i in range(5, -1, -1):
        # Calculate month and year for i months ago
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1

        month_name = calendar.month_abbr[month]
        labels.append(f"{month_name} {year}")

        issues_count = IssueRecord.objects.filter(
            issue_date__year=year,
            issue_date__month=month
        ).count()
        issues_data.append(issues_count)

        returns_count = IssueRecord.objects.filter(
            return_date__year=year,
            return_date__month=month
        ).count()
        returns_data.append(returns_count)

    return JsonResponse({
        'labels': labels,
        'issues': issues_data,
        'returns': returns_data,
    })


@login_required
def api_top_books(request):
    """Returns top 6 most borrowed books."""
    top = Book.objects.annotate(
        times_borrowed=Count('copies__issue_records')
    ).filter(times_borrowed__gt=0).order_by('-times_borrowed')[:6]

    labels = [b.title[:22] + '...' if len(b.title) > 22 else b.title for b in top]
    data = [b.times_borrowed for b in top]

    return JsonResponse({
        'labels': labels,
        'data': data,
    })


@login_required
def api_category_dist(request):
    """Returns book count by category."""
    cats = Category.objects.annotate(num=Count('books')).filter(num__gt=0).order_by('-num')[:7]
    labels = [c.name for c in cats]
    data = [c.num for c in cats]

    return JsonResponse({
        'labels': labels,
        'data': data,
    })


@login_required
def api_fine_collection(request):
    """Returns fine payments by month for last 6 months."""
    today = date.today()
    labels = []
    amounts = []

    for i in range(5, -1, -1):
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1

        month_name = calendar.month_abbr[month]
        labels.append(f"{month_name} {year}")

        amt = FinePayment.objects.filter(
            paid_at__year=year,
            paid_at__month=month
        ).aggregate(s=Sum('amount_paid'))['s'] or 0
        amounts.append(float(amt))

    return JsonResponse({
        'labels': labels,
        'data': amounts,
    })
