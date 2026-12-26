"""Synchronous and asynchronous clients for the AgentGuard gateway."""
from uuid import uuid4
from urllib.parse import quote
import httpx
from pydantic import BaseModel, ValidationError
from .models import ChatRequest, ChatResponse, BudgetSummary, SpendSummary
from .errors import (
    APIError, AuthenticationError, BudgetExceededError, PermissionDeniedError,
    NotFoundError, ConflictError, InvalidRequestError, GatewayUnavailableError,
    ProviderError, GatewayTimeoutError, TransportError, RequestTimeoutError,
    ResponseError,
)

_ERRORS = {400: InvalidRequestError, 401: AuthenticationError,
           402: BudgetExceededError, 403: PermissionDeniedError,
           404: NotFoundError, 409: ConflictError, 422: InvalidRequestError,
           502: ProviderError, 503: GatewayUnavailableError, 504: GatewayTimeoutError}

def _options(base_url, api_key, timeout):
    url = httpx.URL(base_url)
    if url.scheme not in ("http", "https") or not url.host or url.userinfo or url.query or url.fragment:
        raise ValueError("base_url must be an HTTP(S) URL without credentials, query or fragment")
    if url.scheme == "http" and url.host not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("HTTPS is required for non-loopback gateways")
    if not api_key or not api_key.strip():
        raise ValueError("api_key is required")
    return dict(base_url=str(url).rstrip("/") + "/", headers={"X-API-Key": api_key},
                timeout=timeout, follow_redirects=False, trust_env=False)

def _decode(response, model, request_id=None):
    if not response.is_success:
        raise _ERRORS.get(response.status_code, APIError)(response.status_code, request_id)
    try:
        return model.model_validate(response.json())
    except (ValueError, ValidationError):
        raise ResponseError("Gateway returned an invalid response") from None

def _budget_path(scope, entity_id, monitoring=False):
    scope = scope.lower()
    if scope not in ("team", "agent", "session"):
        raise ValueError("scope must be team, agent or session")
    if not entity_id or entity_id in (".", "..") or "/" in entity_id or "\\" in entity_id:
        raise ValueError("invalid entity_id")
    entity = quote(entity_id, safe="")
    if monitoring:
        return f"api/v1/monitoring/summary/{scope.upper()}/{entity}"
    return f"api/v1/{scope}s/{entity}/budget"

def _payload(team_id, agent_id, session_id, messages, model, max_output_tokens,
             required_capabilities, request_id):
    return ChatRequest(request_id=request_id if request_id is not None else str(uuid4()),
                       team_id=team_id, agent_id=agent_id, session_id=session_id,
                       messages=messages, model=model, max_output_tokens=max_output_tokens,
                       required_capabilities=required_capabilities or [])

class AgentGuard:
    def __init__(self, base_url: str, api_key: str, *, timeout: float = 60,
                 transport: httpx.BaseTransport | None = None):
        self._http = httpx.Client(**_options(base_url, api_key, timeout), transport=transport)

    def _request(self, method, path, model, payload=None):
        request_id = payload.request_id if payload else None
        try:
            response = self._http.request(method, path, **({"json": payload.model_dump(mode="json")} if payload else {}))
        except httpx.TimeoutException:
            raise RequestTimeoutError(request_id) from None
        except httpx.RequestError:
            raise TransportError(request_id) from None
        return _decode(response, model, request_id)

    def chat(self, *, team_id: str, agent_id: str, session_id: str,
             messages: list[dict[str, str]], model: str = "mock-gpt-4o",
             max_output_tokens: int = 500, required_capabilities: list[str] | None = None,
             request_id: str | None = None) -> ChatResponse:
        payload = _payload(team_id, agent_id, session_id, messages, model,
                           max_output_tokens, required_capabilities, request_id)
        return self._request("POST", "api/v1/gateway/chat/completions", ChatResponse, payload)

    def budget(self, scope: str, entity_id: str) -> BudgetSummary:
        return self._request("GET", _budget_path(scope, entity_id), BudgetSummary)

    def spend(self, scope: str, entity_id: str) -> SpendSummary:
        return self._request("GET", _budget_path(scope, entity_id, True), SpendSummary)

    def close(self):
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

class AsyncAgentGuard:
    def __init__(self, base_url: str, api_key: str, *, timeout: float = 60,
                 transport: httpx.AsyncBaseTransport | None = None):
        self._http = httpx.AsyncClient(**_options(base_url, api_key, timeout), transport=transport)

    async def _request(self, method, path, model, payload=None):
        request_id = payload.request_id if payload else None
        try:
            response = await self._http.request(method, path, **({"json": payload.model_dump(mode="json")} if payload else {}))
        except httpx.TimeoutException:
            raise RequestTimeoutError(request_id) from None
        except httpx.RequestError:
            raise TransportError(request_id) from None
        return _decode(response, model, request_id)

    async def chat(self, *, team_id: str, agent_id: str, session_id: str,
                   messages: list[dict[str, str]], model: str = "mock-gpt-4o",
                   max_output_tokens: int = 500, required_capabilities: list[str] | None = None,
                   request_id: str | None = None) -> ChatResponse:
        payload = _payload(team_id, agent_id, session_id, messages, model,
                           max_output_tokens, required_capabilities, request_id)
        return await self._request("POST", "api/v1/gateway/chat/completions", ChatResponse, payload)

    async def budget(self, scope: str, entity_id: str) -> BudgetSummary:
        return await self._request("GET", _budget_path(scope, entity_id), BudgetSummary)

    async def spend(self, scope: str, entity_id: str) -> SpendSummary:
        return await self._request("GET", _budget_path(scope, entity_id, True), SpendSummary)

    async def aclose(self):
        await self._http.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        await self.aclose()
