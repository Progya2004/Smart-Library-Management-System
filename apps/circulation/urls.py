from django.urls import path
from . import views

app_name = 'circulation'

urlpatterns = [
    path('',                        views.issue_list,    name='issue_list'),
    path('issue/',                  views.issue_book,    name='issue_book'),
    path('<int:pk>/',               views.issue_detail,  name='issue_detail'),
    path('<int:pk>/return/',        views.return_book,   name='return_book'),
    path('overdue/',                views.overdue_list,  name='overdue_list'),
    path('history/',                views.history,       name='history'),
]
