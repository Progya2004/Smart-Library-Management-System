"""Root URL configuration for Smart Library Management System."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django admin (available to superusers only)
    path('admin/', admin.site.urls),

    # Application URL namespaces
    path('accounts/',      include('apps.accounts.urls',      namespace='accounts')),
    path('books/',         include('apps.books.urls',         namespace='books')),
    path('circulation/',   include('apps.circulation.urls',   namespace='circulation')),
    path('fines/',         include('apps.fines.urls',         namespace='fines')),
    path('reservations/',  include('apps.reservations.urls',  namespace='reservations')),
    path('notifications/', include('apps.notifications.urls', namespace='notifications')),
    path('dashboard/',     include('apps.dashboard.urls',     namespace='dashboard')),

    # Root: redirect / to /dashboard/
    path('', __import__('django.views.generic', fromlist=['RedirectView']).RedirectView.as_view(url='/dashboard/', permanent=False)),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
