FROM python:3.12-slim
RUN pip install --no-cache-dir pytest==8.4.2
COPY harness.py /opt/harness.py
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /tmp
USER 65534:65534
CMD ["python", "/opt/harness.py"]
