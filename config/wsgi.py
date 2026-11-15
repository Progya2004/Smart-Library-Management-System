"""
WSGI config for Smart Library Management System.
Exposes the WSGI callable as a module-level variable named ``application`` and ``app``.
"""
import os
import sys
from pathlib import Path

# Add project root directory to Python path for serverless runtimes
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Ensure PyMySQL is registered before Django connects to database
import pymysql
pymysql.install_as_MySQLdb()

# Default to production settings for WSGI entry points (web server)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', os.environ.get('DJANGO_SETTINGS_MODULE', 'config.settings.production'))

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()

# Vercel serverless function entrypoint alias
app = application
