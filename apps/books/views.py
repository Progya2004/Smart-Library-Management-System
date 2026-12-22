"""
books/views.py
Complete CRUD operations for Books, Physical Copies, Authors, Publishers, and Categories.
Includes advanced multi-field search, filtering, and sorting for the catalogue.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count, IntegerField
from django.db.models.functions import Cast, Greatest
from apps.reservations.queue import update_queue
from django.core.paginator import Paginator

from .models import Book, BookCopy, Author, Publisher, Category
from .forms import BookForm, BookEditForm, BookCopyForm, AuthorForm, PublisherForm, CategoryForm


def is_librarian(user):
    return user.is_authenticated and user.is_staff


def librarian_required(fn):
    return user_passes_test(is_librarian, login_url='accounts:login')(fn)


# ─── Book Catalogue & Search ──────────────────────────────────────────────────

def catalogue_books():
    return Book.objects.select_related('author', 'publisher', 'category').annotate(
        free_copies=Greatest(0, Cast('available_copies', IntegerField()) - Count(
            'reservations', filter=Q(reservations__status='active', reservations__expires_at__isnull=False)
        )),
    )


def book_list(request):
    """
    Search & filter book catalogue.
    Accessible to all logged-in users (and students).
    Filters: title, author, ISBN, category, publication year, availability.
    Sorting: title, author, publication_year, date_added.
    """
    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('category', '').strip()
    avail = request.GET.get('availability', '').strip()
    pub_year = request.GET.get('year', '').strip()
    sort_by = request.GET.get('sort', '-date_added').strip()

    valid_sorts = {
        'title': 'title',
        '-title': '-title',
        'author': 'author__name',
        '-author': '-author__name',
        'year': 'publication_year',
        '-year': '-publication_year',
        '-date_added': '-date_added',
        'date_added': 'date_added',
    }
    order_field = valid_sorts.get(sort_by, '-date_added')

    books = catalogue_books().order_by(order_field)

    if q:
        books = books.filter(
            Q(title__icontains=q) |
            Q(isbn__icontains=q) |
            Q(author__name__icontains=q) |
            Q(description__icontains=q)
        )

    if cat_id:
        books = books.filter(category_id=cat_id)

    if pub_year and pub_year.isdigit():
        books = books.filter(publication_year=int(pub_year))

    if avail == 'available':
        books = books.filter(free_copies__gt=0)
    elif avail == 'unavailable':
        books = books.filter(free_copies=0)

    paginator = Paginator(books, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.annotate(num_books=Count('books')).order_by('name')
    years = Book.objects.exclude(publication_year__isnull=True).values_list('publication_year', flat=True).distinct().order_by('-publication_year')[:15]

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'years': years,
        'q': q,
        'selected_cat': cat_id,
        'selected_avail': avail,
        'selected_year': pub_year,
        'selected_sort': sort_by,
        'total_count': books.count(),
    }
    return render(request, 'books/book_list.html', context)


def book_detail(request, pk):
    """
    Displays full details of a logical book title,
    plus all registered physical copies with availability and condition status.
    """
    book = get_object_or_404(
        catalogue_books(),
        pk=pk
    )
    copies = book.copies.all().order_by('copy_code')
    copy_form = BookCopyForm() if is_librarian(request.user) else None

    # Check if student already has active reservation for this book
    user_has_reservation = False
    if request.user.is_authenticated and not request.user.is_staff:
        try:
            from apps.reservations.models import Reservation
            user_has_reservation = Reservation.objects.filter(
                book=book,
                student=request.user.student_profile,
                status='active'
            ).exists()
        except Exception:
            pass

    context = {
        'book': book,
        'copies': copies,
        'copy_form': copy_form,
        'user_has_reservation': user_has_reservation,
    }
    return render(request, 'books/book_detail.html', context)


@login_required
@librarian_required
def book_add(request):
    """
    Add a new book. Allows auto-generating initial physical copies.
    """
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                book = form.save()
                num_copies = form.cleaned_data.get('initial_copies') or 0
                for i in range(1, num_copies + 1):
                    code = f"{book.isbn}-{i:02d}"
                    BookCopy.objects.create(
                        book=book,
                        copy_code=code,
                        condition='good',
                        is_available=True
                    )
                book.recalculate_copy_counts()

            messages.success(request, f'Book "{book.title}" added successfully with {num_copies} copy/copies.')
            return redirect('books:book_detail', pk=book.pk)
    else:
        form = BookForm()

    return render(request, 'books/book_form.html', {
        'form': form,
        'action': 'Add',
        'title': 'Add New Book',
    })


@login_required
@librarian_required
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookEditForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f'Book "{book.title}" updated successfully.')
            return redirect('books:book_detail', pk=book.pk)
    else:
        form = BookEditForm(instance=book)

    return render(request, 'books/book_form.html', {
        'form': form,
        'action': 'Edit',
        'title': f'Edit — {book.title}',
        'book': book,
    })


@login_required
@librarian_required
def book_delete(request, pk):
    if request.method != 'POST':
        return redirect('books:book_list')

    book = get_object_or_404(Book, pk=pk)

    # Check if any copies are currently issued
    try:
        from apps.circulation.models import IssueRecord
        has_active_issues = IssueRecord.objects.filter(
            book_copy__book=book,
            status='issued'
        ).exists()
        if has_active_issues:
            messages.error(request, f'Cannot delete "{book.title}" because one or more copies are currently issued.')
            return redirect('books:book_detail', pk=book.pk)
    except Exception:
        pass

    title = book.title
    book.delete()
    messages.success(request, f'Book "{title}" and all its physical copies were deleted.')
    return redirect('books:book_list')


# ─── Physical Copies Management ───────────────────────────────────────────────

@login_required
@librarian_required
def copy_add(request, book_pk):
    book = get_object_or_404(Book, pk=book_pk)
    if request.method == 'POST':
        form = BookCopyForm(request.POST)
        if form.is_valid():
            copy = form.save(commit=False)
            copy.book = book
            with transaction.atomic():
                book = Book.objects.select_for_update().get(pk=book_pk)
                copy.save()
                update_queue(book)
            messages.success(request, f'Copy {copy.copy_code} added successfully.')
        else:
            for err in form.errors.values():
                messages.error(request, err.as_text())
    return redirect('books:book_detail', pk=book_pk)


@login_required
@librarian_required
@transaction.atomic
def copy_repaired(request, pk):
    copy = get_object_or_404(BookCopy, pk=pk)
    if request.method == 'POST':
        book = Book.objects.select_for_update().get(pk=copy.book_id)
        copy.refresh_from_db()
        if copy.condition == 'repair':
            copy.condition = 'good'
            copy.is_available = True
            copy.save()
            update_queue(book)
    return redirect('books:book_detail', pk=copy.book_id)


@login_required
@librarian_required
@transaction.atomic
def copy_delete(request, pk):
    if request.method != 'POST':
        return redirect('books:book_list')

    copy = get_object_or_404(BookCopy, pk=pk)
    book_pk = copy.book_id
    book = Book.objects.select_for_update().get(pk=book_pk)
    copy.refresh_from_db()
    from apps.circulation.models import IssueRecord
    if IssueRecord.objects.filter(book_copy=copy, status='issued').exists():
        messages.error(request, 'Return this copy before removing it.')
        return redirect('books:book_detail', pk=book_pk)
    holds = update_queue(book)
    if copy.is_available and book.copies.filter(is_available=True).count() <= len(holds):
        messages.error(request, 'This copy is needed for a current pickup.')
        return redirect('books:book_detail', pk=book_pk)

    code = copy.copy_code
    copy.delete()
    messages.success(request, f'Copy {code} removed.')
    return redirect('books:book_detail', pk=book_pk)


# ─── Authors Management ───────────────────────────────────────────────────────

@login_required
@librarian_required
def author_list(request):
    q = request.GET.get('q', '').strip()
    authors = Author.objects.annotate(num_books=Count('books')).order_by('name')
    if q:
        authors = authors.filter(name__icontains=q)

    paginator = Paginator(authors, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'books/author_list.html', {'page_obj': page_obj, 'q': q})


@login_required
@librarian_required
def author_add(request):
    if request.method == 'POST':
        form = AuthorForm(request.POST)
        if form.is_valid():
            author = form.save()
            messages.success(request, f'Author "{author.name}" added successfully.')
            return redirect('books:author_list')
    else:
        form = AuthorForm()
    return render(request, 'books/author_form.html', {'form': form, 'title': 'Add Author', 'action': 'Add'})


@login_required
@librarian_required
def author_edit(request, pk):
    author = get_object_or_404(Author, pk=pk)
    if request.method == 'POST':
        form = AuthorForm(request.POST, instance=author)
        if form.is_valid():
            form.save()
            messages.success(request, f'Author "{author.name}" updated.')
            return redirect('books:author_list')
    else:
        form = AuthorForm(instance=author)
    return render(request, 'books/author_form.html', {'form': form, 'title': f'Edit — {author.name}', 'action': 'Edit', 'author': author})


@login_required
@librarian_required
def author_delete(request, pk):
    if request.method != 'POST':
        return redirect('books:author_list')
    author = get_object_or_404(Author, pk=pk)
    if author.books.exists():
        messages.error(request, f'Cannot delete author "{author.name}" because books are linked to them.')
        return redirect('books:author_list')
    name = author.name
    author.delete()
    messages.success(request, f'Author "{name}" deleted.')
    return redirect('books:author_list')


# ─── Publishers Management ────────────────────────────────────────────────────

@login_required
@librarian_required
def publisher_list(request):
    q = request.GET.get('q', '').strip()
    publishers = Publisher.objects.annotate(num_books=Count('books')).order_by('name')
    if q:
        publishers = publishers.filter(name__icontains=q)

    paginator = Paginator(publishers, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'books/publisher_list.html', {'page_obj': page_obj, 'q': q})


@login_required
@librarian_required
def publisher_add(request):
    if request.method == 'POST':
        form = PublisherForm(request.POST)
        if form.is_valid():
            pub = form.save()
            messages.success(request, f'Publisher "{pub.name}" added successfully.')
            return redirect('books:publisher_list')
    else:
        form = PublisherForm()
    return render(request, 'books/publisher_form.html', {'form': form, 'title': 'Add Publisher', 'action': 'Add'})


@login_required
@librarian_required
def publisher_edit(request, pk):
    pub = get_object_or_404(Publisher, pk=pk)
    if request.method == 'POST':
        form = PublisherForm(request.POST, instance=pub)
        if form.is_valid():
            form.save()
            messages.success(request, f'Publisher "{pub.name}" updated.')
            return redirect('books:publisher_list')
    else:
        form = PublisherForm(instance=pub)
    return render(request, 'books/publisher_form.html', {'form': form, 'title': f'Edit — {pub.name}', 'action': 'Edit', 'publisher': pub})


@login_required
@librarian_required
def publisher_delete(request, pk):
    if request.method != 'POST':
        return redirect('books:publisher_list')
    pub = get_object_or_404(Publisher, pk=pk)
    name = pub.name
    pub.delete()
    messages.success(request, f'Publisher "{name}" deleted.')
    return redirect('books:publisher_list')


# ─── Categories Management ────────────────────────────────────────────────────

@login_required
@librarian_required
def category_list(request):
    q = request.GET.get('q', '').strip()
    categories = Category.objects.annotate(num_books=Count('books')).order_by('name')
    if q:
        categories = categories.filter(name__icontains=q)

    paginator = Paginator(categories, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'books/category_list.html', {'page_obj': page_obj, 'q': q})


@login_required
@librarian_required
def category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f'Category "{cat.name}" added successfully.')
            return redirect('books:category_list')
    else:
        form = CategoryForm()
    return render(request, 'books/category_form.html', {'form': form, 'title': 'Add Category', 'action': 'Add'})


@login_required
@librarian_required
def category_edit(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=cat)
        if form.is_valid():
            form.save()
            messages.success(request, f'Category "{cat.name}" updated.')
            return redirect('books:category_list')
    else:
        form = CategoryForm(instance=cat)
    return render(request, 'books/category_form.html', {'form': form, 'title': f'Edit — {cat.name}', 'action': 'Edit', 'category': cat})


@login_required
@librarian_required
def category_delete(request, pk):
    if request.method != 'POST':
        return redirect('books:category_list')
    cat = get_object_or_404(Category, pk=pk)
    name = cat.name
    cat.delete()
    messages.success(request, f'Category "{name}" deleted.')
    return redirect('books:category_list')
