FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir . && mkdir /data && chown 10001:10001 /data
COPY common common
COPY models models
COPY analysis_service analysis_service
USER 10001:10001
CMD ["uvicorn", "analysis_service.adapters.api:app", "--host", "0.0.0.0", "--port", "8000"]
