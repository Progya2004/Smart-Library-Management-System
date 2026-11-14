from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('',        views.dashboard_redirect, name='index'),
    path('admin/',  views.admin_dashboard,    name='admin'),
    path('student/', views.student_dashboard, name='student'),
    # AJAX endpoints for chart data
    path('api/monthly-issues/',   views.api_monthly_issues,   name='api_monthly_issues'),
    path('api/top-books/',        views.api_top_books,        name='api_top_books'),
    path('api/category-dist/',    views.api_category_dist,    name='api_category_dist'),
    path('api/fine-collection/',  views.api_fine_collection,  name='api_fine_collection'),
]
