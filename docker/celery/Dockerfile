# Celery任务容器
# 使用包含conda的基础镜像
FROM continuumio/miniconda3:latest

ENV PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    DEPLOY_MODE=docker

WORKDIR /app

# 复制环境文件
COPY environment/environment.yml .
COPY requirements.txt .

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 创建conda环境
RUN conda env create -f environment.yml && \
    conda clean -afy

# 激活conda环境
ENV PATH /opt/conda/envs/varview/bin:$PATH

# 复制项目文件
COPY . .

# 复制Docker环境配置
COPY docker/django/settings_docker.py VarViewDjango/settings/docker.py

# 创建日志目录
RUN mkdir -p /app/logs

CMD ["celery", "-A", "celery_tasks.main", "worker", "--loglevel=info"]