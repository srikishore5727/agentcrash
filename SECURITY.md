# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 3.0.x | ✅ |
| < 3.0 | ❌ |

## Reporting a vulnerability

Do **not** open a public issue for security problems. Email the maintainers or use GitHub's private vulnerability reporting. Include:

- affected version
- steps to reproduce
- potential impact

We aim to acknowledge within 72 hours.

## Known deployment boundaries (honest)

AgentCrash is local-first by design. Current MVP limitations:

- No per-user accounts or teams
- Debugger state is shared (one live lab run at a time)
- SQLite is single-node
- API-key auth is optional; enable it for public deployments
- Secret redaction covers common keys but is not a full DLP solution

Use `AGENTCRASH_API_KEY`, `AGENTCRASH_ALLOWED_ORIGINS`, HTTPS, and a private network for any public instance. See `deploy/README.md`.
