"""dashboard/views.py — stub views."""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

@login_required
def dashboard_redirect(request):
    if request.user.is_staff:
        return redirect('dashboard:admin')
    return redirect('dashboard:student')

@login_required
def admin_dashboard(request):
    return render(request, 'dashboard/admin_dashboard.html')

@login_required
def student_dashboard(request):
    return render(request, 'dashboard/student_dashboard.html')

@login_required
def api_monthly_issues(request):
    return JsonResponse({'labels': [], 'data': []})

@login_required
def api_top_books(request):
    return JsonResponse({'labels': [], 'data': []})

@login_required
def api_category_dist(request):
    return JsonResponse({'labels': [], 'data': []})

@login_required
def api_fine_collection(request):
    return JsonResponse({'labels': [], 'data': []})
