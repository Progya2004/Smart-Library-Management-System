"""circulation/views.py — stub views."""
from django.shortcuts import render, redirect

def issue_list(request):
    return render(request, 'circulation/issue_list.html')

def issue_book(request):
    return render(request, 'circulation/issue_form.html')

def issue_detail(request, pk):
    return render(request, 'circulation/issue_detail.html')

def return_book(request, pk):
    return redirect('circulation:issue_list')

def overdue_list(request):
    return render(request, 'circulation/overdue_list.html')

def history(request):
    return render(request, 'circulation/history.html')
