"""
fines/views.py
Fine tracking, payment collection, waiver audits, and financial reporting.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum, Q, Count
from django.core.paginator import Paginator

from .models import Fine, FinePayment
from .forms import FinePaymentForm, FineWaiveForm
from apps.accounts.models import StudentProfile
from apps.notifications.models import Notification


def is_librarian(user):
    return user.is_authenticated and user.is_staff


def librarian_required(fn):
    return user_passes_test(is_librarian, login_url='accounts:login')(fn)


@login_required
def fine_list(request):
    """
    List fines.
    Librarians see all students' fines. Students see only their own.
    Filters: unpaid, paid, waived. Search by student ID/name.
    """
    is_staff = request.user.is_staff
    status_filter = request.GET.get('status', 'unpaid').strip()
    q = request.GET.get('q', '').strip()

    if is_staff:
        fines = Fine.objects.select_related(
            'student__user', 'issue_record__book_copy__book'
        )
    else:
        try:
            profile = request.user.student_profile
            fines = Fine.objects.filter(student=profile).select_related(
                'issue_record__book_copy__book'
            )
        except StudentProfile.DoesNotExist:
            fines = Fine.objects.none()

    if status_filter == 'unpaid':
        fines = fines.filter(is_paid=False, is_waived=False)
    elif status_filter == 'paid':
        fines = fines.filter(is_paid=True)
    elif status_filter == 'waived':
        fines = fines.filter(is_waived=True)

    if q and is_staff:
        fines = fines.filter(
            Q(student__student_id__icontains=q) |
            Q(student__user__first_name__icontains=q) |
            Q(student__user__last_name__icontains=q) |
            Q(issue_record__book_copy__book__title__icontains=q)
        )

    # Calculate summary cards for the view
    if is_staff:
        total_pending = Fine.objects.filter(is_paid=False, is_waived=False).unpaid_amount()
        total_collected = FinePayment.objects.aggregate(s=Sum('amount_paid'))['s'] or 0
    else:
        try:
            profile = request.user.student_profile
            total_pending = Fine.objects.filter(student=profile, is_paid=False, is_waived=False).unpaid_amount()
            total_collected = FinePayment.objects.filter(fine__student=profile).aggregate(s=Sum('amount_paid'))['s'] or 0
        except StudentProfile.DoesNotExist:
            total_pending = 0
            total_collected = 0

    paginator = Paginator(fines.order_by('-created_at'), 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'q': q,
        'is_staff': is_staff,
        'total_pending': total_pending,
        'total_collected': total_collected,
    }
    return render(request, 'fines/fine_list.html', context)


@login_required
def fine_detail(request, pk):
    """View fine details, payment records, or waiver details."""
    fine = get_object_or_404(
        Fine.objects.select_related(
            'student__user', 'issue_record__book_copy__book', 'waived_by'
        ),
        pk=pk
    )

    if not request.user.is_staff and fine.student.user != request.user:
        messages.error(request, "Access denied.")
        return redirect('dashboard:index')

    payments = fine.payments.select_related('processed_by').order_by('-paid_at')

    context = {
        'fine': fine,
        'payments': payments,
        'is_staff': request.user.is_staff,
    }
    return render(request, 'fines/fine_detail.html', context)


@login_required
@librarian_required
@transaction.atomic
def fine_pay(request, pk):
    """Process and record a fine payment."""
    fine = get_object_or_404(Fine.objects.select_for_update(), pk=pk)

    if fine.is_paid:
        messages.info(request, "This fine is already fully paid.")
        return redirect('fines:fine_detail', pk=pk)
    if fine.is_waived:
        messages.warning(request, "This fine was waived by the administration.")
        return redirect('fines:fine_detail', pk=pk)

    if request.method == 'POST':
        form = FinePaymentForm(request.POST, fine=fine)
        if form.is_valid():
            with transaction.atomic():
                payment = form.save(commit=False)
                payment.fine = fine
                payment.processed_by = request.user
                payment.save()

                # Check if total paid covers the fine amount
                total_paid = fine.payments.aggregate(s=Sum('amount_paid'))['s'] or 0
                if total_paid >= fine.amount:
                    fine.is_paid = True
                    fine.save(update_fields=['is_paid'])

                Notification.send(
                    user=fine.student.user,
                    ntype='fine_paid',
                    title='Fine Payment Received',
                    message=f'Receipt confirmed: ₹{payment.amount_paid:.2f} received for Fine #{fine.id} '
                            f'via {payment.get_payment_method_display()}. Remaining balance ₹{fine.balance:.2f}.'
                )

            messages.success(request, f'Payment of ₹{payment.amount_paid:.2f} recorded successfully.')
            return redirect('fines:fine_detail', pk=pk)
    else:
        form = FinePaymentForm(fine=fine)

    return render(request, 'fines/fine_pay_form.html', {
        'form': form,
        'fine': fine,
    })


@login_required
@librarian_required
@transaction.atomic
def fine_waive(request, pk):
    """Waive a fine with administrative audit justification."""
    fine = get_object_or_404(Fine.objects.select_for_update(), pk=pk)

    if fine.is_paid or fine.is_waived:
        messages.error(request, "This fine is already settled.")
        return redirect('fines:fine_detail', pk=pk)

    if request.method == 'POST':
        form = FineWaiveForm(request.POST)
        if form.is_valid():
            waived = fine.balance
            reason = form.cleaned_data['reason']
            fine.is_waived = True
            fine.waived_reason = reason
            fine.waived_by = request.user
            fine.save(update_fields=['is_waived', 'waived_reason', 'waived_by'])

            Notification.send(
                user=fine.student.user,
                ntype='general',
                title='Fine Waived by Administration',
                message=f'Your outstanding fine of ₹{waived:.2f} for Fine #{fine.id} was waived. '
                        f'Reason: {reason}'
            )

            messages.success(request, f'Fine #{fine.id} (₹{waived}) has been waived.')
            return redirect('fines:fine_detail', pk=pk)
    else:
        form = FineWaiveForm()

    return render(request, 'fines/fine_waive_form.html', {
        'form': form,
        'fine': fine,
    })


@login_required
@librarian_required
def fine_report(request):
    """Financial report: revenue, pending liabilities, waivers, and recent transactions."""
    total_fines_assessed = Fine.objects.aggregate(s=Sum('amount'))['s'] or 0
    total_collected = FinePayment.objects.aggregate(s=Sum('amount_paid'))['s'] or 0
    total_pending = Fine.objects.filter(is_paid=False, is_waived=False).unpaid_amount()
    total_waived = Fine.objects.filter(is_waived=True).unpaid_amount()

    recent_payments = FinePayment.objects.select_related(
        'fine__student__user', 'processed_by'
    ).order_by('-paid_at')[:20]

    context = {
        'total_fines_assessed': total_fines_assessed,
        'total_collected': total_collected,
        'total_pending': total_pending,
        'total_waived': total_waived,
        'recent_payments': recent_payments,
    }
    return render(request, 'fines/fine_report.html', context)
