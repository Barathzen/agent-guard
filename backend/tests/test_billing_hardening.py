import asyncio
from decimal import Decimal
from uuid import uuid4
import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from backend.app.main import app
from backend.app.api.v1.router import get_llm_provider
from backend.app.core.config import settings
from backend.app.core.database import async_session_factory, engine
from backend.app.db.models import Team, Agent, Session, BudgetAccount, Reservation, ReservationState, UsageRecord, AuditEvent
from backend.app.providers.mock import MockLLMProvider
from backend.app.domain.reservation import atomic_reserve, mark_unknown, reconcile_unknown, InvalidStateTransitionError

@pytest_asyncio.fixture
async def ledger():
    prefix = "billing-" + uuid4().hex[:12]
    ids = [prefix + suffix for suffix in ("-team", "-agent", "-session")]
    async with async_session_factory() as db:
        db.add(Team(id=ids[0], name="Billing test"))
        await db.flush()
        db.add(Agent(id=ids[1], team_id=ids[0], name="Billing test"))
        await db.flush()
        db.add(Session(id=ids[2], agent_id=ids[1]))
        db.add_all([BudgetAccount(id=i, budget_limit=Decimal("1")) for i in ids])
        await db.commit()
    try:
        yield prefix, ids
    finally:
        app.dependency_overrides.pop(get_llm_provider, None)
        async with async_session_factory() as db:
            await db.execute(delete(AuditEvent).where(AuditEvent.details["request_id"].as_string().like(prefix+"%")))
            await db.execute(delete(UsageRecord).where(UsageRecord.request_id.like(prefix+"%")))
            await db.execute(delete(Reservation).where(Reservation.id.like(prefix+"%")))
            await db.execute(delete(BudgetAccount).where(BudgetAccount.id.in_(ids)))
            await db.execute(delete(Team).where(Team.id == ids[0]))
            await db.commit()
        await engine.dispose()

@pytest.mark.asyncio
async def test_unknown_reconciliation_is_idempotent(ledger):
    prefix, ids = ledger
    async with async_session_factory() as db:
        assert await atomic_reserve(db, ids, Decimal(".4"), prefix, *ids)
        await mark_unknown(db, prefix)
        await reconcile_unknown(db, prefix, Decimal(".6"), "invoice-test")
        await reconcile_unknown(db, prefix, Decimal(".6"), "invoice-test")
        with pytest.raises(InvalidStateTransitionError):
            await reconcile_unknown(db, prefix, Decimal(".7"), "different")
        for i in ids:
            account = await db.get(BudgetAccount, i)
            assert account.reserved_amount == 0
            assert account.settled_spend == Decimal(".6")

@pytest.mark.asyncio
async def test_concurrent_hierarchical_reservations(ledger):
    prefix, ids = ledger
    async def reserve(n):
        async with async_session_factory() as db:
            return await atomic_reserve(db, ids, Decimal(".4"), f"{prefix}-{n}", *ids)
    assert sum(await asyncio.gather(*(reserve(n) for n in range(6)))) == 2

@pytest.mark.asyncio
async def test_gateway_rejects_before_provider_call(ledger):
    prefix, ids = ledger
    from backend.app.db.models import ModelPricing
    from datetime import datetime, timezone
    async with async_session_factory() as db:
        db.add(ModelPricing(id=prefix, provider="mock", model_name=prefix,
            input_price_per_m=Decimal("1000000"), output_price_per_m=Decimal("1000000"),
            currency="USD", effective_from=datetime.now(timezone.utc), pricing_version="test"))
        await db.commit()
    class NeverCalled(MockLLMProvider):
        async def generate(self, *args, **kwargs):
            pytest.fail("Provider must not be called")
    app.dependency_overrides[get_llm_provider] = NeverCalled
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/v1/gateway/chat/completions",
                headers={"X-API-Key":settings.GATEWAY_API_KEY},
                json=dict(request_id=prefix, team_id=ids[0], agent_id=ids[1], session_id=ids[2],
                          model=prefix, messages=[{"role":"user","content":"hello"}], max_output_tokens=10))
        assert response.status_code == 402, response.text
    finally:
        async with async_session_factory() as db:
            await db.execute(delete(ModelPricing).where(ModelPricing.id == prefix))
            await db.commit()

@pytest.mark.asyncio
async def test_overrun_audited(ledger):
    from backend.app.domain.reservation import atomic_settle
    prefix, ids = ledger
    async with async_session_factory() as db:
        assert await atomic_reserve(db, ids, Decimal(".4"), prefix, *ids)
        await atomic_settle(db, ids, Decimal(".4"), Decimal(".6"), prefix)
        event = await db.scalar(select(AuditEvent).where(AuditEvent.details["request_id"].as_string() == prefix))
        assert event.event_type == "COST_OVERRUN"
        assert Decimal(event.details["excess"]) == Decimal(".2")
