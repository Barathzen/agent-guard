import os
from agentguard import AgentGuard, BudgetExceededError

with AgentGuard("http://127.0.0.1:8000", os.environ["GATEWAY_API_KEY"]) as client:
    args = dict(team_id="team_alpha", agent_id="agent_coder", session_id="session_init",
                messages=[{"role":"user","content":"Hello AgentGuard"}])
    result = client.chat(**args, max_output_tokens=20)
    print(result.content, result.actual_cost, result.currency)
    try:
        client.chat(**args, max_output_tokens=20000)
    except BudgetExceededError:
        print("Budget rejection verified")
    else:
        raise RuntimeError("Expected budget rejection")
    print(client.budget("session", "session_init"))
