<p align="center">
  <img src="https://dashynms.pckp.net/assets/img/favicon.svg" alt="" width="96" height="96">
</p>

<h1 align="center">DashyNMS Server</h1>

<p align="center">
  <strong>Simply deploy LibreNMS in your environment.</strong><br>
  Low-overhead container images for full servers and remote probes, kept in step with official LibreNMS releases.
</p>

<p align="center">
  <a href="https://dashynms.pckp.net/">Website</a> ·
  <a href="https://github.com/DashyNMS/server/releases">Releases</a> ·
  <a href="https://github.com/DashyNMS/server/issues">Issues</a> ·
  <a href="https://github.com/DashyNMS/server/milestones">Roadmap</a>
</p>

---

DashyNMS Server packages [LibreNMS](https://www.librenms.org/) for fast, low-overhead deployment, designed to pair cleanly with [DashyNMS desktop](https://github.com/DashyNMS/desktop), [DashyNMS Mobile](https://github.com/DashyNMS/mobile) and [DashyNMS MCP](https://github.com/DashyNMS/mcp).

Images are published for `linux/amd64` and `linux/arm64` at `ghcr.io/dashynms/server` and `docker.io/dashynms/server`, tagged with the LibreNMS version they contain. The [guide](https://github.com/DashyNMS/server/wiki) covers deployment, remote probes, backups, upgrades and troubleshooting.

## What you get

- One image for two jobs. Set `DASHYNMS_MODE=full` for the LibreNMS web UI, API, dispatcher, scheduler and a local rrdcached. Set `DASHYNMS_MODE=probe` for a remote poller that runs only the dispatcher.
- An image built from the exact LibreNMS release commit recorded in [`sources/librenms.json`](sources/librenms.json), on a digest-pinned Alpine base.
- Every process runs as the unprivileged `librenms` user (UID 1000). The container needs only `NET_RAW`, for `fping`.
- A start-up that waits for MariaDB and Redis, applies database migrations one container at a time, and never runs a recursive `chown` over your RRD files.
- A healthcheck that matches the mode. A full server must answer web requests through PHP-FPM and show a recent dispatcher heartbeat. A probe must show a recent heartbeat and reach the database and Redis.
- Compose templates for a full server, with bundled or existing MariaDB and Redis, and for a probe.
- An optional first-boot helper that creates the first administrator and an API token for DashyNMS apps on a `global-read` user from secret files.

## Run a full server

```sh
cd compose/full
cp .env.example .env    # set APP_KEY, DB_PASSWORD and REDIS_PASSWORD
docker compose up -d
```

Open <http://localhost:8080> and create the first administrator account, or let the [first-boot helper](docs/guide/first-boot-helper.md) create it. The web UI listens only on `127.0.0.1:8080` until you change `HTTP_BIND` and `HTTP_PORT`. To serve other machines, also set `APP_URL` to the address they use.

To use an existing MariaDB or Redis, see [Existing MariaDB and Redis](docs/guide/existing-database-and-redis.md).

## Add a remote probe

Start the full server with `compose.remote-probes.yml` as well. It publishes MariaDB, Redis and rrdcached on the private address in `PROBE_BIND`:

```sh
docker compose -f compose.yml -f compose.remote-probes.yml up -d
```

Then, on the probe host:

```sh
cd compose/probe
cp .env.example .env    # copy APP_KEY and the passwords from the full server
docker compose up -d
```

These services do not encrypt their traffic. Keep them on a private network or VPN. [Remote probes](docs/guide/remote-probes.md) explains poller groups and the ports to allow.

A native Linux installer is planned. Track it on the [roadmap](https://github.com/DashyNMS/server/milestones).

## Development

See [the developer guide](docs/DEVELOPMENT.md) for local security checks, workflows and release conventions, and [Repository standards](docs/REPOSITORY-STANDARDS.md) for shared policy and security gates.

## Help and feedback

- Bugs or deployment requests: [open an issue](https://github.com/DashyNMS/server/issues) using synthetic network data.
- Security problems: report privately using [SECURITY.md](SECURITY.md).

---

<sub>DashyNMS is not affiliated with LibreNMS.<br>
Original container definitions, scripts, tests and documentation use the MIT licence: see [LICENSE](LICENSE). Upstream LibreNMS components retain their GPL-3.0-or-later terms and notices: see [NOTICES.md](NOTICES.md).</sub>

## Contributing and accessibility

See [CONTRIBUTING.md](CONTRIBUTING.md) for reports, proposed changes and validation, [ACCESSIBILITY.md](ACCESSIBILITY.md) for barriers and supported environments, and [the code of conduct](CODE_OF_CONDUCT.md) for community participation. Report vulnerabilities privately under [SECURITY.md](SECURITY.md).
