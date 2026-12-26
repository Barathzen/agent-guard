# Contributing

Apache-2.0 contributions are welcome. Start with an issue describing the problem and expected behavior. For substantial changes discuss the design first. Use a branch and focused PR; include regression tests and documentation. Never submit credentials, customer prompts or billing data.

Use Python 3.12 and PostgreSQL 16. Install backend/requirements.txt, apply migrations with python -m alembic -c backend/alembic.ini upgrade head, then run python -m pytest backend/tests -q. For frontend changes run npm ci and npm run build in frontend. Use mock providers in tests. See docs/quickstart.md for Docker setup. CI must pass before merge. Security reports follow SECURITY.md.
