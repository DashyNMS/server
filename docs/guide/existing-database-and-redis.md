# Existing MariaDB and Redis

The full-server template can run its own MariaDB and Redis, or use servers you already have. Choose separately for each.

## Switch off the bundled services

In `compose/full/.env`, remove `db`, `redis` or both from `COMPOSE_PROFILES`, then point the matching settings at your servers. For example, to use your own for both:

```sh
COMPOSE_PROFILES=
DB_HOST=db.example.net
DB_PORT=3306
DB_DATABASE=librenms
DB_USERNAME=librenms
DB_PASSWORD=your-database-password
REDIS_HOST=redis.example.net
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=your-redis-password
```

Then start the server with `docker compose up -d`. It waits until both answer before it starts, and logs what it's waiting for.

## MariaDB

LibreNMS needs a MariaDB or MySQL server version that the LibreNMS release supports. Configure the server with:

```ini
[mysqld]
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
innodb_file_per_table = 1
lower_case_table_names = 0
```

Then create the database and a user for LibreNMS. Replace the address with the one the DashyNMS container connects from:

```sql
CREATE DATABASE librenms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'librenms'@'198.51.100.20' IDENTIFIED BY 'your-database-password';
GRANT ALL PRIVILEGES ON librenms.* TO 'librenms'@'198.51.100.20';
```

The server creates and migrates the tables on its first start. Give each LibreNMS installation its own database.

[Remote probes](remote-probes.md) connect to the same database, so allow their addresses too.

## Redis

LibreNMS keeps its cache, web sessions and the dispatcher's locks and queues in Redis. Nothing there needs to survive a restart, but keys must never be evicted while LibreNMS is using them:

- Set `maxmemory-policy noeviction`.
- Turning persistence off (`save ""` and `appendonly no`) is fine and saves disk writes.
- Every node in one LibreNMS installation, including every probe, must use the same Redis server and `REDIS_DB`.
- If other applications share the Redis server, give LibreNMS its own `REDIS_DB` number.

Leave `REDIS_PASSWORD` blank only for a Redis server without authentication, and only on a trusted network.

## Remote probes with your own servers

With your own MariaDB and Redis, the probes connect straight to them. They still need the full server's rrdcached: start the full server with `compose.remote-probes.yml`, which publishes rrdcached on `PROBE_BIND`. Because the bundled `db` and `redis` services aren't running, only rrdcached is published.
