FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY server.py wallet.py demo.py ./
COPY public/ ./public/
USER 65532:65532
EXPOSE 8080
CMD ["sh", "-c", "exec python -u demo.py --host 0.0.0.0 --port ${PORT:-8080}"]
