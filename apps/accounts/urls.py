from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/',    views.login_view,    name='login'),
    path('logout/',   views.logout_view,   name='logout'),
    path('register/', views.register_view, name='register'),
    # Admin-only: student management
    path('students/',                   views.student_list,   name='student_list'),
    path('students/add/',               views.student_add,    name='student_add'),
    path('students/<int:pk>/',          views.student_detail, name='student_detail'),
    path('students/<int:pk>/edit/',     views.student_edit,   name='student_edit'),
    path('students/<int:pk>/toggle/',   views.student_toggle, name='student_toggle'),
    path('students/<int:pk>/delete/',   views.student_delete, name='student_delete'),
    path('profile/',                    views.profile_view,   name='profile'),
]
