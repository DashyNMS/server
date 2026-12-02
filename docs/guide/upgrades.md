# Upgrades

A new image is published for every stable LibreNMS release, tagged with its version, such as `26.11.0`. Fixes to the DashyNMS packaging between LibreNMS releases are published as `<version>-server.<N>`, such as `26.11.0-server.1`. Published version tags never change.

| Tag | Follows |
| --- | --- |
| `26.11.0`, `26.11.0-server.1` | One exact build. Use these in production. |
| `latest` | The newest release. |
| `edge` | The newest change to this repository's `main` branch. For testing only. |

Release notes are on the [releases page](https://github.com/DashyNMS/server/releases).

## Upgrade a full server

1. Read the release notes for every version you're skipping.
2. [Back up](backups.md) the database and the data volume.
3. In `compose/full/.env`, set `DASHYNMS_VERSION` to the new tag.
4. Pull the new image and recreate the container:

   ```sh
   docker compose pull
   docker compose up -d
   ```

   If you start the server with extra Compose files, such as `compose.remote-probes.yml`, include them here too.

5. Wait for the server to be `healthy`. It applies any new LibreNMS database migrations first, so this can take a few minutes after a large release:

   ```sh
   docker compose ps
   docker compose logs -f server
   ```

The bundled MariaDB upgrades its own system tables when its image changes, and Dependabot keeps the pinned MariaDB and Redis images in the templates current. Updating your copy of the templates picks those up.

## Upgrade probes

Upgrade the full server first, then every probe to the same version. A probe on an older version than the database can fail on tables that changed. On each probe host, set `DASHYNMS_VERSION` in `compose/probe/.env` and run the same `docker compose pull` and `docker compose up -d`.

## Go back to an earlier version

LibreNMS doesn't undo its database migrations, so an older image may not work with an upgraded database. To go back, restore the backup you took before upgrading, and set `DASHYNMS_VERSION` to the version that made it.
