## New

- **Container image:** one Alpine image runs either a full LibreNMS server (`DASHYNMS_MODE=full`) or a remote probe (`DASHYNMS_MODE=probe`), built from LibreNMS 26.11.0 and running as an unprivileged user (#6).
- **Compose templates:** `compose/full` starts LibreNMS with MariaDB and Redis, or with your own servers, and `compose/probe` starts a probe that polls for a central server (#7).
- **Pinned upstream source:** each build uses the LibreNMS release tag and commit recorded in `sources/librenms.json` and stops if they no longer match (#5).

## Changed

## Fixed

- **Probe node ID:** the probe template now passes `NODE_ID` from `.env`, so a poller moved to it keeps its node ID, group and settings (#19).
