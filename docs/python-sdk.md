# Python SDK

Install the distribution with `python -m pip install agentguardzen==0.1.0`, or install from the repository checkout with `python -m pip install .`. The Python import namespace is `agentguard`. Start the gateway and configure
team, agent, session, budgets and model pricing using the existing API first.
The current gateway uses a mock provider.

```python
import os
from agentguard import AgentGuard, BudgetExceededError

with AgentGuard("http://localhost:8000", os.environ["GATEWAY_API_KEY"]) as client:
    try:
        result = client.chat(
            team_id="team-01", agent_id="agent-01", session_id="session-01",
            messages=[{"role": "user", "content": "Hello"}],
        )
        print(result.content, result.actual_cost, result.currency)
    except BudgetExceededError:
        print("Budget exhausted")
    print(client.budget("team", "team-01").available)
```

Async usage:

```python
import asyncio
import os
from agentguard import AsyncAgentGuard

async def main():
    async with AsyncAgentGuard("http://localhost:8000", os.environ["GATEWAY_API_KEY"]) as client:
        print(await client.spend("agent", "agent-01"))

asyncio.run(main())
```

Both clients expose chat, budget and spend methods. Monetary values are
Decimal. HTTPS is mandatory for non-loopback hosts. Redirects and environment
proxy settings are disabled. No automatic retries are performed: timeouts
may leave a reservation in an unknown state. Keep the request ID for
reconciliation; a duplicate ID is rejected rather than replayed.
API errors expose status_code and request_id; response bodies are not included
in exceptions to avoid leaking sensitive content. The SDK does not create
entities, configure budgets, stream responses or implement real providers.
