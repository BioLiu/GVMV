from rest_framework.views import exception_handler as drf_exception_handler
import logging
from django.db import DatabaseError
from redis.exceptions import RedisError
from rest_framework.response import Response
from rest_framework import status


def exception_handler(exc, context):
    """
    在DRF捕获一场的基础上，增加对MySQL和Redis数据库异常的捕获
    :param exc: 异常对象
    :param context: 抛出异常的上下文（包含request对象和view对象）
    :return: Response响应对象
    """

    # 调用DRF默认的异常捕获函数进行异常拦截
    response = drf_exception_handler(exc, context)

    # 对捕获到的异常进行判断
    if response is not None:
        view = context['view']
        if isinstance(exc, DatabaseError) or isinstance(exc, RedisError):
            # 异常为数据库或者Redis异常
            logging.error('[%s]: %s' % (view, exc))  # 输出日志信息[视图]：异常信息
            # 在响应体中注明服务器内部异常和响应状态码
            response = Response(
                {'detail': '服务器内部错误'},
                status=status.HTTP_507_INSUFFICIENT_STORAGE
            )
    return response
