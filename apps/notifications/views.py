"""
notifications/views.py
User in-app notifications inbox and read state management.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator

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
