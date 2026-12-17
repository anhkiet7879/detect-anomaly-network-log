FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN grep -Ev '^(#|[[:space:]]*$|pytest\b)' requirements.txt > /tmp/requirements-runtime.txt \
    && pip install --upgrade pip \
    && pip install -r /tmp/requirements-runtime.txt \
    && rm -f /tmp/requirements-runtime.txt

COPY src/ ./src/
COPY config/ ./config/
COPY docs/playbooks/ ./docs/playbooks/

RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/data/incoming \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

CMD ["uvicorn", "src.service.main:app", "--host", "0.0.0.0", "--port", "8000"]
