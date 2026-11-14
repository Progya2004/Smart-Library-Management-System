"""notifications/views.py — stub views."""
from django.shortcuts import render, redirect

def notification_list(request):
    return render(request, 'notifications/notification_list.html')

def mark_read(request, pk):
    return redirect('notifications:notification_list')

def mark_all_read(request):
    return redirect('notifications:notification_list')
