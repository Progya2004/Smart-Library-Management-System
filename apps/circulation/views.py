"""
circulation/views.py
Handles checkout, return processing, overdue tracking, and borrowing history.
Atomic database transactions ensure zero inventory inconsistency.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from datetime import date

from .models import IssueRecord
from .forms import IssueBookForm, ReturnBookForm
from apps.books.models import Book, BookCopy
from apps.accounts.models import StudentProfile
from apps.fines.models import Fine
from apps.notifications.models import Notification
from apps.reservations.models import Reservation
from apps.reservations.queue import update_queue


def is_librarian(user):
    return user.is_authenticated and user.is_staff


def librarian_required(fn):
    return user_passes_test(is_librarian, login_url='accounts:login')(fn)


@login_required
@librarian_required
def issue_list(request):
    """View active (currently issued) book transactions."""
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'issued').strip()
    student_pk = request.GET.get('student', '').strip()

    records = IssueRecord.objects.select_related(
        'book_copy__book', 'book_copy__book__author', 'student__user', 'issued_by'
    )

    if status_filter:
        records = records.filter(status=status_filter)

    if student_pk and student_pk.isdigit():
        records = records.filter(student_id=student_pk)

    if q:
        records = records.filter(
            Q(book_copy__book__title__icontains=q) |
            Q(book_copy__copy_code__icontains=q) |
            Q(student__student_id__icontains=q) |
            Q(student__user__first_name__icontains=q) |
            Q(student__user__last_name__icontains=q)
        )

    paginator = Paginator(records.order_by('due_date'), 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'q': q,
        'status_filter': status_filter,
        'today': date.today(),
        'total_count': records.count(),
    }
    return render(request, 'circulation/issue_list.html', context)


@login_required
@librarian_required
def issue_book(request):
    """Issue a physical book copy to a student."""
    initial = {}
    book_id = request.GET.get('book')
    if book_id and book_id.isdigit():
        try:
            book = Book.objects.get(pk=book_id)
            first_avail = book.copies.filter(is_available=True).first()
            if first_avail:
                initial['copy_code'] = first_avail.copy_code
        except Book.DoesNotExist:
            pass

    student_id = request.GET.get('student')
    if student_id:
        initial['student_id'] = student_id

    if request.method == 'POST':
        form = IssueBookForm(request.POST)
        if form.is_valid():
            student = form.cleaned_student
            copy = form.cleaned_copy
            issue_d = form.cleaned_data['issue_date']
            due_d = form.cleaned_data['due_date']
            remarks = form.cleaned_data.get('remarks', '')

            try:
                with transaction.atomic():
                    book = Book.objects.select_for_update().get(pk=copy.book_id)
                    holds = update_queue(book)
                    eligible = any(hold.student_id == student.pk for hold in holds)
                    if not eligible and book.copies.filter(is_available=True).count() <= len(holds):
                        messages.error(request, 'All available copies are held for students in the pickup queue.')
                        return render(request, 'circulation/issue_form.html', {'form': form, 'title': 'Issue Book'})

                    # Lock copy row for update to prevent concurrent issues
                    locked_copy = BookCopy.objects.select_for_update().get(pk=copy.pk)
                    if not locked_copy.is_available:
                        messages.error(request, f"Copy {locked_copy.copy_code} was just checked out by someone else.")
                        return render(request, 'circulation/issue_form.html', {'form': form, 'title': 'Issue Book'})

                    # Create IssueRecord
                    record = IssueRecord.objects.create(
                        book_copy=locked_copy,
                        student=student,
                        issued_by=request.user,
                        issue_date=issue_d,
                        due_date=due_d,
                        status='issued',
                        remarks=remarks
                    )

                    # Mark physical copy unavailable
                    locked_copy.is_available = False
                    locked_copy.save()

                    # Recalculate book copies counter
                    locked_copy.book.recalculate_copy_counts()

                    # If this student had an active reservation on this book, fulfill it
                    res = Reservation.objects.filter(
                        book=locked_copy.book,
                        student=student,
                        status='active'
                    ).first()
                    if res:
                        res.status = 'fulfilled'
                        res.save(update_fields=['status'])
                    update_queue(book)

                    # Notify student
                    Notification.send(
                        user=student.user,
                        ntype='general',
                        title='Book Issued Successfully',
                        message=f'You have borrowed "{locked_copy.book.title}" (Copy: {locked_copy.copy_code}). '
                                f'Please return it on or before {due_d.strftime("%d %b %Y")}.'
                    )

                messages.success(
                    request,
                    f'Successfully issued "{copy.book.title}" ({copy.copy_code}) '
                    f'to {student.full_name} ({student.student_id}). Due date: {due_d.strftime("%d %b %Y")}.'
                )
                return redirect('circulation:issue_list')

            except Exception as e:
                messages.error(request, f"Error processing issue: {e}")
    else:
        form = IssueBookForm(initial=initial)

    return render(request, 'circulation/issue_form.html', {
        'form': form,
        'title': 'Issue Book to Student',
    })


@login_required
def issue_detail(request, pk):
    """View details of a specific issue record."""
    record = get_object_or_404(
        IssueRecord.objects.select_related(
            'book_copy__book', 'student__user', 'issued_by'
        ),
        pk=pk
    )

    # Permission check: students can only see their own records
    if not request.user.is_staff and record.student.user != request.user:
        messages.error(request, "Access denied.")
        return redirect('dashboard:index')

    context = {
        'record': record,
        'today': date.today(),
    }
    return render(request, 'circulation/issue_detail.html', context)


@login_required
@librarian_required
def return_book(request, pk):
    """Process book return, assess overdue fines if applicable, and notify queued reservations."""
    record = get_object_or_404(
        IssueRecord.objects.select_related('book_copy__book', 'student__user'),
        pk=pk
    )

    if record.status == 'returned':
        messages.warning(request, "This book has already been returned.")
        return redirect('circulation:issue_detail', pk=pk)

    if request.method == 'POST':
        form = ReturnBookForm(request.POST, issue_date=record.issue_date)
        if form.is_valid():
            ret_date = form.cleaned_data['return_date']
            condition = form.cleaned_data['condition']
            remarks = form.cleaned_data.get('remarks', '')

            try:
                with transaction.atomic():
                    book = Book.objects.select_for_update().get(pk=record.book_copy.book_id)
                    record = IssueRecord.objects.select_for_update().get(pk=pk)
                    if record.status == 'returned':
                        return redirect('circulation:issue_detail', pk=pk)

                    # 1. Update issue record
                    record.return_date = ret_date
                    record.status = 'returned'
                    if remarks:
                        record.remarks = f"{record.remarks}\n[Return note: {remarks}]".strip()
                    record.save()

                    # 2. Update physical copy condition & availability
                    copy = record.book_copy
                    copy.condition = condition
                    copy.is_available = condition != 'repair'
                    copy.save()

                    # 3. Recalculate book stock
                    book = copy.book
                    book.recalculate_copy_counts()

                    # 4. Check for overdue fine
                    days_over = (ret_date - record.due_date).days
                    fine_created = False
                    if days_over > 0:
                        amount = Fine.compute_fine_amount(days_over)
                        if amount > 0:
                            fine = Fine.objects.create(
                                issue_record=record,
                                student=record.student,
                                days_overdue=days_over,
                                amount=amount,
                                is_paid=False
                            )
                            fine_created = True

                            # Notify student about assessed fine
                            Notification.send(
                                user=record.student.user,
                                ntype='fine_added',
                                title='Overdue Fine Assessed',
                                message=f'Your book "{book.title}" was returned {days_over} day(s) late. '
                                        f'A fine of ₹{amount:.2f} has been added to your account.'
                            )

                    update_queue(book)

                msg = f'Book "{book.title}" ({copy.copy_code}) returned successfully.'
                if fine_created:
                    msg += f' Book was {days_over} day(s) overdue. Overdue fine: ₹{amount:.2f}.'
                messages.success(request, msg)
                return redirect('circulation:issue_detail', pk=pk)

            except Exception as e:
                messages.error(request, f"Error returning book: {e}")
    else:
        form = ReturnBookForm(issue_date=record.issue_date, initial={'condition': record.book_copy.condition})

    days_overdue = 0
    estimated_fine = 0.00
    if date.today() > record.due_date:
        days_overdue = (date.today() - record.due_date).days
        estimated_fine = Fine.compute_fine_amount(days_overdue)

    context = {
        'form': form,
        'record': record,
        'days_overdue': days_overdue,
        'estimated_fine': estimated_fine,
    }
    return render(request, 'circulation/return_form.html', context)


@login_required
@librarian_required
def overdue_list(request):
    """Display all books that are overdue right now."""
    today = date.today()
    overdue_issues = IssueRecord.objects.filter(
        status='issued',
        due_date__lt=today
    ).select_related('book_copy__book', 'student__user').order_by('due_date')

    context = {
        'overdue_issues': overdue_issues,
        'today': today,
        'total_count': overdue_issues.count(),
    }
    return render(request, 'circulation/overdue_list.html', context)


@login_required
def history(request):
    """
    Transaction history.
    Librarians see all records; students see only their own borrowings.
    """
    if request.user.is_staff:
        records = IssueRecord.objects.select_related(
            'book_copy__book', 'student__user'
        ).order_by('-issue_date')
    else:
        try:
            profile = request.user.student_profile
            records = IssueRecord.objects.filter(
                student=profile
            ).select_related('book_copy__book').order_by('-issue_date')
        except StudentProfile.DoesNotExist:
            records = IssueRecord.objects.none()

    q = request.GET.get('q', '').strip()
    if q and request.user.is_staff:
        records = records.filter(
            Q(book_copy__book__title__icontains=q) |
            Q(book_copy__copy_code__icontains=q) |
            Q(student__student_id__icontains=q) |
            Q(student__user__first_name__icontains=q)
        )
    elif q:
        records = records.filter(book_copy__book__title__icontains=q)

    paginator = Paginator(records, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'q': q,
        'is_staff': request.user.is_staff,
        'today': date.today(),
    }
    return render(request, 'circulation/history.html', context)
