"""
Docker environment settings for VarViewDjango project
Extends default settings with Docker-specific configurations
"""

from .default import *
import os
from pathlib import Path

# ==================== 基础配置 ====================
DEBUG = os.environ.get('DEBUG', 'False') == 'True'

print("=" * 60)
print("Docker Settings Configuration - API Server Only")
print(f"  DEBUG: {DEBUG}")
print(f"  DEPLOY_MODE: {os.environ.get('DEPLOY_MODE', 'Not set')}")

# 允许访问的域名
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
if 'gvmv.eurekaomics.cn' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('gvmv.eurekaomics.cn')
print(f"  ALLOWED_HOSTS: {ALLOWED_HOSTS}")

# CSRF 配置
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:8080',
    'http://127.0.0.1:8080',
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://gvmv.eurekaomics.cn:8080',
    'http://gvmv.eurekaomics.cn:8000',
    'http://gvmv.eurekaomics.cn:443',
]

# CORS跨域配置
CORS_ORIGIN_WHITELIST = [
    'http://127.0.0.1:5173',
    'http://localhost:5173',
    'http://localhost:8080',
    'http://127.0.0.1:8080',
    'http://gvmv.eurekaomics.cn:5173',
    'http://gvmv.eurekaomics.cn:8080',
    'http://gvmv.eurekaomics.cn:443',
]

CORS_ALLOW_CREDENTIALS = True

print("=" * 60)

# ==================== 数据库配置 ====================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'variation_viewer'),
        'USER': os.environ.get('DB_USER', 'variation_viewer'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'e2eThTe2H87mcdFJ'),
        'HOST': os.environ.get('DB_HOST', 'varview-mysql'),
        'PORT': os.environ.get('DB_PORT', '3306'),
    }
}

# ==================== 模板配置 ====================
# API服务器不需要模板
TEMPLATES = []

# ==================== 静态文件配置 ====================
# Django只提供API，不需要处理静态文件
# 静态文件由Nginx提供
STATIC_URL = '/static/'
STATIC_ROOT = '/usr/share/nginx/html/static'
# 注意：这里设置为空列表，因为Django不提供前端静态文件
STATICFILES_DIRS = []

# 媒体文件配置
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
MISSION_ROOT = os.path.join(MEDIA_ROOT, 'mission')
VARIATION_ROOT = os.path.join(MISSION_ROOT, 'variation/')

# ==================== Redis & 缓存配置 ====================
REDIS_HOST = os.environ.get('REDIS_HOST', 'varview-redis')
REDIS_PORT = os.environ.get('REDIS_PORT', '6379')
REDIS_PASSWORD = os.environ.get('REDIS_PASSWORD', 'redis_password_123')


def build_redis_url(host, port, password=None, db=0):
    """构建 Redis 连接 URL"""
    if password:
        return f"redis://:{password}@{host}:{port}/{db}"
    else:
        return f"redis://{host}:{port}/{db}"

# 构建 Redis URL
if REDIS_PASSWORD:
    REDIS_BASE_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}"
else:
    REDIS_BASE_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}"

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": build_redis_url(REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, 0),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": REDIS_PASSWORD if REDIS_PASSWORD else None,
        }
    },
    "session": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": build_redis_url(REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, 1),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "PASSWORD": REDIS_PASSWORD if REDIS_PASSWORD else None,
        }
    },
}

# ==================== Celery 配置 ====================
CELERY_BROKER_URL = build_redis_url(REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, 2)
CELERY_RESULT_BACKEND = build_redis_url(REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, 2)
CELERY_TIMEZONE = 'Asia/Shanghai'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'

# ==================== 日志配置 ====================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {
            "format": "{levelname} {asctime} {module}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "celery": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# ==================== 安全配置 ====================
if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True

# ==================== 项目初始化 ====================
required_dirs = [
    '/app/logs',
    MEDIA_ROOT,
    MISSION_ROOT,
    VARIATION_ROOT,
]

for dir_path in required_dirs:
    os.makedirs(dir_path, exist_ok=True)
    print(f"Docker: Created/verified directory: {dir_path}")

print("=" * 60)
print("✓ Django API Server configuration loaded")
print("=" * 60)