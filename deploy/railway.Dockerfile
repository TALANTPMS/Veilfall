FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY *.py ./
COPY public/ ./public/
# The volume on /data is mounted as root, so the process keeps the default user.
EXPOSE 8080
CMD ["sh", "-c", "mkdir -p /data && exec python -u server.py --host 0.0.0.0 --port ${PORT:-8080} --db /data/veilfall.sqlite3"]
