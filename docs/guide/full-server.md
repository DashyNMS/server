# Full server

A full server (`DASHYNMS_MODE=full`) runs the LibreNMS web UI and API, the dispatcher that schedules polling and discovery, the Laravel scheduler and, by default, a local rrdcached. Every process runs as the unprivileged `librenms` user (UID 1000), and the container needs only the `NET_RAW` capability, for `fping`.

## Settings

The template in [`compose/full`](../../compose/full/compose.yml) reads these settings from `.env`. The [`.env.example`](../../compose/full/.env.example) file explains each one.

| Setting | Default | What it's for |
| --- | --- | --- |
| `COMPOSE_PROFILES` | `db,redis` | Which bundled services to run. See [Existing MariaDB and Redis](existing-database-and-redis.md). |
| `DASHYNMS_IMAGE` | `ghcr.io/dashynms/server` | Image to run. Images are also on Docker Hub as `dashynms/server`. |
| `DASHYNMS_VERSION` | the pinned release | Image tag. See [Upgrades](upgrades.md). |
| `APP_URL` | `http://localhost:8080` | The address people use to open LibreNMS. LibreNMS uses it in links and emails. |
| `HTTP_BIND`, `HTTP_PORT` | `127.0.0.1`, `8080` | Where the web UI is published on the host. |
| `TZ` | `UTC` | Time zone for LibreNMS, PHP and MariaDB. |
| `APP_KEY` | none | Encryption key. Required, and every probe needs the same value. |
| `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD` | `db`, `3306`, `librenms`, `librenms`, none | The LibreNMS database. |
| `DB_BUFFER_POOL_SIZE` | `256M` | InnoDB buffer pool for the bundled MariaDB. |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`, `REDIS_PASSWORD` | `redis`, `6379`, `0`, none | The Redis server shared by every LibreNMS node. |
| `REDIS_MAXMEMORY` | `128mb` | Memory limit for the bundled Redis. |
| `RRDCACHED_ENABLE` | `true` | Run a local rrdcached to batch RRD writes. Set `false` to write RRD files directly, but keep it `true` if this server has remote probes: they send their graph data to this rrdcached. |
| `PHP_FPM_MAX_CHILDREN` | `8` | Most web requests handled at once. Each can use up to 512 MB. |
| `PROBE_BIND` | none | Only for remote probes. See [Remote probes](remote-probes.md). |

The container keeps its data in the `librenms` volume, mounted at `/data`:

- `config/` holds `identity.env`, the node identity and web push keys generated on the first start, and any settings files of your own.
- `rrd/` holds the RRD files behind every graph.
- `rrdcached/` holds rrdcached's journal.
- `logs/` holds LibreNMS's file logs. Most logs go to the container output instead, so `docker compose logs server` shows them.

## Publish the web UI

The template publishes the web UI on `127.0.0.1:8080`, so only the host itself can open it. To serve other machines:

1. Set `HTTP_BIND` to the host address to listen on, or `0.0.0.0` for every address.
2. Set `APP_URL` to the address people use, for example `http://librenms.example.net:8080`.
3. Run `docker compose up -d` to apply it.

The container serves plain HTTP only. To use HTTPS, run a reverse proxy that terminates TLS on the same host, forward it to `127.0.0.1:8080`, and set `APP_URL` to the `https://` address. Keep `HTTP_BIND` at `127.0.0.1` so the unencrypted port isn't reachable from the network. DashyNMS Desktop's **Sign in with LibreNMS** needs an `https` address.

## Add your own LibreNMS settings

Most LibreNMS settings live in its database: change them in the web UI under **Global Settings** in the settings menu, or with `lnms config:set`:

```sh
docker compose exec server lnms config:set mydomain example.net
```

For settings that must be in `config.php`, put a PHP file in the `config` folder of the volume. Every `*.php` file there loads after the image's own settings and can override them:

```sh
docker compose exec -T server sh -c 'cat > /data/config/local.php' <<'EOF'
<?php
$config['snmp']['community'] = ['example-community'];
EOF
docker compose restart server
```

## Run LibreNMS commands

`lnms` and the other LibreNMS tools run as the `librenms` user inside the container:

```sh
docker compose exec server lnms user:add --role=admin operator
docker compose exec server php validate.php
```
