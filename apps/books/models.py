"""
books/models.py
Defines Author, Publisher, Category, Book, BookCopy, and LibraryConfig.
Normalized relational design separating logical book titles from physical copies.
"""
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Author(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    bio = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'authors'
        ordering = ['name']
        verbose_name = 'Author'
        verbose_name_plural = 'Authors'

    def __str__(self):
        return self.name

    def book_count(self):
        return self.books.count()


class Publisher(models.Model):
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300, blank=True, default='')
    website = models.URLField(max_length=200, blank=True, default='')

    class Meta:
        db_table = 'publishers'
        ordering = ['name']
        verbose_name = 'Publisher'
        verbose_name_plural = 'Publishers'

    def __str__(self):
        return self.name

    def book_count(self):
        return self.books.count()


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'categories'
        ordering = ['name']
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name

    def book_count(self):
        return self.books.count()


class Book(models.Model):
    isbn = models.CharField(max_length=20, unique=True, db_index=True)
    title = models.CharField(max_length=300, db_index=True)
    author = models.ForeignKey(Author, on_delete=models.RESTRICT, related_name='books')
    publisher = models.ForeignKey(Publisher, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    publication_year = models.PositiveSmallIntegerField(
        null=True, blank=True,
        validators=[MinValueValidator(1000), MaxValueValidator(2100)]
    )
    description = models.TextField(blank=True, default='')
    total_copies = models.PositiveIntegerField(default=0)
    available_copies = models.PositiveIntegerField(default=0)
    date_added = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'books'
        ordering = ['-date_added', 'title']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['isbn']),
            models.Index(fields=['publication_year']),
        ]
        verbose_name = 'Book'
        verbose_name_plural = 'Books'

    def __str__(self):
        return f"{self.title} (ISBN: {self.isbn})"

    def recalculate_copy_counts(self):
        """Update cached total_copies and available_copies from physical copies."""
        total = self.copies.count()
        avail = self.copies.filter(is_available=True).count()
        self.total_copies = total
        self.available_copies = avail
        self.save(update_fields=['total_copies', 'available_copies'])

    @property
    def is_in_stock(self):
        return self.available_copies > 0


class BookCopy(models.Model):
    CONDITION_CHOICES = [
        ('new', 'New'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('repair', 'Needs repair'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='copies')
    copy_code = models.CharField(max_length=50, unique=True, help_text='Accession number or barcode')
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES, default='good')
    is_available = models.BooleanField(default=True)

    class Meta:
        db_table = 'book_copies'
        ordering = ['copy_code']
        indexes = [
            models.Index(fields=['book', 'is_available']),
            models.Index(fields=['copy_code']),
        ]
        verbose_name = 'Book Copy'
        verbose_name_plural = 'Book Copies'

    def __str__(self):
        return f"{self.book.title} [{self.copy_code}]"

    def save(self, *args, **kwargs):
        if self.condition == 'repair':
            self.is_available = False
            if kwargs.get("update_fields"):
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"is_available"}
        super().save(*args, **kwargs)
        # Update parent book counters
        self.book.recalculate_copy_counts()

    def delete(self, *args, **kwargs):
        book = self.book
        super().delete(*args, **kwargs)
        book.recalculate_copy_counts()


class LibraryConfig(models.Model):
    """
    Key-value store for configurable library settings.
    Allows the admin to change fine rates, borrow limits, etc.
    without touching code.
    """
    key = models.CharField(max_length=100, unique=True)
    value = models.CharField(max_length=500)
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'library_config'
        verbose_name = 'Library Config'
        verbose_name_plural = 'Library Config'

    def __str__(self):
        return f'{self.key} = {self.value}'

    @classmethod
    def get(cls, key, default=None):
        """Convenience method: LibraryConfig.get('fine_per_day', '5.00')"""
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default
