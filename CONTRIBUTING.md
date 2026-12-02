# Contributing

Match the DashyNMS repository conventions:

- Work on a branch; use one issue per PR into `main` and squash-merge.
- Commit and PR titles use `type(scope): lower-case user-visible result`, with no issue number or full stop. Suggested scopes: `docker`, `probe`, `server`, `install`, `release`, `docs`, `security`, `deps`, `repo`.
- PR descriptions begin with `Closes #NN` for completed work or `Refs #NN` for partial work, describe the change in behaviour and summarise validation.
- No AI attribution or co-author lines in commits, PRs or release notes.
- Use British spelling and synthetic/documentation network identifiers (`example.net` and RFC 5737 / RFC 3849 documentation address ranges).

Run the local tests and security checks in [the developer guide](docs/DEVELOPMENT.md) before opening a PR. Report vulnerabilities privately under [SECURITY.md](SECURITY.md).

A change operators would notice adds its line to `docs/releases/next.md` (see [Release notes](docs/DEVELOPMENT.md#release-notes)).

Follow [the code of conduct](CODE_OF_CONDUCT.md), use the issue forms and read [Repository standards](docs/REPOSITORY-STANDARDS.md) for shared policy and security checks. Discuss the scope in an issue before preparing a code change.

Set an organisation issue type, relevant category or topic labels, and a milestone for each new issue. Follow the shared [issue categorisation guidance](docs/REPOSITORY-STANDARDS.md#issue-categorisation) when choosing a milestone or filing through the API.

Every PR must reference an existing issue describing the bug or intended change. Create or find that issue before opening the PR, including for documentation, dependency and CI changes. Use a non-closing reference for partial work.
