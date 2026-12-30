FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-pip \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --break-system-packages fastapi==0.170.5 uvicorn==0.58.0 python-multipart==0.0.37 \
    && ln -s /usr/bin/python3 /usr/local/bin/python \
    && npm install --global newman@6.2.3 && npm cache clean --force
COPY harness.py /opt/harness.py
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
WORKDIR /tmp
USER 65534:65534
CMD ["python3", "/opt/harness.py"]
