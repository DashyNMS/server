# Backups

To rebuild a LibreNMS server you need three things. Back up all of them, and keep them apart from the server.

| What | Where | Why |
| --- | --- | --- |
| Settings | `compose/full/.env` | Holds `APP_KEY`, which LibreNMS encrypts stored secrets with. A database backup without it is only partly readable. |
| Database | MariaDB | Devices, settings, users, alerts and history. |
| Data volume | the `librenms` volume | RRD files behind every graph, the node identity and your own settings files. |

Probes keep nothing that can't be recreated. Their settings live in their own `.env` files.

These commands run from `compose/full`, with the bundled MariaDB. If you use your own, back it up the way you normally would.

## Back up the database

`mariadb-dump` takes a consistent copy while LibreNMS keeps running. Compress it only if the dump succeeded, so a failure can't leave an incomplete backup that looks fine:

```sh
docker compose exec -T db sh -c 'mariadb-dump -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" --single-transaction "$MARIADB_DATABASE"' > librenms-db.sql && gzip librenms-db.sql
```

## Back up the data volume

rrdcached holds recent graph updates in memory and writes them out when it stops, so stop the server first for a consistent copy, then archive the volume with the server image itself:

```sh
docker compose stop server
docker compose run --rm --no-deps -T --entrypoint tar server -czf - -C /data . > librenms-data.tar.gz
docker compose start server
```

Polling pauses while the server is stopped, so graphs show a short gap.

## Restore

1. On the new host, put back `compose/full/.env` and start the database alone:

   ```sh
   docker compose up -d db
   ```

2. Decompress the database backup, then load it only if that worked:

   ```sh
   gunzip -k librenms-db.sql.gz && docker compose exec -T db sh -c 'mariadb -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE"' < librenms-db.sql
   ```

   If either command reports an error, stop: don't start the server on a partly restored database. Fix the problem or use another backup, and restore again from step 1 with empty volumes.

3. Restore the data volume:

   ```sh
   docker compose run --rm --no-deps -T --entrypoint tar server -xzf - -C /data < librenms-data.tar.gz
   ```

4. Start everything:

   ```sh
   docker compose up -d
   ```

Restore with the same image version as the backup, or a newer one. On a newer version, the server applies any new database migrations as it starts.
