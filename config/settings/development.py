"""Development settings — extends base."""
from .base import *  # noqa

DEBUG = True

# Allow all hosts in development
ALLOWED_HOSTS = ['*']

# Show emails in console during development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Django debug toolbar can be added here if needed
# INSTALLED_APPS += ['debug_toolbar']
