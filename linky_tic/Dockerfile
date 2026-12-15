# Linky TIC : Python 3.12 + PostgreSQL 17 (Debian trixie), pour aarch64 et amd64
FROM python:3.12-slim-trixie

ENV TZ=Europe/Paris PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone \
 && mkdir -p /etc/postgresql-common \
 && echo "create_main_cluster = false" > /etc/postgresql-common/createcluster.conf \
 && apt-get update \
 && apt-get install -y --no-install-recommends tzdata postgresql jq \
 && rm -rf /var/lib/apt/lists/*

COPY app /src
RUN pip install /src && rm -rf /src

COPY run.sh /run.sh
COPY linky-sauvegarde /usr/local/bin/linky-sauvegarde
RUN chmod +x /run.sh /usr/local/bin/linky-sauvegarde

LABEL io.hass.type="addon" io.hass.name="Linky TIC"
CMD ["/run.sh"]
