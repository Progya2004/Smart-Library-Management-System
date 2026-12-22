from django.core.management.base import BaseCommand
from django.db import transaction

from apps.books.models import Book
from apps.reservations.models import Reservation
from apps.reservations.queue import update_queue


class Command(BaseCommand):
    help = 'Expire pickup windows and offer available copies to waiting students.'

    def handle(self, *args, **options):
        book_ids = Reservation.objects.filter(status='active').order_by().values_list('book_id', flat=True).distinct()
        for book_id in list(book_ids):
            with transaction.atomic():
                book = Book.objects.select_for_update().filter(pk=book_id).first()
                if book:
                    update_queue(book)
