"""
Vercel serverless function entry point for Smart Library Management System.
Imports the WSGI application configured for production.
"""
import os
import sys
from pathlib import Path

# Add project root directory to Python path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Ensure PyMySQL is registered before Django tries to connect to database
import pymysql
pymysql.install_as_MySQLdb()

os.environ.setdefault('DJANGO_SETTINGS_MODULE', os.environ.get('DJANGO_SETTINGS_MODULE', 'config.settings.production'))

from config.wsgi import application

# Vercel looks for 'app' or 'application' callable
app = application
