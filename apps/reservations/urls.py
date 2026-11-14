from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path('',                        views.reservation_list,   name='reservation_list'),
    path('create/<int:book_pk>/',   views.reservation_create, name='reservation_create'),
    path('<int:pk>/cancel/',        views.reservation_cancel, name='reservation_cancel'),
    path('my/',                     views.my_reservations,    name='my_reservations'),
]
