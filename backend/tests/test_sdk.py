import json
from decimal import Decimal
import httpx
import pytest
from agentguard import (AgentGuard, AsyncAgentGuard, BudgetExceededError,
                        AuthenticationError, ConflictError, RequestTimeoutError, ResponseError)

ARGS = dict(team_id="team", agent_id="agent", session_id="session",
            messages=[{"role": "user", "content": "hello"}])

def chat_handler(request):
    assert request.headers["X-API-Key"] == "test-key"
    assert request.url.path == "/api/v1/gateway/chat/completions"
    payload = json.loads(request.content)
    assert payload["model"] == "mock-gpt-4o"
    assert payload["request_id"]
    return httpx.Response(200, json=dict(
        request_id=payload["request_id"], reservation_id=payload["request_id"],
        requested_model=payload["model"], agent_id="agent", session_id="session",
        model=payload["model"], content="hello", estimated_input_tokens=2,
        actual_input_tokens=2, actual_output_tokens=1, estimated_cost="0.001",
        actual_cost="0.000004", pricing_version="v1", currency="USD",
        latency_ms=1.0, status="SUCCESS"))

def test_sync_chat():
    with AgentGuard("http://localhost:8000", "test-key", transport=httpx.MockTransport(chat_handler)) as client:
        result = client.chat(**ARGS, request_id="fixed-id")
        assert result.request_id == "fixed-id"
        assert result.actual_cost == Decimal("0.000004")

@pytest.mark.asyncio
async def test_async_chat():
    async with AsyncAgentGuard("http://localhost:8000", "test-key", transport=httpx.MockTransport(chat_handler)) as client:
        assert (await client.chat(**ARGS)).content == "hello"

@pytest.mark.parametrize("status,error", [(401, AuthenticationError), (402, BudgetExceededError), (409, ConflictError)])
def test_errors(status, error):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status)
    with AgentGuard("https://example.org", "test-key", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(error) as exc:
            client.chat(**ARGS, request_id="fixed")
        assert exc.value.request_id == "fixed"
        assert len(calls) == 1

def test_timeout_no_retry():
    calls = []
    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("timeout", request=request)
    with AgentGuard("https://example.org", "test-key", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RequestTimeoutError):
            client.chat(**ARGS)
        assert len(calls) == 1

def test_budget_and_spend():
    def handler(request):
        data = dict(entity_id="team", scope="TEAM", budget_limit="1",
                    settled_spend="0.2", reserved_amount="0.1", available="0.7")
        if "/monitoring/" in request.url.path:
            assert request.url.path == "/api/v1/monitoring/summary/TEAM/team"
            data.update(utilization_pct="20", rolling_60m_spend="0.1")
        else:
            assert request.url.path == "/api/v1/teams/team/budget"
        return httpx.Response(200, json=data)
    with AgentGuard("https://example.org", "test-key", transport=httpx.MockTransport(handler)) as client:
        assert client.budget("team", "team").available == Decimal("0.7")
        assert client.spend("team", "team").utilization_pct == Decimal("20")

def test_invalid_response():
    with AgentGuard("https://example.org", "test-key", transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))) as client:
        with pytest.raises(ResponseError):
            client.chat(**ARGS)

def test_reject_insecure_remote():
    with pytest.raises(ValueError, match="HTTPS"):
        AgentGuard("http://example.org", "test-key")
