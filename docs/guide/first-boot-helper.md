# First-boot helper

On a new installation, the first-boot helper creates the first LibreNMS administrator without the web installer. It can also create an API user with LibreNMS's `global-read` role that holds a token you choose, ready for DashyNMS apps.

It's off unless you configure it, and it only ever acts while LibreNMS has no users. On a server that already has users it logs that it skipped and changes nothing, so it's safe to leave configured.

## How it keeps secrets safe

- The password and token are read only from files, never from environment variables, so they don't appear in `docker inspect` or the container's environment.
- Neither value is written to the logs or to the container's settings file.
- LibreNMS stores the API token as a SHA-256 hash, so the database never holds the token itself.
- The helper runs while holding the same database lock as the migrations, so two full-mode containers starting together can't both create users.

## Use it with Compose

1. In `compose/full`, create a `secrets` folder with the administrator password and the API token:

   ```sh
   mkdir -p secrets
   openssl rand -base64 24 > secrets/admin-password
   openssl rand -hex 32 > secrets/dashynms-api-token
   ```

   The container runs as UID 1000, which must be able to read both files. On a Linux host, give them to that user:

   ```sh
   sudo chown 1000:1000 secrets/admin-password secrets/dashynms-api-token
   sudo chmod 0400 secrets/admin-password secrets/dashynms-api-token
   ```

2. Start the server with [`compose.bootstrap.yml`](../../compose/full/compose.bootstrap.yml) as well:

   ```sh
   docker compose -f compose.yml -f compose.bootstrap.yml up -d
   ```

3. Check the server log for the result:

   ```sh
   docker compose logs server | grep first-boot
   ```

   ```text
   dashynms: first-boot helper created the administrator admin and the global-read API user dashynms
   ```

4. Sign in to the web UI as `admin` with the password from `secrets/admin-password`, and [connect DashyNMS apps](connect-dashynms-apps.md) with the token from `secrets/dashynms-api-token`.

Once both are saved somewhere safe, such as a password manager, you can delete the `secrets` folder and start the server with `compose.yml` alone.

To use a different administrator name, set `BOOTSTRAP_ADMIN_USERNAME` in `.env`. To create only the administrator, delete `DASHYNMS_BOOTSTRAP_API_TOKEN_FILE` and both `bootstrap_api_token` entries from `compose.bootstrap.yml`.

## What it creates

| User | Role | Purpose |
| --- | --- | --- |
| `admin`, or `BOOTSTRAP_ADMIN_USERNAME` | `admin` | Your first administrator, with the password from the file. |
| `dashynms` | `global-read` | Owns the API token. It can read everything and can't change devices, settings, users or alerts, though LibreNMS lets it add event log entries and ask for a device to be rediscovered. It has a random password nobody knows, so it can't sign in to the web UI. |

## Settings

The image reads these environment variables in full mode. `compose.bootstrap.yml` sets them for you.

| Variable | What it's for |
| --- | --- |
| `DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE` | Path to a file holding the administrator password. Setting it turns the helper on. The password needs at least 8 characters, or LibreNMS's `password.min_length` if you've set one. |
| `DASHYNMS_BOOTSTRAP_ADMIN_USERNAME` | Administrator user name. Defaults to `admin`. |
| `DASHYNMS_BOOTSTRAP_API_TOKEN_FILE` | Path to a file holding the API token: 32 to 255 letters, digits, hyphens or underscores. Optional, and needs the password file too, so the server always has an administrator. |

Each file must hold a single line. A trailing line break is ignored.

If a file is missing or unreadable, a value breaks a rule, or the users can't be created, the container stops with a message that names the problem but never the value. Nothing is created unless everything is, so fix the problem and start it again.
