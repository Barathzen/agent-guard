# Contributing to AgentGuard

Contributions that improve budget enforcement, SDK usability, documentation and reproducible tests are welcome. Open an issue to discuss substantial changes before implementing them. Small fixes may be submitted directly.

## Development

Use Python 3.12 and PostgreSQL 16. Follow [local deployment](docs/distribution.md) for a mock-only setup; no paid provider credentials are required. Install development dependencies with `python -m pip install -r backend/requirements.txt` and `python -m pip install --no-deps .`. Configure the local database and gateway key, then run:

```sh
python -m alembic -c backend/alembic.ini upgrade head
python -m pytest backend/tests -q
```

For frontend changes run `npm ci` and `npm run build` inside `frontend`.

## Pull requests

Describe the problem, approach, tests run and any security or billing implications. Include regression tests for behavior changes. Never include credentials or real customer data. Preserve Decimal monetary arithmetic and fail-closed enforcement. Keep changes focused; do not submit artificial activity or duplicate PRs. Contributions must be yours to license under Apache-2.0.

See [security reporting](SECURITY.md) for vulnerabilities.
