from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/',    views.login_view,    name='login'),
    path('logout/',   views.logout_view,   name='logout'),
    path('register/', views.register_view, name='register'),
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='accounts/reset.html', email_template_name='accounts/reset_email.txt',
        subject_template_name='accounts/reset_subject.txt',
        success_url=reverse_lazy('accounts:password_reset_done')), name='password_reset'),
    path('password-reset/sent/', auth_views.PasswordResetDoneView.as_view(
        template_name='accounts/reset.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='accounts/reset.html',
        success_url=reverse_lazy('accounts:password_reset_complete')), name='password_reset_confirm'),
    path('reset/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='accounts/reset.html'), name='password_reset_complete'),
    # Admin-only: student management
    path('students/',                   views.student_list,   name='student_list'),
    path('students/add/',               views.student_add,    name='student_add'),
    path('students/<int:pk>/',          views.student_detail, name='student_detail'),
    path('students/<int:pk>/edit/',     views.student_edit,   name='student_edit'),
    path('students/<int:pk>/toggle/',   views.student_toggle, name='student_toggle'),
    path('students/<int:pk>/delete/',   views.student_delete, name='student_delete'),
    path('profile/',                    views.profile_view,   name='profile'),
]
