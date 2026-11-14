"""reservations/views.py — stub views."""
from django.shortcuts import render, redirect

def reservation_list(request):
    return render(request, 'reservations/reservation_list.html')

def reservation_create(request, book_pk):
    return redirect('reservations:my_reservations')

def reservation_cancel(request, pk):
    return redirect('reservations:my_reservations')

def my_reservations(request):
    return render(request, 'reservations/my_reservations.html')
