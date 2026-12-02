FROM python:3.12-slim-bookworm

RUN useradd -m -u 1000 user \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg \
        wget \
        ca-certificates \
        libcurl4 \
        libssl3 \
        liblzma5 \
        libsasl2-2 \
        libgssapi-krb5-2 \
    && wget -qO /tmp/mtx.tar.gz https://github.com/bluenviron/mediamtx/releases/download/v1.21.4/mediamtx_v1.21.4_linux_amd64.tar.gz \
    && tar -xzf /tmp/mtx.tar.gz -C /usr/local/bin mediamtx \
    && wget -qO /tmp/mongo.tgz https://fastdl.mongodb.org/linux/mongodb-linux-x86_64-debian12-7.0.14.tgz \
    && tar -xzf /tmp/mongo.tgz -C /tmp \
    && mv /tmp/mongodb-linux-x86_64-debian12-7.0.14/bin/mongod /usr/local/bin/mongod \
    && rm -rf /tmp/mtx.tar.gz /tmp/mongo.tgz /tmp/mongodb-linux-x86_64-debian12-7.0.14 \
    && mkdir -p /data/db /data/recordings /data/clips \
    && chmod 777 /data /data/db /data/recordings /data/clips \
    && rm -rf /var/lib/apt/lists/*

USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:/usr/local/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=user app ./app
COPY --chown=user assets ./assets
COPY --chown=user mediamtx.yml ./mediamtx.yml
COPY --chown=user start.sh ./start.sh

EXPOSE 7860
CMD ["sh", "/home/user/app/start.sh"]
