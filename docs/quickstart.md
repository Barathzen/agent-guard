# Local mock quickstart

Use a fresh isolated Docker Compose deployment. No paid provider keys needed.
Copy .env.compose.example to .env.compose and set independent random hex
POSTGRES_PASSWORD and GATEWAY_API_KEY (python -c "import secrets; print(secrets.token_hex(32))").

    docker compose --env-file .env.compose up --build -d --wait
    docker compose --env-file .env.compose exec gateway python -m backend.scripts.seed_demo

Open http://127.0.0.1:8080 and enter the gateway key. Demo budgets are
synthetic USD values, not real charges. Re-running provisioning preserves balances.
Install the SDK from checkout with python -m pip install . in a virtualenv.
Set GATEWAY_API_KEY in your shell to the same secret, then run:

    python examples/quickstart.py
    python examples/async_quickstart.py

The first example performs a mock chat and verifies a budget rejection.
Repeated chats consume the synthetic budget. Stop with docker compose
--env-file .env.compose down; data persists. See distribution.md for details.
