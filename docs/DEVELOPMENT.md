# Developing DashyNMS Server

Use Python 3.12 or newer, Git and Docker (with Buildx) for local development and validation.

## Security checks

Install scanner tools in a virtual environment:

```sh
python -m pip install -r requirements-security.txt
python -m unittest discover -s scripts/tests -v
python scripts/repository_policy.py
python scripts/security_check.py
```

This tests the repository policy helpers, validates workflow permissions, action SHA pins and shared standards parity, audits tracked `requirements*.txt` files with `pip-audit`, runs Bandit on `scripts/` and `tools/` at medium/high severity, and scans tracked files with `detect-secrets`. Reports are written to git-ignored `artifacts/security/`.

CodeQL analyses Python and GitHub Actions on pull requests, pushes to `main` and weekly on Mondays.

Dependabot checks pinned requirements, workflow action SHAs, the Dockerfile base images and the bundled MariaDB and Redis images weekly. Keep write permissions scoped to publishing jobs, disable saved checkout credentials (`persist-credentials: false`) unless an explicit push exception is recorded in `.github/repository-config.json`, and keep workflow PR approval permissions disabled. Report vulnerabilities privately under [SECURITY.md](../SECURITY.md).

## Container image

The [`Dockerfile`](../Dockerfile) builds one image for both modes. Its files live in `docker/rootfs/`:

- `usr/local/bin/dashynms-entrypoint` checks the settings, writes `/run/dashynms/.env`, waits for MariaDB and Redis, runs migrations in full mode, then starts `s6-svscan` with the services for the mode.
- `usr/local/bin/healthcheck` is the mode-aware healthcheck.
- `etc/dashynms/services/` holds the s6 run scripts for Nginx, PHP-FPM, the dispatcher, the scheduler and rrdcached.
- `usr/local/lib/dashynms/config.php` is the LibreNMS `config.php`. It reads the generated `.env` and then includes any PHP files in `/data/config`.
- `usr/local/lib/dashynms/bootstrap.php` is the opt-in first-boot helper. `migrate.php` runs it while holding the migration lock, only when `DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE` is set and LibreNMS has no users. `compose/full/compose.bootstrap.yml` configures it from secret files.

Build the image and run the Compose smoke test:

```sh
docker build --tag dashynms-server:dev .
tests/smoke/compose-smoke.sh dashynms-server:dev
```

The smoke test renders every Compose template, starts the full stack with the first-boot helper, waits for a healthy server, runs LibreNMS validation, checks the helper's read-only API token and that a restart leaves the users alone, then starts a probe on the same network and waits for it to become healthy. Set `KEEP_STACK=1` to leave the containers running afterwards.

Lint the Dockerfile and shell scripts, then scan the image:

```sh
tests/lint.sh
tests/scan-image.sh dashynms-server:dev
```

`tests/lint.sh` runs Hadolint on the `Dockerfile` and ShellCheck on every tracked shell script. `.hadolint.yaml` records the rules the image deliberately skips; put a `# hadolint ignore=` comment with its reason above any other exception. `tests/scan-image.sh` writes an SPDX SBOM to `artifacts/scan/sbom.spdx.json`, lists every known vulnerability and fails on HIGH or CRITICAL vulnerabilities that have a fix. Both run their tools from digest-pinned images.

### Updating pinned inputs

- **LibreNMS release:** the LibreNMS release workflow opens this pull request itself. By hand, update `tag`, `commit` and `published_at` in `sources/librenms.json`, taking the commit from `gh api repos/librenms/librenms/commits/<tag> --jq .sha`, then run `python scripts/librenms_source.py` and the unit tests. `tools/security_filters.py` tells the secret scan that the pinned commit is a public hash.
- **Base images:** Dependabot proposes new tags and digests for the `FROM` lines in the `Dockerfile` and the MariaDB and Redis images in `compose/full/compose.yml`. Always include the tag and its `@sha256:` digest, and keep `FROM` lines literal because Dependabot does not follow build arguments.
- **Lint and scan tools:** update the image constants at the top of `tests/lint.sh` and `tests/scan-image.sh`. Take the digest from `docker buildx imagetools inspect <image>:<tag>`.
- **Dispatcher Python packages:** pin the version in `docker/requirements-dispatcher.txt` and put the wheel's SHA-256 from PyPI in `docker/dispatcher-wheels.sha256`. The build stops if a downloaded wheel does not match.

## Workflows and protection

