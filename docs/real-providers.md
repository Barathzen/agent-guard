# Experimental real providers

The default remains mock. Select exactly one provider per gateway deployment:
LLM_PROVIDER=openai, anthropic or gemini. Set the corresponding server-side
OPENAI_API_KEY, ANTHROPIC_API_KEY or GEMINI_API_KEY using environment secrets.
Never put these keys in frontend settings or commit them.

Before enabling, provision active USD ModelPricing records for the selected
provider and exact requested model in PostgreSQL, plus the existing team,
agent and session budgets. No prices are seeded automatically. Missing pricing
fails closed. Existing routing selects models within the configured provider,
not across providers. Use the SDK chat method with the exact priced model.

Adapters use non-streaming text APIs and report upstream token counts.
The input estimate is a conservative heuristic, not a guaranteed upper bound.
Actual cost may exceed reservation; the existing ledger settles actual usage.
Flat input/output rates do not represent cache discounts, tiered prices or
all reasoning charges. Do not use this experimental feature as a guaranteed
hard spending cap; use upstream spending controls as well. Ambiguous upstream
errors retain reservations in UNKNOWN for reconciliation. No automatic retries.
CI uses mocked HTTP only; live credentials and billing are not tested.
