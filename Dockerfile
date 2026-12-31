FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    BIND=0.0.0.0 \
    RELAY_AUTH_MODE=open \
    RELAY_MAX_CONNECTIONS=512 \
    RELAY_TIMEOUT=60

WORKDIR /app

COPY app.py relay.py relay_auth.py relay_admin.py shared_sessions.py ./

RUN mkdir -p /data && useradd -u 10001 -r -s /sbin/nologin relay && chown -R 10001:10001 /app /data
USER 10001:10001

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import os, urllib.request; port = os.getenv('PORT', '8080'); urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz', timeout=3).read()"

CMD ["python", "app.py"]
