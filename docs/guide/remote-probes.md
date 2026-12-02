# Remote probes

A probe (`DASHYNMS_MODE=probe`) runs only the LibreNMS dispatcher and its poller workers. It polls devices near it and writes the results to the central server's MariaDB, Redis and rrdcached, so you see everything in one LibreNMS. It doesn't run the web UI, PHP-FPM or a local rrdcached, which keeps it small enough for constrained hosts at remote sites.

## How it fits together

- **MariaDB** holds the devices and their data. Every probe needs the full server's database.
- **Redis** holds the dispatcher's locks and work queues. Every node in one LibreNMS installation must share it.
- **rrdcached** on the full server receives the probes' graph data over TCP port 42217.
- **`APP_KEY`** must be identical on every node, so they can all read LibreNMS's encrypted settings.

Each probe generates its own node ID on its first start and keeps it in its `probe` volume. Never copy that volume to another host, or two probes would claim the same identity.

## Network and encryption

The templates don't encrypt MariaDB, Redis or rrdcached traffic, and rrdcached has no encryption of its own. Carry it over a private network or a VPN between sites, such as WireGuard or IPsec, and never publish these ports on the internet.

Allow these from the probes' addresses to the full server, and nothing else:

| Port | Service |
| --- | --- |
| 3306/tcp | MariaDB |
| 6379/tcp | Redis |
| 42217/tcp | rrdcached |

Keep the clocks on every host in sync with NTP, as the dispatcher compares times across nodes.

## Prepare the full server

Start the full server with [`compose.remote-probes.yml`](../../compose/full/compose.remote-probes.yml) as well. It publishes MariaDB, Redis and rrdcached on the address in `PROBE_BIND`:

1. In `compose/full/.env`, set `PROBE_BIND` to the full server's address on the private network or VPN, for example `192.0.2.10`.
2. Restart it with both files:

   ```sh
   docker compose -f compose.yml -f compose.remote-probes.yml up -d
   ```

Use both files every time you run `docker compose` for that server from now on, or the next `up -d` stops publishing the ports.

If you use [your own MariaDB and Redis](existing-database-and-redis.md), the probes connect to those instead, and `compose.remote-probes.yml` only needs to publish rrdcached.

## Start a probe

On the probe host, with a copy of the [`compose/probe`](../../compose/probe/compose.yml) folder:

1. Copy the example settings:

   ```sh
   cd compose/probe
   cp .env.example .env
   ```

2. In `.env`, set:
   - `APP_KEY`, `DB_PASSWORD` and `REDIS_PASSWORD` to the same values as the full server. If you changed `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `REDIS_PORT` or `REDIS_DB` there, match those too.
   - `DB_HOST` and `REDIS_HOST` to the full server's private address, for example `192.0.2.10`. If the full server uses [your own MariaDB and Redis](existing-database-and-redis.md), use those servers' addresses instead.
   - `RRDCACHED_SERVER` to the full server's private address and port 42217, for example `192.0.2.10:42217`.
   - `POLLER_GROUP` to the poller group this probe serves. See below.

3. Start it:

   ```sh
   docker compose up -d
   ```

The probe waits until it can reach the database and Redis and finds the LibreNMS schema, so start the full server first. When it's `healthy`, it appears in LibreNMS under **Poller → Poller** in the settings menu.

## Choose which devices a probe polls

LibreNMS shares work by poller group. Every device belongs to one group, and every dispatcher serves the groups in its `POLLER_GROUP` setting:

1. In LibreNMS, create a group for the site under **Poller → Groups** in the settings menu, and note its ID.
2. Set `POLLER_GROUP` on the site's probe to that ID and restart it.
3. Move the site's devices into the group, from each device's **Edit** page or when you add them.

A probe can serve several groups: list their IDs separated by commas, such as `POLLER_GROUP=2,3`. The default group is `0`, which the full server also serves.

## Probe settings

| Setting | Default | What it's for |
| --- | --- | --- |
| `APP_KEY` | none | Must match the full server. |
| `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD` | none, `3306`, `librenms`, `librenms`, none | The central database. |
| `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`, `REDIS_PASSWORD` | none, `6379`, `0`, none | The central Redis. |
| `RRDCACHED_SERVER` | none | The central rrdcached, as `host:port`. |
| `POLLER_GROUP` | `0` | Poller groups this probe serves. |
| `POLLER_WORKERS` | LibreNMS default | Poller worker processes. See [Sizing and tuning](sizing-and-tuning.md). |
| `TZ` | `UTC` | Time zone. |
