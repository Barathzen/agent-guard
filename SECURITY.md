# Security policy

AgentGuard is an early-stage project. Report suspected vulnerabilities privately to the maintainer using [GitHub private vulnerability reporting](https://github.com/Barathzen/agent-guard/security/advisories/new) if enabled. If unavailable, request a private reporting channel through a GitHub issue without disclosing exploit details or secrets.

Include affected version, reproduction steps using synthetic data, expected and actual behavior, and impact. Do not test against systems without authorization. Never include provider keys, gateway credentials or customer data.

The gateway only controls traffic routed through it. Keep provider credentials server-side, use TLS for remote deployments and do not expose the administrator dashboard publicly. See [deployment guidance](docs/distribution.md).
