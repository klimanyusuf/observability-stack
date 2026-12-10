# Build from the repo root:  docker build -f service/Dockerfile -t observed-service .
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir prometheus-client
COPY service/ ./service/
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
# Demo workload: drives requests through the instrumented handler so the metrics move.
CMD ["python", "-c", "import time; from service.app import InstrumentedService as S; s=S(); print('serving', flush=True); [s.handle('/') or time.sleep(0.05) for _ in iter(int, 1)]"]
