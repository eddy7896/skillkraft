FROM python:3.12-slim
ENV JMETER=apache-jmeter-5.6.3
RUN apt-get update && apt-get install -y --no-install-recommends default-jre-headless curl \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /tmp/jmeter.tgz https://archive.apache.org/dist/jmeter/binaries/$JMETER.tgz \
    && echo "5978a1a35edb5a7d428e270564ff49d2b1b257a65e17a759d259a9283fc17093e522fe46f474a043864aea6910683486340706d745fcdf3db1505fd71e689083  /tmp/jmeter.tgz" | sha512sum -c - \
    && tar -xzf /tmp/jmeter.tgz -C /opt && rm /tmp/jmeter.tgz && ln -s /opt/$JMETER/bin/jmeter /usr/local/bin/jmeter \
    && pip install --no-cache-dir fastapi==0.170.5 uvicorn==0.58.0 python-multipart==0.0.37
COPY harness.py /opt/harness.py
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/tmp JVM_ARGS="-Xms128m -Xmx384m -Djava.io.tmpdir=/tmp"
WORKDIR /tmp
USER 65534:65534
CMD ["python", "/opt/harness.py"]
