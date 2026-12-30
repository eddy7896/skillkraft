FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir selenium==4.55.0 pytest==8.4.2 fastapi==0.170.5 uvicorn==0.58.0 python-multipart==0.0.37
COPY harness.py /opt/harness.py
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
WORKDIR /tmp
USER 65534:65534
CMD ["python", "/opt/harness.py"]
