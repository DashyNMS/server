# Security policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report privately through [Security → Report a vulnerability](https://github.com/DashyNMS/server/security/advisories/new).

Include the affected image tag, script version or commit, reproduction steps using synthetic data and potential impact. Do not include credentials or customer network data.

We aim to acknowledge reports within **5 working days**, keep you informed during investigation and confirm when a fix is available. Credit is optional. Please allow time to release a fix before public disclosure.

## Supported versions and scope

Security fixes go into `main` and the next published image or release as appropriate. Published image tags and releases are immutable and are not overwritten.

In scope: Dockerfiles, container entrypoints, runtime configuration, Compose templates, installation scripts, release-detection automation and CI/publication workflows, including privilege escalation, unsafe defaults, supply-chain tampering and secret exposure.

Upstream LibreNMS application vulnerabilities belong with [LibreNMS](https://github.com/librenms/librenms/security). DashyNMS app issues can be reported through the affected DashyNMS repository's private security reporting page. Test only systems and repositories you own or have permission to test.

## Checks and trust

CI runs CodeQL for Python and GitHub Actions, dependency vulnerability audits (`pip-audit`), Bandit with a medium/high severity gate, secret detection (`detect-secrets`) and repository policy validation. Dependabot checks pinned requirements and workflow actions weekly. GitHub secret scanning and push protection provide additional checks.

See [the developer guide](docs/DEVELOPMENT.md#security-checks) for local checks. Passing scans document the checks performed, not a guarantee that no vulnerabilities exist.

## Repository checks

[Repository standards](docs/REPOSITORY-STANDARDS.md) describes dependency audits, secret scanning, CodeQL analysis and publication gates. Passing a scan does not guarantee that no vulnerability exists. Report suspected vulnerabilities privately.
