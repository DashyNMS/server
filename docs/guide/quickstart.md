# Quickstart

This starts a full LibreNMS server on one host, with MariaDB and Redis in their own containers beside it.

## What you need

- Docker Engine with the Compose plugin, on a 64-bit Intel, AMD or ARM Linux host. Docker Desktop works for trying it out.
- A copy of the [`compose/full`](../../compose/full/compose.yml) folder from this repository.
- `openssl`, to generate the keys and passwords.

## Start the server

1. Copy the example settings:

   ```sh
   cd compose/full
   cp .env.example .env
   ```

2. Fill in the three blanks in `.env`. Generate each value and paste it in:

   ```sh
   echo "APP_KEY=base64:$(openssl rand -base64 32)"
   echo "DB_PASSWORD=$(openssl rand -hex 24)"
   echo "REDIS_PASSWORD=$(openssl rand -hex 24)"
   ```

   Keep `.env` private and keep a copy of it somewhere safe. LibreNMS encrypts some stored settings with `APP_KEY`, so you need the same value to restore a backup.

3. Start everything:

   ```sh
   docker compose up -d
   ```

4. Wait until the server reports `healthy`. The first start applies the LibreNMS database migrations and can take a few minutes:

   ```sh
   docker compose ps
   ```

5. Open <http://localhost:8080> and create the first administrator account.

To create the administrator without the web installer, and a `global-read` API token for DashyNMS apps at the same time, use the [first-boot helper](first-boot-helper.md) on the first start instead.

## Next steps

- The web UI listens only on `127.0.0.1:8080`. To reach it from other machines, see [Publish the web UI](full-server.md#publish-the-web-ui).
- [Connect DashyNMS apps](connect-dashynms-apps.md) to the server.
- Add devices in LibreNMS under **Devices → Add Device**.
- Set up [backups](backups.md) before you rely on the server.
