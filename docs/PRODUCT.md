# Product

## Users

- **Primary:** Network engineers and sysadmins deploying [LibreNMS](https://www.librenms.org/) in production or distributed remote sites alongside DashyNMS Desktop, Mobile and MCP.
- **Secondary:** Homelab and self-hosted operators wanting a low-overhead LibreNMS deployment with minimal operational ceremony.

## Product Purpose

DashyNMS Server packages LibreNMS for straightforward, low-overhead deployment across full servers and remote polling probes. It ships a single, digest-pinned Alpine container image kept automatically in step with official LibreNMS releases, paired with streamlined Compose templates and a secondary native Linux installer.

## Operating Modes

One unified image serves both deployment roles via `DASHYNMS_MODE`:

- **Full server (`DASHYNMS_MODE=full`):** Runs Nginx, tuned PHP-FPM, the LibreNMS dispatcher (`librenms-service.py`) and optional `rrdcached` in a single container. Connects to external MariaDB and Redis, gates startup on backend readiness, and runs leader-safe database migrations before serving traffic.
- **Probe (`DASHYNMS_MODE=probe`):** Runs only the LibreNMS dispatcher and poller workers for distributed polling, with Nginx and PHP-FPM stopped to minimise RAM on remote or constrained hosts. Connects to a central database, Redis and `rrdcached`.

## Architecture Decisions

- **Base OS:** Alpine Linux, pinned by image digest, built multi-stage from the exact LibreNMS commit pinned in `sources/librenms.json` with production Composer dependencies (`--no-dev --optimize-autoloader`).
- **Unified image:** Single image artifact for `full` and `probe` modes across `linux/amd64` and `linux/arm64`.
- **External state services:** MariaDB and Redis run outside the container. Streamlined Compose templates provide tuned official MariaDB (`utf8mb4`, `innodb-file-per-table=1`, `lower-case-table-names=0`) and Alpine Redis defaults, while `DB_*` and `REDIS_*` variables let operators connect bring-your-own instances.
- **Fast, predictable runtime:** Startup checks sentinel ownership on top-level volume paths rather than recursively re-owning RRD trees. Processes run as a non-root user with narrow capabilities (`CAP_NET_RAW` for `fping`). A mode-aware healthcheck verifies web + dispatcher liveness in `full` mode and dispatcher + backend reachability in `probe` mode.
- **DashyNMS readiness:** Opt-in first-boot bootstrap (configured via mounted secret files, never logged) can provision an initial admin account or read-only API token for DashyNMS clients.
- **Native installer (secondary):** Modular, idempotent Linux shell installer (`install/install.sh`) supporting `--mode full` and `--mode probe` on Ubuntu LTS and Debian, using the same pinned upstream release, systemd units and `validate.php` verification.

## Release Contract

- **Automated upstream cadence:** A scheduled workflow checks official stable `librenms/librenms` releases daily (plus manual dispatch), pins the release tag and commit SHA, runs security checks, smoke tests for both modes and image vulnerability scans, then publishes multi-arch images with SPDX SBOM and build provenance attestations.
- **Dual registries:** Published to GHCR (`ghcr.io/dashynms/server`) and Docker Hub.
- **Immutable versions:** Upstream releases publish under matching immutable tags (for example `26.11.0`). DashyNMS-only packaging fixes between LibreNMS releases publish as `<version>-server.<N>` without overwriting existing tags.

## Scope Boundaries

- **In scope:** Container packaging, entrypoints, mode-aware healthchecks, Compose templates, upstream release automation, opt-in first-boot bootstrap and the native Linux install script.
- **Out of scope:** Modifying LibreNMS application features, bundling MariaDB or Redis inside the application container, shipping custom discovery/polling code, or providing a managed hosted service.
- **Reference pointers:** Consult `docs/DEVELOPMENT.md` for local checks, workflows and commit scopes; `docs/REPOSITORY-STANDARDS.md` for shared DashyNMS policy and security gates; `SECURITY.md` for private vulnerability reporting; `NOTICES.md` for licence provenance.

## Brand and Governance

- **Name and tagline:** DashyNMS Server — *"Simply deploy LibreNMS in your environment."*
- **Affiliation:** DashyNMS is an independent project and is not affiliated with LibreNMS. LibreNMS is a trademark of its respective owners.
- **Voice and hygiene:** British English (`en-GB`), sentence-case headings, direct operational copy. Synthetic identifiers only (`example.net`, RFC 5737 / RFC 3849 address ranges) across docs, templates, issues and tests.
- **Licensing:** Original Dockerfiles, scripts, templates, tests and documentation are MIT-licensed (`LICENSE`). Redistributed LibreNMS components retain upstream `GPL-3.0-or-later` terms and notices (`NOTICES.md`).

## Evidence on Hand

- Repository standards and policy checks: `docs/REPOSITORY-STANDARDS.md`, `docs/DEVELOPMENT.md`, `scripts/repository_policy.py`.
- Security and accessibility commitments: `SECURITY.md`, `ACCESSIBILITY.md`.
- **Absences to keep factual:** No published production benchmarks, memory measurements, user counts or formal WCAG conformance audits exist yet; record measured numbers only after Phase 1 benchmarks run.
