"""books/views.py — stub views."""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test

def is_librarian(user):
    return user.is_authenticated and user.is_staff

def librarian_required(fn):
    return user_passes_test(is_librarian, login_url='accounts:login')(fn)

def book_list(request):
    return render(request, 'books/book_list.html')

def book_add(request):
    return render(request, 'books/book_form.html')

def book_detail(request, pk):
    return render(request, 'books/book_detail.html')

def book_edit(request, pk):
    return render(request, 'books/book_form.html')

def book_delete(request, pk):
    return redirect('books:book_list')

def copy_add(request, book_pk):
    return redirect('books:book_detail', pk=book_pk)

def copy_delete(request, pk):
    return redirect('books:book_list')

def author_list(request):
    return render(request, 'books/author_list.html')

def author_add(request):
    return render(request, 'books/author_form.html')

def author_edit(request, pk):
    return render(request, 'books/author_form.html')

def author_delete(request, pk):
    return redirect('books:author_list')

def publisher_list(request):
    return render(request, 'books/publisher_list.html')

def publisher_add(request):
    return render(request, 'books/publisher_form.html')

def publisher_edit(request, pk):
    return render(request, 'books/publisher_form.html')

def publisher_delete(request, pk):
    return redirect('books:publisher_list')

def category_list(request):
    return render(request, 'books/category_list.html')

def category_add(request):
    return render(request, 'books/category_form.html')

def category_edit(request, pk):
    return render(request, 'books/category_form.html')

def category_delete(request, pk):
    return redirect('books:category_list')
