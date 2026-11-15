"""
notifications/views.py
User in-app notifications inbox and read state management,
plus secured webhook endpoints for serverless scheduled cron jobs.
"""
from io import StringIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.management import call_command
from django.http import JsonResponse, HttpResponseForbidden
from decouple import config

from .models import Notification


@login_required
def notification_list(request):
    """View all notifications for the authenticated user."""
    unread_only = request.GET.get('unread') == '1'
    notifications = Notification.objects.filter(user=request.user)

    if unread_only:
        notifications = notifications.filter(is_read=False)

    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    paginator = Paginator(notifications.order_by('-created_at'), 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'unread_only': unread_only,
        'unread_count': unread_count,
    }
    return render(request, 'notifications/notification_list.html', context)


@login_required
def mark_read(request, pk):
    """Mark a single notification as read."""
    if request.method == 'POST':
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.is_read = True
        notification.save(update_fields=['is_read'])
    return redirect('notifications:notification_list')


@login_required
def mark_all_read(request):
    """Mark all notifications for this user as read."""
    if request.method == 'POST':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
    return redirect('notifications:notification_list')


# ─── Serverless Scheduled Cron Endpoints ─────────────────────────────────────

def _verify_cron_auth(request):
    """
    Validates CRON_SECRET token via:
    1. HTTP Header 'Authorization: Bearer <CRON_SECRET>' (used natively by Vercel Cron)
    2. HTTP Header 'x-cron-secret: <CRON_SECRET>'
    3. Query param '?token=<CRON_SECRET>'
    4. Authenticated admin/librarian session fallback
    """
    secret = config('CRON_SECRET', default=None)
    if not secret:
        return request.user.is_authenticated and request.user.is_staff

    auth_header = request.headers.get('Authorization', '')
    if auth_header == f"Bearer {secret}":
        return True

    if request.headers.get('x-cron-secret') == secret:
        return True

    if request.GET.get('token') == secret:
        return True

    return request.user.is_authenticated and request.user.is_staff


def cron_send_overdue(request):
    """
    Secured webhook endpoint to execute 'send_overdue_notifications'
    on serverless platforms (Vercel Cron, GitHub Actions, cron-job.org).
    """
    if not _verify_cron_auth(request):
        return HttpResponseForbidden("Forbidden: Invalid or missing cron secret token.")

    out = StringIO()
    call_command('send_overdue_notifications', stdout=out)
    return JsonResponse({
        'status': 'success',
        'command': 'send_overdue_notifications',
        'output': out.getvalue().strip()
    })


def cron_expire_reservations(request):
    """
    Secured webhook endpoint to execute 'expire_reservations'
    on serverless platforms (Vercel Cron, GitHub Actions, cron-job.org).
    """
    if not _verify_cron_auth(request):
        return HttpResponseForbidden("Forbidden: Invalid or missing cron secret token.")

    out = StringIO()
    call_command('expire_reservations', stdout=out)
    return JsonResponse({
        'status': 'success',
        'command': 'expire_reservations',
        'output': out.getvalue().strip()
    })
