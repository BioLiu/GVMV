# Django application container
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
    curl \
    vim \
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

# Collect static files
RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "VarViewDjango.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]