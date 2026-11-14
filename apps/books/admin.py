"""
books/admin.py
Django admin integration for Book, BookCopy, Author, Publisher, Category, and LibraryConfig.
"""
from django.contrib import admin
from .models import Author, Publisher, Category, Book, BookCopy, LibraryConfig


class BookCopyInline(admin.TabularInline):
    model = BookCopy
    extra = 1
    fields = ('copy_code', 'condition', 'is_available')


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'isbn', 'author', 'category', 'total_copies', 'available_copies', 'publication_year')
    list_filter = ('category', 'publication_year')
    search_fields = ('title', 'isbn', 'author__name')
    readonly_fields = ('total_copies', 'available_copies', 'date_added')
    inlines = [BookCopyInline]


@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ('copy_code', 'book', 'condition', 'is_available')
    list_filter = ('condition', 'is_available')
    search_fields = ('copy_code', 'book__title', 'book__isbn')


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ('name', 'book_count')
    search_fields = ('name',)


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ('name', 'website', 'book_count')
    search_fields = ('name',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'book_count')
    search_fields = ('name',)


@admin.register(LibraryConfig)
class LibraryConfigAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'description')
    search_fields = ('key',)
