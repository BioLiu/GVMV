from celery import Celery, platforms
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'VarViewDjango.settings')
platforms.C_FORCE_ROOT = True

# 1. 创建celery实例
celery_app = Celery('VarViewDjango')

# 2. 直接从 Django settings 读取配置
celery_app.config_from_object('django.conf:settings', namespace='CELERY')

# 2.1 使用Django的设置来配置Celery
# from django.conf import settings
# celery_app.conf.update(
#     broker_url=settings.CELERY_BROKER_URL,
#     result_backend=settings.CELERY_RESULT_BACKEND,
#     timezone=settings.TIME_ZONE,
#     task_track_started=True,
#     task_time_limit=30 * 60,
#     accept_content=['json'],
#     task_serializer='json',
#     result_serializer='json',
# )

# 3. 自动注册异步任务
celery_app.autodiscover_tasks([
    'celery_tasks.variations',
])