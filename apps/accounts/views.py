"""
accounts/views.py
Stub views — full implementation in Phase 2.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponseForbidden

# ─── Helpers ─────────────────────────────────────────────────────────────────

def is_librarian(user):
    return user.is_authenticated and user.is_staff


def librarian_required(view_func):
    decorated = user_passes_test(is_librarian, login_url='accounts:login')(view_func)
    return decorated

# ─── Auth ────────────────────────────────────────────────────────────────────

def login_view(request):
    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    return redirect('accounts:login')

def register_view(request):
    return render(request, 'accounts/register.html')

# ─── Student management (admin only) ─────────────────────────────────────────

@login_required
@librarian_required
def student_list(request):
    return render(request, 'accounts/student_list.html')

@login_required
@librarian_required
def student_add(request):
    return render(request, 'accounts/student_form.html')

@login_required
@librarian_required
def student_detail(request, pk):
    return render(request, 'accounts/student_detail.html')

@login_required
@librarian_required
def student_edit(request, pk):
    return render(request, 'accounts/student_form.html')

@login_required
@librarian_required
def student_toggle(request, pk):
    return redirect('accounts:student_list')

@login_required
@librarian_required
def student_delete(request, pk):
    return redirect('accounts:student_list')

@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html')
