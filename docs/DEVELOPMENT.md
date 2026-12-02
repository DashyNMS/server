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

This tests the repository policy helpers, validates workflow permissions, action SHA pins and shared standards parity, audits tracked `requirements*.txt` files with `pip-audit`, runs Bandit on `scripts/` (and `tools/` once added) at medium/high severity, and scans tracked files with `detect-secrets`. Reports are written to git-ignored `artifacts/security/`.

CodeQL analyses Python and GitHub Actions on pull requests, pushes to `main` and weekly on Mondays.

Dependabot checks pinned requirements and workflow action SHAs weekly. Keep write permissions scoped to publishing jobs, disable saved checkout credentials (`persist-credentials: false`) unless an explicit push exception is recorded in `.github/repository-config.json`, and keep workflow PR approval permissions disabled. Report vulnerabilities privately under [SECURITY.md](../SECURITY.md).

## Workflows and protection

| Workflow | When |
| --- | --- |
| **CI** (`ci.yml`) | Every pull request; `CI result` is the required check before merging |
| **Security** (`security.yml`) | Called by CI, on `main`, weekly on Mondays and by manual dispatch |
| **CodeQL** (`codeql.yml`) | Pull requests, `main` and weekly on Mondays |
| **Issue metadata** (`issue-metadata.yml`) | Newly opened or reclassified issues and manual checks |
| **Link dependency issue** (`link-dependency-issue.yml`) | Links Dependabot PRs to the configured `DEPENDENCY_MAINTENANCE_ISSUE` |

Branch protection on `main` requires pull requests, a passing `CI result` check and disallows force-pushes and deletions. The `CodeQL security findings` ruleset blocks new high/critical CodeQL alerts on `main`.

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
