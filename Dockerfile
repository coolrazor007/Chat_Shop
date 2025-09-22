# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Needed to build uvicorn[standard] extras (uvloop, httptools)
RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl iputils-ping && rm -rf /var/lib/apt/lists/*

# Copy the repo so editable installs (-e) resolve local package paths
COPY . /app

# Install dependencies for all local packages via the workspace requirements
RUN pip install --upgrade pip wheel && \
    pip install -r requirements-local.txt

EXPOSE 8000

# Sensible container defaults
ENV API_HOST=0.0.0.0 \
    API_PORT=8000 \
    APP_ENV=container

CMD ["uvicorn", "chatshop.api.main:app", "--host", "0.0.0.0", "--port", "8000"]