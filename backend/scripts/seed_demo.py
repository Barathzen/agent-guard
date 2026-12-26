"""Explicit, non-destructive provisioning for an isolated mock deployment."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import select, text
from backend.app.core.config import settings
from backend.app.core.database import async_session_factory, engine
from backend.app.db.models import Team, Agent, Session, BudgetPolicy, BudgetAccount, ModelPricing, PolicyScope, BudgetPeriod

async def seed():
    if settings.LLM_PROVIDER != "mock":
        raise RuntimeError("Demo provisioning requires the mock provider")
    try:
        async with async_session_factory() as db, db.begin():
            await db.execute(text("SELECT pg_advisory_xact_lock(82734191)"))
            ids = ("team_alpha", "agent_coder", "session_init")
            existing = [await db.get(cls, ident) for cls, ident in zip((Team, Agent, Session), ids)]
            if any(existing):
                if not all(existing) or existing[1].team_id != ids[0] or existing[2].agent_id != ids[1]:
                    raise RuntimeError("Existing demo identities conflict; use a fresh demo database")
                if not all([await db.get(BudgetAccount, ident) for ident in ids]):
                    raise RuntimeError("Existing demo accounts incomplete")
                if not await db.get(ModelPricing, "demo-mock-v1"):
                    raise RuntimeError("Existing demo pricing incomplete")
                return
            db.add(Team(id=ids[0], name="Demo team"))
            await db.flush()
            db.add(Agent(id=ids[1], team_id=ids[0], name="Demo agent"))
            await db.flush()
            db.add(Session(id=ids[2], agent_id=ids[1]))
            await db.flush()
            for scope, ident, limit in zip(PolicyScope, ids, ("10", "5", "1")):
                policy_id = "demo-" + ident
                db.add(BudgetPolicy(id=policy_id, scope=scope,
                    period=BudgetPeriod.SESSION_LIFETIME if scope == PolicyScope.SESSION else BudgetPeriod.MONTHLY,
                    limit_amount=Decimal(limit), **{scope.value.lower()+"_id": ident}))
                await db.flush()
                db.add(BudgetAccount(id=ident, policy_id=policy_id, budget_limit=Decimal(limit)))
            if await db.scalar(select(ModelPricing.id).where(ModelPricing.provider=="mock", ModelPricing.model_name=="mock-gpt-4o").limit(1)):
                raise RuntimeError("Existing mock pricing; use a fresh demo database")
            db.add(ModelPricing(id="demo-mock-v1", provider="mock", model_name="mock-gpt-4o",
                input_price_per_m=Decimal("1000"), output_price_per_m=Decimal("1000"),
                currency="USD", effective_from=datetime.now(timezone.utc), pricing_version="demo-v1"))
    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(seed())
    print("Demo ready; existing balances preserved.")
