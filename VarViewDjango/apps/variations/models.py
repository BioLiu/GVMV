from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
CELERY_RESULT_EXPIRES_DAYS = settings.CELERY_RESULT_EXPIRES_DAYS


class CeleryTaskRecord(models.Model):
    TASK_STATUS = (
        ('PENDING', 'Pending'),
        ('STARTED', 'Started'),
        ('SUCCESS', 'Success'),
        ('FAILURE', 'Failure'),
        ('RETRY', 'Retry'),
        ('REVOKED', 'Revoked'),
    )

    task_id = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=TASK_STATUS, default='PENDING')
    task_input = models.JSONField(help_text="Task input parameters in JSON format")
    task_output = models.JSONField(null=True, blank=True, help_text="Task output in JSON format")
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    destroy_at = models.DateTimeField(help_text="Auto cleanup date")

    class Meta:
        db_table = 'celery_task_records'
        verbose_name = 'Celery Task Record'
        verbose_name_plural = 'Celery Task Records'
        indexes = [
            models.Index(fields=['task_id']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.destroy_at:
            self.destroy_at = timezone.now() + timedelta(days=CELERY_RESULT_EXPIRES_DAYS)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.task_id} - {self.status}"