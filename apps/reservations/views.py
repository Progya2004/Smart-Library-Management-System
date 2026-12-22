"""
reservations/views.py
Reservation queue management: booking unavailable books, queue ordering, cancellations.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.core.paginator import Paginator

from .models import Reservation
from .queue import update_queue
from apps.books.models import Book
from apps.accounts.models import StudentProfile
from apps.notifications.models import Notification


def is_librarian(user):
    return user.is_authenticated and user.is_staff


def librarian_required(fn):
    return user_passes_test(is_librarian, login_url='accounts:login')(fn)


@login_required
@librarian_required
def reservation_list(request):
    """Librarian view: monitor all reservations and waiting lists."""
    status_filter = request.GET.get('status', 'active').strip()
    reservations = Reservation.objects.select_related(
        'book', 'student__user'
    )

    if status_filter:
        reservations = reservations.filter(status=status_filter)

    paginator = Paginator(reservations.order_by('book__title', 'queue_position'), 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
    }
    return render(request, 'reservations/reservation_list.html', context)


@login_required
def my_reservations(request):
    """Student view: see my reserved books and waitlist queue status."""
    if request.user.is_staff:
        return redirect('reservations:reservation_list')

    try:
        profile = request.user.student_profile
        reservations = Reservation.objects.filter(student=profile).select_related('book').order_by('-reserved_at')
    except StudentProfile.DoesNotExist:
        reservations = Reservation.objects.none()

    return render(request, 'reservations/my_reservations.html', {
        'reservations': reservations,
        'now': timezone.now(),
    })


@login_required
def reservation_create(request, book_pk):
    """Student reserves a book when it is out of stock."""
    if request.user.is_staff:
        messages.warning(request, "Librarians cannot place student reservations.")
        return redirect('books:book_detail', pk=book_pk)

    try:
        student = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, "Only registered students can reserve books.")
        return redirect('books:book_detail', pk=book_pk)

    if not student.account_active:
        messages.error(request, "Your account is deactivated. Contact the library.")
        return redirect('books:book_detail', pk=book_pk)

    book = get_object_or_404(Book, pk=book_pk)

    if request.method != 'POST':
        return redirect('books:book_detail', pk=book_pk)

    with transaction.atomic():
        book = Book.objects.select_for_update().get(pk=book.pk)
        holds = update_queue(book)
        if book.copies.filter(is_available=True).count() > len(holds):
            messages.info(request, 'A copy is available. Visit the library to check it out.')
            return redirect('books:book_detail', pk=book.pk)

        # 1. Prevent duplicate active reservations
        existing = Reservation.objects.filter(
            book=book,
            student=student,
            status='active'
        ).first()

        if existing:
            messages.warning(request, f"You already have an active reservation for '{book.title}' (Queue Position #{existing.queue_position}).")
            return redirect('reservations:my_reservations')

        # 2. Compute queue position
        current_queue_len = Reservation.objects.filter(book=book, status='active').count()
        position = current_queue_len + 1

        # 3. Create reservation
        reservation = Reservation.objects.create(
            book=book,
            student=student,
            queue_position=position,
            status='active'
        )

        # Notify student
        Notification.send(
            user=request.user,
            ntype='general',
            title='Reservation Confirmed',
            message=f"You are #{position} in line for '{book.title}'. "
                    f"We will notify you immediately once a copy is checked back into the library."
        )

    messages.success(request, f"Reserved '{book.title}' successfully! Your position in the queue: #{position}.")
    return redirect('reservations:my_reservations')


@login_required
def reservation_cancel(request, pk):
    """Student cancels their reservation."""
    reservation = get_object_or_404(Reservation, pk=pk)

    # Permission check
    if not request.user.is_staff and reservation.student.user != request.user:
        messages.error(request, "Access denied.")
        return redirect('reservations:my_reservations')

    if request.method == 'POST':
        title = reservation.book.title
        with transaction.atomic():
            book = Book.objects.select_for_update().get(pk=reservation.book_id)
            reservation.refresh_from_db()
            if reservation.status == 'active':
                reservation.cancel()
                update_queue(book)
        messages.success(request, f"Your reservation for '{title}' has been cancelled.")

    if request.user.is_staff:
        return redirect('reservations:reservation_list')
    return redirect('reservations:my_reservations')
