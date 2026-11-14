"""
Context processor: injects unread notification count into every template.
This allows the sidebar and topbar to always show an accurate badge.
"""


def notification_count(request):
    """
    Returns a dict with 'unread_notification_count' available in all templates.
    Returns 0 for unauthenticated users (login page, etc.).
    """
    if request.user.is_authenticated:
        from apps.notifications.models import Notification
        count = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()
        return {'unread_notification_count': count}
    return {'unread_notification_count': 0}
