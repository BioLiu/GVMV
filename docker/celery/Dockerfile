# Celery task container
# Use base image with conda
FROM continuumio/miniconda3:latest

ARG NCBI_EMAIL
ENV NCBI_EMAIL=${NCBI_EMAIL}

ENV PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    DEPLOY_MODE=docker \
    NCBI_EMAIL=build@placeholder.com

WORKDIR /app

# Copy environment files
COPY environment/environment.yml .
COPY requirements.txt .

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Create conda environment
RUN conda env create -f environment.yml && \
    conda clean -afy

# Activate conda environment
ENV PATH /opt/conda/envs/varview/bin:$PATH

# Copy project files
COPY . .

# Copy Docker environment configuration
COPY docker/django/settings_docker.py VarViewDjango/settings/docker.py

# Create log directory
RUN mkdir -p /app/logs

CMD ["celery", "-A", "celery_tasks.main", "worker", "--loglevel=info"]