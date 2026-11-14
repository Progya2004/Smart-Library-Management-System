"""fines/views.py — stub views."""
from django.shortcuts import render, redirect

def fine_list(request):
    return render(request, 'fines/fine_list.html')

def fine_detail(request, pk):
    return render(request, 'fines/fine_detail.html')

def fine_pay(request, pk):
    return redirect('fines:fine_list')

def fine_waive(request, pk):
    return redirect('fines:fine_list')

def fine_report(request):
    return render(request, 'fines/fine_report.html')
