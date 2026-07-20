"""
Default settings for VarViewDjango project
Base configuration with common settings and environment variable defaults
"""

import sys
import os.path
from pathlib import Path
from datetime import timedelta
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
# Add package path
sys.path.insert(0, os.path.join(BASE_DIR, 'apps'))

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/3.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-p*o@o!h5ij@-64kd9*8t(9gx6ji$$oy-lw(!nj9^(3kutrhws(')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party modules
    'rest_framework',  # DRF
    'corsheaders',  # cors
    'rest_framework_simplejwt',  # JWT

    # Custom created sub-applications
    'variations.apps.VariationsConfig',  # Variation module
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'VarViewDjango.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'VarViewDjango.wsgi.application'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"
STATIC_ROOT = os.path.join(BASE_DIR, "static")

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# DRF configuration
REST_FRAMEWORK = {
    'EXCEPTION_HANDLER': 'VarViewDjango.utils.exceptions.exception_handler',  # Exception handling
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication'
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        # 'rest_framework.permissions.IsAuthenticated'  # Default permission: authenticated users
        'rest_framework.permissions.AllowAny'  # Allow unrestricted access regardless of authentication status
    ],
}

# JWT related configuration
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=7),  # JWT validity period
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

# Project related path configuration
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
# Mission root directory
MISSION_ROOT = os.path.join(MEDIA_ROOT, 'mission')
# Variation task working root directory
VARIATION_ROOT = os.path.join(MISSION_ROOT, 'variation/')
# Snakemake configuration root directory
SNAKEMAKE_CONFIG_ROOT = os.path.join(BASE_DIR.parent, 'snake/configuration')

# NCBI_EMAIL WARNING: set your email address for NCBI E-utilities access (required by NCBI policy)
NCBI_EMAIL = os.environ.get('NCBI_EMAIL', False)
if not NCBI_EMAIL:
    raise ImproperlyConfigured(
        "NCBI_EMAIL environment variable is required but not set or empty. "
        "Please set it according to NCBI policy (e.g., your email address)."
    )

# CORS configuration (relaxed for development, strict for production)
CORS_ALLOW_CREDENTIALS = True  # Carry cookie during cross-origin requests

# Celery configuration
CELERY_TIMEZONE = 'Asia/Shanghai'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'

# Snakemake configuration
SNAKEMAKE_CONFIG = {
    'use_conda': True,
}

# Number of days to retain Celery task results. Defaults to 2 days.
CELERY_RESULT_EXPIRES_DAYS = os.environ.get('CELERY_RESULT_EXPIRES_DAYS', 2)