from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_list, name='notification_list'),
    path('<int:pk>/read/', views.mark_read, name='mark_read'),
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),

    # Scheduled serverless webhook endpoints (for Vercel Cron or external schedulers)
    path('cron/send-overdue/', views.cron_send_overdue, name='cron_send_overdue'),
    path('cron/expire-reservations/', views.cron_expire_reservations, name='cron_expire_reservations'),
]
