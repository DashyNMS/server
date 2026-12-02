# Troubleshooting

Start with the container's state and its log. Every message from the DashyNMS start-up begins with `dashynms:`:

```sh
docker compose ps
docker compose logs server | grep dashynms:
```

On a probe host, use `probe` instead of `server`.

## The container stops straight away

The start-up checks the settings before anything else and stops with one line that names the problem:

| Message | Fix |
| --- | --- |
| `DASHYNMS_MODE is not set` | Use the Compose templates, which set it, or set `DASHYNMS_MODE` to `full` or `probe`. |
| `... is required in full mode` or `... in probe mode` | Fill in that setting in `.env`. |
| `set APP_KEY or APP_KEY_FILE, not both` | Each secret can come from a variable or a file, not both. Remove one. |
| `/data must be writable by UID 1000` | The volume or host folder mounted at `/data` belongs to another user. For a host folder, run `chown 1000:1000` on it. The container never changes ownership itself. |
| `first-boot helper: ...` | See the [first-boot helper](first-boot-helper.md). The message names the problem; fix it and start again. |

## The server is waiting for the database or Redis

`waiting: database db:3306 is not ready` or `waiting: Redis redis:6379 is not ready` repeats until the server can connect. After five minutes it stops, and Compose starts it again.

- With the bundled services, check `docker compose ps` shows `db` and `redis` as `healthy`, and that `COMPOSE_PROFILES` still includes them.
- With [your own servers](existing-database-and-redis.md), check the address, port, user name and password, and that their firewalls allow the Docker host.
- The number in brackets is the database's error code. `1045` means a wrong user name or password, and `2002` means nothing answered at that address.

## A probe is waiting for the schema

`database is reachable but the LibreNMS schema is missing` means the probe reached a database that the full server hasn't set up. Start the full server first, and check the probe's `DB_HOST` and `DB_DATABASE` point at the same database.

## The container stays unhealthy

`docker inspect` shows why the last health checks failed:

```sh
docker inspect --format '{{range .State.Health.Log}}{{.Output}}{{end}}' "$(docker compose ps -q server)"
```

| Output | Meaning |
| --- | --- |
| `services have not started yet` | Start-up hasn't finished. Large migrations can take several minutes. |
| `... is not running` | A service keeps stopping. Its errors are in `docker compose logs server`. |
| `dispatcher heartbeat is ...s old` | The dispatcher has stalled, often because it can't reach Redis or the database. |
| `web server did not answer through PHP-FPM` | Nginx or PHP-FPM is failing. Check the log for PHP errors. |

## Graphs are empty on a probe's devices

The probe can't reach the full server's rrdcached. Check `RRDCACHED_SERVER` on the probe, that the full server was started with `compose.remote-probes.yml`, and that port 42217 is open between them. See [Remote probes](remote-probes.md).

## Run LibreNMS validation

LibreNMS's own checks cover the database, PHP, polling and RRD settings:

```sh
docker compose exec server php validate.php
```

Polling checks fail for the first few minutes after a new installation, until the dispatcher has reported in.

## Ask for help

[Open an issue](https://github.com/DashyNMS/server/issues) with the image version, the mode and the `dashynms:` lines from the log. Replace real hostnames, addresses and passwords with placeholders first. Report security problems privately, as [SECURITY.md](../../SECURITY.md) explains.
