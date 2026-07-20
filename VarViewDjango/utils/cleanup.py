import os
import logging
from typing import Any
from django.utils import timezone
from django.conf import settings
from .file import delete_directory

logger = logging.getLogger(__name__)


def cleanup_expired_tasks(django_model: Any):
    """
    删除所有已过期的任务记录及对应的结果目录。
    返回被删除的记录列表（用于日志）。
    """
    now = timezone.now()
    expired_records = django_model.objects.filter(destroy_at__lte=now)
    deleted_ids = []
    for record in expired_records:
        task_id = record.task_id
        # 删除结果目录（如果存在）
        result_dir = os.path.join(settings.RESULTS_ROOT, task_id)
        try:
            if os.path.exists(result_dir):
                success = delete_directory(result_dir, ignore_errors=False, retries=2)
                if success:
                    logger.info(f"成功删除任务 {task_id} 的结果目录: {result_dir}")
                else:
                    logger.warning(f"任务 {task_id} 的结果目录删除失败: {result_dir}")
        except Exception as e:
            logger.error(f"删除任务 {task_id} 结果目录时异常: {e}")

        # 删除数据库记录（无论目录删除是否成功，记录都应删除）
        record.delete()
        deleted_ids.append(task_id)
        logger.info(f"已删除过期任务记录: {task_id} (destroy_at={record.destroy_at})")

    if deleted_ids:
        logger.info(f"本次清理共删除 {len(deleted_ids)} 个过期任务: {deleted_ids}")
    return deleted_ids