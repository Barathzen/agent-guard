"""Public SDK models; independent of the gateway database."""
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field

Scope = Literal["TEAM", "AGENT", "SESSION"]

class ChatRequest(BaseModel):
    request_id: str
    team_id: str
    agent_id: str
    session_id: str
    model: str = "mock-gpt-4o"
    messages: list[dict[str, str]] = Field(min_length=1)
    max_output_tokens: int = Field(default=500, gt=0)
    required_capabilities: list[str] = Field(default_factory=list)

class ChatResponse(BaseModel):
    request_id: str
    reservation_id: str
    requested_model: str
    agent_id: str
    session_id: str
    model: str
    substitution_reason: str | None = None
    content: str
    estimated_input_tokens: int
    actual_input_tokens: int
    actual_output_tokens: int
    estimated_cost: Decimal
    actual_cost: Decimal
    pricing_version: str
    currency: str
    latency_ms: float
    status: str

class BudgetSummary(BaseModel):
    entity_id: str
    scope: str
    budget_limit: Decimal
    settled_spend: Decimal
    reserved_amount: Decimal
    available: Decimal

class SpendSummary(BaseModel):
    entity_id: str
    scope: str | None = None
    budget_limit: Decimal
    settled_spend: Decimal
    reserved_amount: Decimal
    available: Decimal
    utilization_pct: Decimal
    rolling_60m_spend: Decimal