| Workflow | When |
| --- | --- |
| **CI** (`ci.yml`) | Every pull request; `CI result` is the required check before merging. It runs the security workflow, lints the Dockerfile and shell scripts, and builds, smoke-tests and scans the image natively on amd64 and arm64. Each architecture's SBOM is kept as an artifact for 14 days |
| **Security** (`security.yml`) | Called by CI, on `main`, weekly on Mondays and by manual dispatch |
| **CodeQL** (`codeql.yml`) | Pull requests, `main` and weekly on Mondays |
| **Issue metadata** (`issue-metadata.yml`) | Newly opened or reclassified issues and manual checks |
| **Link dependency issue** (`link-dependency-issue.yml`) | Links Dependabot PRs to the configured `DEPENDENCY_MAINTENANCE_ISSUE` |
| **LibreNMS release** (`librenms-release.yml`) | Daily, by manual dispatch and when a change to `sources/librenms.json` reaches `main`. Opens a pull request pinning a newer stable LibreNMS release and merges it once CI passes. When `main` pins a release with no GitHub Release here, publishes `<version>` and `latest` and creates release `v<version>`, titled `<version>` |
| **Edge build** (`edge-build.yml`) | Every push to `main`, or by manual dispatch. Moves the `edge` tag to `main` |
| **Release build** (`release-build.yml`) | Manual dispatch from `main` for a DashyNMS-only release of the pinned, already-published LibreNMS release: `<version>-server.<N>`, which also moves `latest` |
| **Publish image** (`image.yml`) | Called by the three publishing workflows after the security workflow passes |
| **Wiki** (`wiki.yml`) | Pull requests that change `docs/guide` check its links; pushes to `main` copy it to the wiki |

### Publishing

Images go to `ghcr.io/dashynms/server` and `docker.io/dashynms/server`. `image.yml` builds each architecture natively, runs the Compose smoke test and the image scan, then pushes the tested image by digest. It joins both architectures under one manifest with every requested tag, and attests build provenance and each architecture's SPDX SBOM on both registries. Check them with `gh attestation verify oci://ghcr.io/dashynms/server:<tag> --owner DashyNMS`.

Version tags and `v<version>` releases are immutable: the workflows stop rather than replace one. If a publication fails after its version tag was pushed, review it by hand instead of re-running. `latest` follows the newest production release and `edge` follows `main`.

`tools/upstream_release.py` plans this work: `plan` compares the pin with LibreNMS and this repository's releases, `pin <version>` writes a newer release to the lock file, and `fix <version>` checks a DashyNMS-only version. `tools/release_notes.py` checks `docs/releases/next.md` in CI and writes each GitHub Release's notes from it. After a release, move its lines into `docs/releases/<version>.md` and clear `next.md` in a `docs(release)` pull request.

Publishing needs these repository settings:

- **Secrets** `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`: a Docker Hub account and an access token with read and write access to `dashynms/server`. GHCR uses the workflow's own token.
- **Variable** `RELEASE_APP_CLIENT_ID` and **secret** `RELEASE_APP_PRIVATE_KEY`: a GitHub App installed on this repository with read and write access to contents and pull requests. It opens pin updates, because pull requests opened with the workflow's token don't run CI.
- **Allow auto-merge**, so pin updates merge once `CI result` passes.

Branch protection on `main` requires pull requests, a passing `CI result` check and disallows force-pushes and deletions. The `CodeQL security findings` ruleset blocks new high/critical CodeQL alerts on `main`.

## Guides and wiki

The guides live in [`docs/guide`](guide/README.md), so they are reviewed in the same pull request as the behaviour they describe. Update them when a change alters what operators configure or see. Use inline Markdown links and fenced code blocks; the shared wiki converter does not support reference-style links or indented code blocks. Every page needs a unique `# Title` and a link from `docs/guide/README.md`.

The **Wiki** workflow copies them to the [repository wiki](https://github.com/DashyNMS/server/wiki) whenever they change on `main`. `scripts/Publish-WikiGuide.py` is a shared helper from DashyNMS/.github: it names each page after its title, turns `README.md` into Home, rewrites links between guides as wiki links and other repository links as GitHub links, and builds the sidebar from `README.md`. Pull requests that touch the guides run the same conversion as a link check. The wiki is generated, so edits made there are replaced the next time it's published.

To preview the pages locally:

```sh
python scripts/Publish-WikiGuide.py docs/guide artifacts/wiki --repository DashyNMS/server
```

## Release notes

`docs/releases/next.md` tracks operator-visible changes for the next release.

- **In the pull request that makes the change:** if it alters what operators see (container modes, environment variables, image behaviour, installation steps or defaults), add or update its line under `## Breaking`, `## New`, `## Changed` or `## Fixed`: `- **What it's about:** what's different now, in plain words (#NN).`
- `ci`, `test`, `docs`, `chore` and routine dependency updates do not need a line unless they change operator-visible behaviour.
- A breaking change explains what operators need to update.

## Commits, pull requests and issues

Dependabot uses `build(deps): ...` for every ecosystem. Authenticated Dependabot may use generated capitalisation and exceed 72 characters.

Use `type(scope): what changes, as the user would notice it`, with a lower-case description, no final full stop and a complete subject under 72 characters. Types are `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore` and `revert`. Scopes are `docker`, `probe`, `server`, `install`, `release`, `docs`, `security`, `deps` and `repo`. Separate two scopes with a comma, or omit the scope when there is no single area. Document a new scope here in the same PR.

Work on a branch into `main`, with one issue per PR, then squash-merge. Issue titles describe the result the fixing PR delivers; epics end with `(epic)`. Keep issue numbers out of titles. Begin a PR body with `Closes #NN` when resolving an issue (or `Refs #NN` for partial work), followed by behaviour and validation. Mark breaking changes with `!` and explain migration steps. Commits, PRs and release notes carry no AI attribution or `Co-Authored-By` lines.

## Repository standards

See [Repository standards](REPOSITORY-STANDARDS.md) for security gates, shared policy ownership, community files and the procedure for updating copied helpers.
