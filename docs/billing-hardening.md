# Billing hardening

Reservations round upward to the ledger precision. Pricing lookup rejects negative
rates and non-USD currency. Actual charges above estimates are recorded as
COST_OVERRUN audit events; the actual charge is not discarded.

UNKNOWN reservations retain their holds. An authorized database operator may
invoke reconcile_unknown(db, request_id, Decimal("0.123456"), "invoice-reference")
from backend.app.domain.reservation after independently verifying the charge.
Zero is permitted only with evidence of no charge. The function uses stored
reservation identities, locks rows, updates balances and records an audit event
in one transaction. Repeating the same confirmed amount is a no-op; conflicting
amounts are rejected. No public reconciliation endpoint is exposed.

This is a ledger correction, not provider invoice retrieval. It does not
reconstruct missing token usage records. Never reconcile based solely on a
timeout. The gateway still cannot guarantee a hard cap when estimates are
lower than actual usage. Use upstream spending controls. No live billing
or credentials are required by the regression tests.
