"""accounts/admin.py — registers models with Django admin."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import StudentProfile


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = 'Student Profile'
    fields = ('student_id', 'phone', 'department', 'account_active')


class CustomUserAdmin(UserAdmin):
    inlines = (StudentProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active')


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display  = ('student_id', 'full_name', 'department', 'phone', 'account_active', 'registered_at')
    list_filter   = ('department', 'account_active')
    search_fields = ('student_id', 'user__first_name', 'user__last_name', 'user__email')
    readonly_fields = ('registered_at',)
