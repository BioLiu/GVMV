from django.conf import settings
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import CeleryTaskRecord
from .serializers import (
    VariationSubmissionSerializer,
    TaskResponseSerializer,
    TaskStatusSerializer
)
from celery_tasks.variations.tasks import variation_analysis
from VarViewDjango.utils.generate_uuid import generate_unique_id

SNAKEMAKE_CONFIG_ROOT = settings.SNAKEMAKE_CONFIG_ROOT


class VariationAnalysisCreateAPIView(APIView):
    """
    提交变异分析任务
    """

    def post(self, request):
        serializer = VariationSubmissionSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid data', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # 校验数据成功后，根据请求者的信息生成任务的uuid
            task_id = str(generate_unique_id(self.request))
            # 创建任务记录
            task_record = CeleryTaskRecord.objects.create(
                task_id=task_id,
                task_input=serializer.validated_data,
                status='PENDING'
            )
            # 返回任务的task_id
            response_data = {
                'task_id': task_record.task_id,
                'status': 'PENDING',
                'message': 'Task submitted successfully'
            }
            # 启动 变异分析Celery 任务
            variation_analysis.apply_async(
                args=[serializer.validated_data, task_record.task_id],
                task_id=task_record.task_id,
            )
            response_serializer = TaskResponseSerializer(response_data)
            return Response(response_serializer.data, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            return Response(
                {'error': f'Failed to submit task: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VariationAnalysisRetrieveAPIView(APIView):
    """
    查询任务状态
    """

    def get(self, request, task_id):
        try:
            task_record = CeleryTaskRecord.objects.get(task_id=task_id)
            serializer = TaskStatusSerializer(task_record)
            return Response(serializer.data)

        except CeleryTaskRecord.DoesNotExist:
            return Response(
                {'error': f'Task {task_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )