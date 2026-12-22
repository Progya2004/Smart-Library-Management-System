from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import StudentProfile
from apps.books.models import Author, Book, BookCopy
from apps.circulation.models import IssueRecord
from apps.fines.models import Fine
from apps.reservations.models import Reservation


class CirculationWorkflowTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create(username='librarian', is_staff=True)
        self.client.force_login(self.staff)
        self.students = [
            StudentProfile.objects.create(user=User.objects.create(username=name), student_id=name)
            for name in ('BORROWER', 'FIRST', 'SECOND')
        ]
        self.book = Book.objects.create(isbn='123', title='Example', author=Author.objects.create(name='A'))
        self.copy = BookCopy.objects.create(book=self.book, copy_code='COPY1')
        self.today = timezone.localdate()
        self.issue(self.students[0])
        self.loan = IssueRecord.objects.get()

    def issue(self, student):
        return self.client.post(reverse('circulation:issue_book'), {
            'student_id': student.student_id, 'copy_code': self.copy.copy_code,
            'issue_date': self.today - timedelta(days=15), 'due_date': self.today - timedelta(days=10),
        })

    def return_copy(self, condition='good', when=None):
        return self.client.post(reverse('circulation:return_book', args=[self.loan.pk]), {
            'condition': condition, 'return_date': when or self.today,
        })

    def test_payment_balance_and_waiver(self):
        self.return_copy()
        fine = Fine.objects.get()
        pay_url = reverse('fines:fine_pay', args=[fine.pk])
        for amount in ('20', '0', '-1', '31'):
            self.client.post(pay_url, {'amount_paid': amount, 'payment_method': 'cash'})
        self.assertEqual(fine.payments.count(), 1)
        self.assertEqual(self.client.get(pay_url).context['form']['amount_paid'].value(), Decimal('30'))
        self.assertEqual(self.client.get(reverse('fines:fine_report')).context['total_pending'], 30)
        self.client.force_login(self.students[0].user)
        self.assertEqual(self.client.get(reverse('dashboard:student')).context['pending_fines'], 30)
        self.client.force_login(self.staff)
        self.client.post(reverse('fines:fine_waive', args=[fine.pk]), {'reason': 'Approved waiver'})
        totals = self.client.get(reverse('fines:fine_report')).context
        self.assertEqual((totals['total_collected'], totals['total_waived'], totals['total_pending']), (20, 30, 0))

    def test_waiting_pickup_expiry_and_collection(self):
        for student in self.students[1:]:
            self.client.force_login(student.user)
            self.client.post(reverse('reservations:reservation_create', args=[self.book.pk]))
        first, second = Reservation.objects.order_by('pk')
        first.reserved_at -= timedelta(days=9)
        first.save()
        call_command('expire_reservations')
        first.refresh_from_db()
        self.assertIsNone(first.expires_at)
        self.assertEqual(first.status, 'active')
        self.client.force_login(self.staff)
        self.return_copy()
        first.refresh_from_db()
        self.assertGreater(first.expires_at, timezone.now())
        self.issue(self.students[0])
        self.assertFalse(IssueRecord.objects.filter(status='issued').exists())
        first.expires_at = timezone.now() - timedelta(seconds=1)
        first.save()
        call_command('expire_reservations')
        second.refresh_from_db()
        self.assertEqual(second.queue_position, 1)
        self.assertIsNotNone(second.expires_at)
        self.issue(self.students[2])
        second.refresh_from_db()
        self.assertEqual(second.status, 'fulfilled')

    def test_return_dates_and_repair(self):
        for invalid in (self.loan.issue_date - timedelta(days=1), self.today + timedelta(days=1)):
            form = self.return_copy(when=invalid).context['form']
            self.assertIn('return_date', form.errors)
        self.return_copy(condition='repair')
        self.copy.refresh_from_db()
        self.assertFalse(self.copy.is_available)
        self.client.post(reverse('books:copy_repaired', args=[self.copy.pk]))
        self.copy.refresh_from_db()
        self.assertTrue(self.copy.is_available)

    def test_cancelled_pickup_passes_to_next_reader(self):
        for student in self.students[1:]:
            self.client.force_login(student.user)
            self.client.post(reverse('reservations:reservation_create', args=[self.book.pk]))
        self.client.force_login(self.staff)
        self.return_copy()
        self.client.force_login(self.students[1].user)
        first, second = Reservation.objects.order_by('pk')
        detail = self.client.get(reverse('books:book_detail', args=[self.book.pk]))
        self.assertEqual(detail.context['book'].free_copies, 0)
        catalogue = self.client.get(reverse('books:book_list'), {'availability': 'available'})
        self.assertEqual(catalogue.context['total_count'], 0)
        self.client.post(reverse('reservations:reservation_cancel', args=[first.pk]))
        second.refresh_from_db()
        self.assertEqual(second.queue_position, 1)
        self.assertIsNotNone(second.expires_at)
