from django.urls import path
from . import views

app_name = 'fines'

urlpatterns = [
    path('',                        views.fine_list,    name='fine_list'),
    path('<int:pk>/',               views.fine_detail,  name='fine_detail'),
    path('<int:pk>/pay/',           views.fine_pay,     name='fine_pay'),
    path('<int:pk>/waive/',         views.fine_waive,   name='fine_waive'),
    path('report/',                 views.fine_report,  name='fine_report'),
]
