# Sizing and tuning

How much a LibreNMS server needs depends on how many devices and ports it polls and which modules are on, so there are no fixed numbers here. Start with the defaults, measure, and adjust the settings below.

## Measure first

- `docker stats` shows each container's memory and CPU use.
- In LibreNMS, **Poller → Poller** in the settings menu shows each node's workers and how long its last polling run took. Polling runs every five minutes, so a run that takes close to five minutes means that node needs more workers or another probe.
- `docker compose exec server php validate.php` warns about polling that's falling behind.

## Memory and web requests

| Setting | Default | Effect |
| --- | --- | --- |
| `PHP_FPM_MAX_CHILDREN` | `8` | Most web and API requests handled at once. Workers start on demand and stop when idle, but each can use up to 512 MB, so this caps the web UI's worst-case memory. Raise it if busy dashboards or many API clients queue; lower it on small hosts. |
| `DB_BUFFER_POOL_SIZE` | `256M` | The bundled MariaDB's InnoDB buffer pool. Usually its largest use of memory. Raise it as the database grows, while leaving room for everything else on the host. |
| `REDIS_MAXMEMORY` | `128mb` | The bundled Redis's limit. LibreNMS keeps little there, but Redis refuses writes once it's full, so raise it if the logs show Redis out-of-memory errors. |

## Poller workers

Each LibreNMS node runs poller workers that poll devices in parallel.

- On a probe, set `POLLER_WORKERS` in `.env`. Leave it blank for the LibreNMS default.
- On the full server, set the worker counts in LibreNMS under **Poller → Settings** in the settings menu, in the **Dispatcher Service** section.

More workers poll more devices in each five-minute run, at the cost of more CPU and memory and more load on the database. Add workers in small steps, and check the polling time and the database host after each change.

## RRD writes

The full server's local rrdcached batches graph updates, so RRD files are written in bulk rather than on every poll. Keep `RRDCACHED_ENABLE=true` unless you have a reason not to; writing directly makes far more small disk writes. Put the `librenms` volume on storage that copes well with many small files.

## When to add a probe

Add a [remote probe](remote-probes.md) when:

- devices are at another site, so polling them across a WAN is slow or unreliable, or
- the full server is busy enough that more workers make no difference.

Probes don't run the web UI, so they need far less memory than a full server.
