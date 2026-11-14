"""
circulation/tests.py
Unit tests for book issues, due date calculations, returns, and overdue fine triggering.
"""
from django.test import TestCase
from django.contrib.auth.models import User
from datetime import date, timedelta
from apps.accounts.models import StudentProfile
from apps.books.models import Book, BookCopy, Author, Category
from apps.circulation.models import IssueRecord
from apps.fines.models import Fine


class CirculationBusinessLogicTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="test_student", email="test@test.com", password="pass")
        self.student = StudentProfile.objects.create(user=self.user, student_id="STU999", department="CS")
        self.author = Author.objects.create(name="Author A")
        self.book = Book.objects.create(isbn="1122334455", title="Test Book", author=self.author)
        self.copy = BookCopy.objects.create(book=self.book, copy_code="CP-1122", is_available=True)

    def test_overdue_days_and_fine_calculation(self):
        """Test overdue day computation on past due loans."""
        five_days_ago = date.today() - timedelta(days=5)
        ten_days_ago = date.today() - timedelta(days=10)

        record = IssueRecord.objects.create(
            book_copy=self.copy,
            student=self.student,
            issue_date=ten_days_ago,
            due_date=five_days_ago,
            status='issued'
        )

        self.assertTrue(record.is_currently_overdue)
        self.assertEqual(record.days_overdue, 5)

        # Compute fine
        fine_amount = Fine.compute_fine_amount(record.days_overdue)
        self.assertEqual(fine_amount, 25.00)
