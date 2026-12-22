"""Allocate interchangeable copies of a title in reservation order."""
from django.utils import timezone

from apps.notifications.models import Notification
from .models import Reservation


def update_queue(book):
    """Caller holds the book row lock until the surrounding transaction commits."""
    now = timezone.now()
    available = book.copies.filter(is_available=True).count()
    position = 0
    holds = []
    for reservation in book.reservations.filter(status='active').order_by('reserved_at', 'pk'):
        if reservation.expires_at and reservation.expires_at <= now:
            reservation.status = 'expired'
            reservation.save(update_fields=['status'])
            Notification.send(reservation.student.user, 'general', 'Pickup window ended',
                              f'Your pickup window for "{book.title}" has ended.')
            continue

        position += 1
        changes = []
        if reservation.queue_position != position:
            reservation.queue_position = position
            changes.append('queue_position')
        if reservation.expires_at is None and position <= available:
            reservation.expires_at = Reservation.calculate_expiry(now)
            changes.append('expires_at')
            deadline = timezone.localtime(reservation.expires_at).strftime('%d %b %Y, %H:%M')
            Notification.send(reservation.student.user, 'reservation_available', 'Ready for pickup',
                              f'Collect "{book.title}" by {deadline} (library local time).')
        if changes:
            reservation.save(update_fields=changes)
        if reservation.expires_at:
            holds.append(reservation)
    return holds
