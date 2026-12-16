"""Runtime settings; credentials are supplied externally."""
import os

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',') if host.strip()]
ROOT_URLCONF = 'crm.urls'
WSGI_APPLICATION = 'crm.wsgi.application'
INSTALLED_APPS = []
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware']
USE_TZ = True
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.environ.get('PGDATABASE', ''),
    'USER': os.environ.get('PGUSER', ''),
    'PASSWORD': os.environ.get('PGPASSWORD', ''),
    'HOST': os.environ.get('PGHOST', ''),
    'PORT': os.environ.get('PGPORT', '5432'),
    'OPTIONS': {'sslmode': os.environ.get('PGSSLMODE', 'verify-full'), 'connect_timeout': 5},
    'CONN_MAX_AGE': 0,
}}
