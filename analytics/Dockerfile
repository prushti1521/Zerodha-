FROM python:3.12-slim
WORKDIR /app
COPY analytics/requirements.txt analytics/requirements-ml.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements-ml.txt
COPY analytics /app/analytics
RUN useradd -m appuser
USER appuser
CMD ["uvicorn","analytics.api:app","--host","0.0.0.0","--port","8000"]
