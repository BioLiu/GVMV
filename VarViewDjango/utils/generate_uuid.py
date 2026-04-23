# 根据用于的IP和系统时间生成uuid
import time
import uuid


def generate_unique_id(request):
    """
    从用户的请求中提取用户IP地址，结合系统时间，生成uuid
    :param request: Django的request实例对象
    :return: uuid字符串
    """
    # 获取IP地址
    ip = request.META['REMOTE_ADDR']
    # 获取当前时间
    current_time = str(time.time())
    # 拼接字符串
    raw_string = ip + current_time
    # 根据IP与当前时间的字符串生成UUID
    return uuid.uuid5(uuid.NAMESPACE_DNS, raw_string)
