"""
Management command: expire_reservations
Scans for book reservations that have exceeded their hold validity window.
Marks expired reservations, re-sequences waitlist queues, and alerts the next student in line.
Run via: python manage.py expire_reservations
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.reservations.models import Reservation
from apps.notifications.models import Notification


class Command(BaseCommand):
    help = 'Expires past-due reservations and alerts the next queued student.'

    def handle(self, *args, **options):
        now = timezone.now()
        expired_qs = Reservation.objects.filter(
            status='active',
            expires_at__lt=now
        ).select_related('book', 'student__user')

        count = 0
        books_affected = set()

        for res in expired_qs:
            book = res.book
            books_affected.add(book)
            res.status = 'expired'
            res.save(update_fields=['status'])
            count += 1

            # Notify student that reservation hold expired
            Notification.send(
                user=res.student.user,
                ntype='general',
                title=f"Reservation Expired for '{book.title}'",
                message=f"Your reservation hold for '{book.title}' has expired because it was not claimed "
                        f"before {res.expires_at.strftime('%d %b %Y')}."
            )

        # Re-sequence waitlists for all affected books
        for book in books_affected:
            active_list = Reservation.objects.filter(book=book, status='active').order_by('reserved_at')
            for idx, item in enumerate(active_list, start=1):
                if item.queue_position != idx:
                    item.queue_position = idx
                    item.save(update_fields=['queue_position'])

            # If copies are available, alert the new #1
            if book.available_copies > 0:
                first_in_line = active_list.first()
                if first_in_line:
                    Notification.send(
                        user=first_in_line.student.user,
                        ntype='reservation_available',
                        title='Reserved Book Now Available!',
                        message=f"A copy of '{book.title}' is now ready for you at the library circulation desk! "
                                f"Please collect it within {Reservation.calculate_expiry().strftime('%d %b %Y')}."
                    )

        self.stdout.write(self.style.SUCCESS(f"Successfully processed {count} expired reservation(s)."))
