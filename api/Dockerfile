FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --require-hashes --only-binary=:all: --no-cache-dir -r requirements.txt
ARG VERSION=0.1.1
ENV RELEASE=$VERSION LOG_DIR=/logs
LABEL org.opencontainers.image.title="Service Request Tracker" org.opencontainers.image.version=$VERSION
COPY main.py .
COPY static/ static/
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
