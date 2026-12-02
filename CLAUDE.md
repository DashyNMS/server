# DashyNMS Server

Low-overhead deployment tooling for LibreNMS: an official-release-triggered Docker image supporting both lightweight probe mode and full server mode, plus a native install script. Keep `README.md` focused on what operators receive and how to deploy it.

- Read [docs/PRODUCT.md](docs/PRODUCT.md) for product scope, operating modes (`full` vs `probe`), architecture decisions and the release contract.
- Pin upstream LibreNMS releases to exact tags and commits. Never execute unverified remote code at build time without pinned revisions and integrity checks.
- Design container images for minimal runtime overhead, explicit mode selection (`probe` vs `full`), clean health checks, predictable volume permissions and least-privilege execution.
- Original deployment scripts, Dockerfiles, workflows, tests and documentation are MIT-licensed. Redistributed LibreNMS components retain their upstream GPL-3.0-or-later terms and notices under [NOTICES.md](NOTICES.md).

## Repository conventions

- Before changing build, test or publication workflows, read [the developer guide](docs/DEVELOPMENT.md). Before changing release notes, read its [Release notes](docs/DEVELOPMENT.md#release-notes) section.
- Before changing shared conventions or security checks, read [Repository standards](docs/REPOSITORY-STANDARDS.md); update the canonical source and every affected consumer.
- Create or find an issue describing the bug or intended change before opening any PR, including dependency, documentation and CI changes. Every PR must reference its issue.
- When filing an issue, set its organisation type, relevant labels and milestone. Follow [issue categorisation](https://github.com/DashyNMS/.github/blob/main/docs/REPOSITORY-STANDARDS.md#issue-categorisation) for milestone choices and API verification.
- Work on a branch; use one issue per PR into `main`, then squash-merge. The PR title becomes the commit subject on `main`.
- PR titles, branch commits and issue titles use `type(scope): what changes, as the user would notice it`. Read [Commits, pull requests and issues](docs/DEVELOPMENT.md#commits-pull-requests-and-issues) for this repository's types, scopes and examples.
- Start the description in lower case, omit the final full stop and aim for a complete subject under 72 characters. Separate two scopes with a comma; omit the scope when there is no single area. Document a new scope in the developer guide in the same PR.
- Word issue titles as the result the fixing PR delivers. Epics end with `(epic)`. Keep issue numbers out of titles; start the PR body with `Closes #NN` when resolving an issue, then explain what changes and how it was checked.
- Mark breaking changes with `!` and explain the migration and version implications for affected consumers.
- Dependabot uses `build(deps): ...` for every ecosystem. Authenticated Dependabot may use generated capitalisation and exceed 72 characters.
- Use British spelling in user-facing text. Keep real device names, hostnames, addresses, credentials and other identifiable network data out of issues, PRs, commits, logs, screenshots and fixtures. Use `example.net` and documentation address ranges.
- Commits, PRs and release notes carry no AI attribution or `Co-Authored-By` lines.
- Read `LICENSE` before changing or redistributing repository material. Preserve third-party licences, copyright notices and provenance.

## Validation and releases

- Run `python -m unittest discover -s scripts/tests -v`, `python scripts/repository_policy.py` and `python scripts/security_check.py` before opening a pull request. Resolve actionable findings and report unavailable checks accurately.
- Pin dependencies, container base images (by digest where appropriate) and workflow action SHAs. Scope write permissions strictly to publishing jobs. Pass dispatch inputs through environment variables and validate versions and commit IDs before use. Keep workflow PR approval permissions disabled. Follow [SECURITY.md](SECURITY.md) for private reporting.
- Published image tags and releases are immutable. Never overwrite a published version tag.
- Changes to Dockerfiles, scripts, workflows and documentation follow the reviewed PR route in [CONTRIBUTING.md](CONTRIBUTING.md).
- A change operators would notice adds or updates its line in `docs/releases/next.md` in the same PR.
