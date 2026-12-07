# DashyNMS Server: one LibreNMS image for full servers (DASHYNMS_MODE=full) and
# remote pollers (DASHYNMS_MODE=probe). The upstream release comes from
# sources/librenms.json; base images are pinned by digest.

FROM composer/composer:2.11.3-bin@sha256:2990de2e55e336422625cdac47b76dcf66a19e5b624d9c8b2f2c30a016242a58 AS composer

# PHP runtime shared by the build and runtime stages.
FROM alpine:3.25@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc AS php
# Upgrade the base packages too: Alpine ships security fixes before a new base image.
RUN apk upgrade --no-cache && apk add --no-cache \
      php84 \
      php84-ctype \
      php84-curl \
      php84-dom \
      php84-fileinfo \
      php84-gd \
      php84-gmp \
      php84-iconv \
      php84-ldap \
      php84-mbstring \
      php84-mysqlnd \
      php84-opcache \
      php84-openssl \
      php84-pcntl \
      php84-pdo \
      php84-pdo_mysql \
      php84-phar \
      php84-posix \
      php84-session \
      php84-simplexml \
      php84-snmp \
      php84-sockets \
      php84-tokenizer \
      php84-xml \
      php84-xmlwriter \
      php84-zip \
    && ln -s /usr/bin/php84 /usr/bin/php

# Fetch the pinned LibreNMS commit and install production Composer dependencies.
FROM php AS source
SHELL ["/bin/ash", "-o", "pipefail", "-c"]
RUN apk add --no-cache git jq
COPY --from=composer /composer /usr/local/bin/composer
COPY sources/librenms.json /tmp/librenms.json
# artisan only runs as a user named librenms, never root.
RUN adduser -D -h /home/librenms librenms && install -d -o librenms -g librenms /src
# hadolint ignore=DL3066
USER librenms
WORKDIR /src
RUN set -eu; \
    url="$(jq -er .url /tmp/librenms.json)"; \
    tag="$(jq -er .tag /tmp/librenms.json)"; \
    commit="$(jq -er .commit /tmp/librenms.json)"; \
    [ "$url" = "https://github.com/librenms/librenms.git" ] || { echo "Unexpected upstream URL: $url" >&2; exit 1; }; \
    printf '%s' "$commit" | grep -Eqx '[0-9a-f]{40}' || { echo "Commit must be a full SHA" >&2; exit 1; }; \
    git init -q; \
    git remote add origin "$url"; \
    git fetch -q --depth 1 origin "refs/tags/$tag:refs/tags/$tag"; \
    tagged="$(git rev-parse "refs/tags/$tag^{commit}")"; \
    [ "$tagged" = "$commit" ] || { echo "Tag $tag points to $tagged, not the pinned $commit" >&2; exit 1; }; \
    git checkout -q --detach "$commit"; \
    [ "$(git rev-parse HEAD)" = "$commit" ]; \
    rm -rf .git
RUN set -eu; \
    COMPOSER_CACHE_DIR=/tmp/composer-cache composer install \
      --no-dev --optimize-autoloader --no-interaction --no-ansi --no-progress; \
    # LibreNMS writes a .env with a node ID and VAPID keys during install. Each
    # container generates its own at first boot, so none may ship in the image.
    rm -rf .env /tmp/composer-cache; \
    rm -rf tests doc .github .editorconfig .gitattributes .gitignore phpstan*.neon phpunit.xml \
      rector.php pint.json mkdocs.yml package.json package-lock.json vite.config.mjs

FROM php AS runtime
COPY docker/requirements-dispatcher.txt docker/dispatcher-wheels.sha256 /tmp/dispatcher/
# The checksum file names wheels relative to their download directory, and pip
# takes the wheel list as separate words.
# hadolint ignore=DL3003,SC2046
RUN set -eu; \
    apk add --no-cache \
      fping \
      mariadb-client \
      net-snmp-tools \
      nginx \
      php84-fpm \
      py3-dotenv \
      py3-psutil \
      py3-pymysql \
      py3-redis \
      py3-setuptools \
      python3 \
      rrdtool \
      rrdtool-cached \
      s6 \
      ttf-dejavu \
      tzdata; \
    apk add --no-cache --virtual .build-only libcap-setcap py3-pip; \
    python3 -m pip download --no-cache-dir --no-deps --only-binary=:all: \
      --dest /tmp/dispatcher/wheels -r /tmp/dispatcher/requirements-dispatcher.txt; \
    (cd /tmp/dispatcher/wheels && sha256sum -c ../dispatcher-wheels.sha256); \
    python3 -m pip install --no-cache-dir --no-deps --no-index --break-system-packages \
      $(awk '{print "/tmp/dispatcher/wheels/" $2}' /tmp/dispatcher/dispatcher-wheels.sha256); \
    # fping needs raw ICMP sockets when unprivileged ICMP is unavailable.
    setcap cap_net_raw+ep /usr/sbin/fping; \
    apk del .build-only; \
    rm -rf /tmp/dispatcher /root/.cache; \
    addgroup -g 1000 librenms; \
    adduser -D -H -h /opt/librenms -s /sbin/nologin -G librenms -u 1000 librenms

COPY --from=source --chown=root:root /src /opt/librenms
COPY docker/rootfs/ /
COPY LICENSE NOTICES.md sources/librenms.json /usr/share/licenses/dashynms-server/

WORKDIR /opt/librenms
RUN set -eu; \
    cp LICENSE.txt /usr/share/licenses/dashynms-server/LibreNMS-LICENSE.txt; \
    rm -rf logs rrd; \
    ln -s /data/logs logs; \
    ln -s /data/rrd rrd; \
    ln -s /run/dashynms/.env .env; \
    ln -s /usr/local/lib/dashynms/config.php config.php; \
    ln -s /opt/librenms/lnms /usr/local/bin/lnms; \
    chown -R librenms:librenms storage bootstrap/cache; \
    install -d -o librenms -g librenms -m 0750 /data /run/dashynms; \
    chmod 0755 /usr/local/bin/dashynms-entrypoint /usr/local/bin/healthcheck \
      /etc/dashynms/services/*/run

ENV TZ=UTC \
    LIBRENMS_DOCKER=1 \
    PHP_MEMORY_LIMIT=512M \
    PHP_FPM_MAX_CHILDREN=8 \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

LABEL org.opencontainers.image.title="DashyNMS Server" \
      org.opencontainers.image.description="LibreNMS for full servers and remote probes, selected with DASHYNMS_MODE" \
      org.opencontainers.image.source="https://github.com/DashyNMS/server" \
      org.opencontainers.image.licenses="MIT AND GPL-3.0-or-later"

USER 1000:1000
EXPOSE 8080
STOPSIGNAL SIGTERM
HEALTHCHECK --interval=30s --timeout=10s --start-period=10m --start-interval=5s --retries=3 \
  CMD ["/usr/local/bin/healthcheck"]
ENTRYPOINT ["/usr/local/bin/dashynms-entrypoint"]
