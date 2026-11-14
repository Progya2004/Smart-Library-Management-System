"""
books/tests.py
Unit tests for Book, BookCopy, Author, Category, and inventory counter recalculations.
"""
from django.test import TestCase
from apps.books.models import Book, BookCopy, Author, Category, LibraryConfig


class BookInventoryTests(TestCase):
    def setUp(self):
        self.author = Author.objects.create(name="Uncle Bob")
        self.category = Category.objects.create(name="Software Engineering")
        self.book = Book.objects.create(
            isbn="9780132350884",
            title="Clean Code",
            author=self.author,
            category=self.category,
            publication_year=2008,
        )

    def test_book_copy_inventory_counters(self):
        """Test that adding and removing copies updates total and available counts."""
        self.assertEqual(self.book.total_copies, 0)
        self.assertEqual(self.book.available_copies, 0)

        c1 = BookCopy.objects.create(book=self.book, copy_code="CC-01", is_available=True)
        self.book.refresh_from_db()
        self.assertEqual(self.book.total_copies, 1)
        self.assertEqual(self.book.available_copies, 1)

        c2 = BookCopy.objects.create(book=self.book, copy_code="CC-02", is_available=False)
        self.book.refresh_from_db()
        self.assertEqual(self.book.total_copies, 2)
        self.assertEqual(self.book.available_copies, 1)

        c1.delete()
        self.book.refresh_from_db()
        self.assertEqual(self.book.total_copies, 1)
        self.assertEqual(self.book.available_copies, 0)

    def test_library_config_getter(self):
        """Test key-value library config helper with defaults."""
        LibraryConfig.objects.create(key="borrow_limit", value="5")
        self.assertEqual(LibraryConfig.get("borrow_limit"), "5")
        self.assertEqual(LibraryConfig.get("non_existent", "default_val"), "default_val")
