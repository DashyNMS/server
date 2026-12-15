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

Use the bug and feature forms, which supply an issue type and starter label. New issues without a milestone are assigned Unscheduled automatically; you can optionally propose one in the form for a maintainer to consider. Maintainers filing through the API set relevant category or topic labels and a milestone. Follow the shared [issue categorisation guidance](docs/REPOSITORY-STANDARDS.md#issue-categorisation).

Every PR must reference an existing issue describing the bug or intended change. Create or find that issue before opening the PR, including for documentation, dependency and CI changes. Use a non-closing reference for partial work.
