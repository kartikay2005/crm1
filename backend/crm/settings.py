"""Runtime settings; credentials are supplied externally."""
import os

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',') if host.strip()]
ROOT_URLCONF = 'crm.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates')], 'APP_DIRS': True}]
WSGI_APPLICATION = 'crm.wsgi.application'
INSTALLED_APPS = ['django.contrib.auth', 'django.contrib.contenttypes', 'rest_framework', 'tenancy', 'sales', 'support', 'commerce', 'marketing', 'workflows', 'data_lifecycle', 'ai_assistant']
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
REST_FRAMEWORK = {'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer']}
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
USE_TZ = True
CRM_PUBLIC_BASE_URL = os.environ.get('CRM_PUBLIC_BASE_URL', '').rstrip('/')
DEFAULT_FROM_EMAIL = os.environ.get('CRM_FROM_EMAIL', '')
EMAIL_BACKEND = os.environ.get('CRM_EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_FILE_PATH = os.environ.get('CRM_EMAIL_FILE_PATH', '')
EMAIL_HOST = os.environ.get('CRM_SMTP_HOST', 'smtp-relay.brevo.com')
EMAIL_PORT = int(os.environ.get('CRM_SMTP_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('CRM_SMTP_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('CRM_SMTP_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('CRM_SMTP_TLS', 'true').lower() == 'true'
EMAIL_TIMEOUT = 10
PASSWORD_RESET_TIMEOUT = 3600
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
