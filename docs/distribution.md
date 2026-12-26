# Distribution and local deployment

Requires Docker Engine with Compose v2. Copy .env.compose.example to .env.compose
and generate two independent random hexadecimal secrets (python -c "import secrets;
print(secrets.token_hex(32))"). Keep the file private and out of Git.

Run:

    docker compose --env-file .env.compose up --build -d --wait
    curl http://127.0.0.1:8000/health

Open http://127.0.0.1:8080 and enter the gateway key when prompted. Refresh
to change it. The key is held in browser memory, not embedded at build time.
The dashboard expects demo team/agent/session IDs; provision them before use.
The database is not published and the gateway/dashboard bind to loopback.
Compose defaults to mock only; real provider setup is documented separately.
Do not expose this administrator dashboard publicly; remote deployment needs
TLS and access control. Health is a process check, not a billing readiness proof.
Stop with docker compose --env-file .env.compose down (preserves data).
Never use down -v on a deployment whose ledger must be preserved.

## Installation and reproducibility

    python -m pip install -r backend/requirements.txt
    python -m pip install --no-deps .
    python -m pip check

Direct backend requirements are pinned and npm ci uses the committed lockfile.
Transitive Python dependencies and container base image digests are not yet
locked; builds are not bit-for-bit reproducible. CI also tests a clean wheel
installation with dependency resolution. Migrations are supplied by the source
checkout/container, not the SDK wheel.

## Publishing (maintainer approval required)

Confirm ownership/availability of the distribution name agentguard on PyPI
before publishing; this has not been verified. If unavailable choose a unique
distribution name while retaining the Python import namespace. Configure a PyPI
trusted publisher for Barathzen/agent-guard, publish.yml, environment pypi.
Configure the GitHub pypi environment with required reviewers and main-only
deployment rules where supported. Review CI and release version, then manually
dispatch Publish approved Python release on main with confirmation PUBLISH.
No push, tag or PR automatically uploads packages. No token is required.
Do not dispatch without explicit maintainer approval. Published versions cannot
be overwritten. Review artifacts and release notes before approving.
