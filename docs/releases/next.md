## New

- **Container image:** one Alpine image runs either a full LibreNMS server (`DASHYNMS_MODE=full`) or a remote probe (`DASHYNMS_MODE=probe`), built from LibreNMS 26.11.0 and running as an unprivileged user (#6).
- **Compose templates:** `compose/full` starts LibreNMS with MariaDB and Redis, or with your own servers, and `compose/probe` starts a probe that polls for a central server (#7).
- **First-boot helper:** on a new full server, `compose.bootstrap.yml` creates the first administrator and, optionally, a `dashynms` API user with LibreNMS's `global-read` role holding a token you choose, both read from secret files and never logged. It does nothing once LibreNMS has users (#10).
- **Guide:** a guide to deployment, remote probes, existing MariaDB and Redis, sizing, backups, upgrades and troubleshooting, published on the [wiki](https://github.com/DashyNMS/server/wiki) (#11).
- **Pinned upstream source:** each build uses the LibreNMS release tag and commit recorded in `sources/librenms.json` and stops if they no longer match (#5).

## Changed

- **Release names:** GitHub Releases are named after the LibreNMS version they contain, such as `26.11.0` (#21).

## Fixed

- **Probe node ID:** the probe template now passes `NODE_ID` from `.env`, so a poller moved to it keeps its node ID, group and settings (#19).
