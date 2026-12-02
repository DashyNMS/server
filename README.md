<p align="center">
  <img src="https://dashynms.pckp.net/assets/img/favicon.svg" alt="" width="96" height="96">
</p>

<h1 align="center">DashyNMS Server</h1>

<p align="center">
  <strong>Simply deploy LibreNMS in your environment.</strong><br>
  Low-overhead container images for full servers and remote probes, kept in step with official LibreNMS releases.
</p>

<p align="center">
  <a href="https://dashynms.pckp.net/">Website</a> ·
  <a href="https://github.com/DashyNMS/server/releases">Releases</a> ·
  <a href="https://github.com/DashyNMS/server/issues">Issues</a> ·
  <a href="https://github.com/DashyNMS/server/milestones">Roadmap</a>
</p>

---

DashyNMS Server packages [LibreNMS](https://www.librenms.org/) for fast, low-overhead deployment, designed to pair cleanly with [DashyNMS desktop](https://github.com/DashyNMS/desktop), [DashyNMS Mobile](https://github.com/DashyNMS/mobile) and [DashyNMS MCP](https://github.com/DashyNMS/mcp).

> This repository is currently in initial setup. Container images, automated LibreNMS release builds and native installation tooling are being built out in phases.

## Planned capabilities

- **Full server mode:** a lean, production-ready container deployment of the LibreNMS web UI, API and dispatcher without multi-sidecar sprawl or slow startup permission stalls.
- **Low-overhead probe mode:** a lightweight distributed poller mode stripped of web and UI overhead for remote sites and constrained hardware.
- **Automated upstream builds:** images built, validated and published automatically when new official LibreNMS releases are published, pinned to exact upstream revisions.
- **Native installation script:** an idempotent Linux installer for direct host deployments in full server or probe mode.

## Development

See [the developer guide](docs/DEVELOPMENT.md) for local security checks, workflows and release conventions, and [Repository standards](docs/REPOSITORY-STANDARDS.md) for shared policy and security gates.

## Help and feedback

- Bugs or deployment requests: [open an issue](https://github.com/DashyNMS/server/issues) using synthetic network data.
- Security problems: report privately using [SECURITY.md](SECURITY.md).

---

<sub>DashyNMS is not affiliated with LibreNMS.<br>
Original container definitions, scripts, tests and documentation use the MIT licence: see [LICENSE](LICENSE). Upstream LibreNMS components retain their GPL-3.0-or-later terms and notices: see [NOTICES.md](NOTICES.md).</sub>

## Contributing and accessibility

See [CONTRIBUTING.md](CONTRIBUTING.md) for reports, proposed changes and validation, [ACCESSIBILITY.md](ACCESSIBILITY.md) for barriers and supported environments, and [the code of conduct](CODE_OF_CONDUCT.md) for community participation. Report vulnerabilities privately under [SECURITY.md](SECURITY.md).
