-- ============================================================================
-- QUANTUMDEX INSTITUTIONAL DOUBLE-ENTRY ACCOUNTING & AUDIT CORE
-- Target DB: CockroachDB v23+ / PostgreSQL Enterprise
-- ============================================================================

CREATE TABLE IF NOT EXISTS asset_registry (
    asset_id VARCHAR(128) PRIMARY KEY,
    chain_id VARCHAR(32) NOT NULL,
    symbol VARCHAR(16) NOT NULL,
    decimals INT NOT NULL,
    contract_address VARCHAR(128),
    asset_class VARCHAR(16) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CLOCK_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_number VARCHAR(64) UNIQUE NOT NULL,
    account_category VARCHAR(32) NOT NULL,
    sub_category VARCHAR(32) NOT NULL,
    currency VARCHAR(16) NOT NULL,
    entity_id VARCHAR(64),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CLOCK_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS ledger_transactions (
    transaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key VARCHAR(128) UNIQUE NOT NULL,
    transaction_type VARCHAR(32) NOT NULL,
    source_venue VARCHAR(32) NOT NULL,
    external_ref_id VARCHAR(128),
    description TEXT,
    state VARCHAR(16) NOT NULL DEFAULT 'COMMITTED',
    executed_at TIMESTAMPTZ NOT NULL DEFAULT CLOCK_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    entry_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID NOT NULL REFERENCES ledger_transactions(transaction_id) ON DELETE RESTRICT,
    account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    asset_id VARCHAR(128) NOT NULL REFERENCES asset_registry(asset_id),
    amount NUMERIC(38, 18) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CLOCK_TIMESTAMP(),
    CONSTRAINT entry_amount_non_zero CHECK (amount <> 0)
);

CREATE TABLE IF NOT EXISTS funding_settlements (
    settlement_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    venue VARCHAR(32) NOT NULL,
    market_symbol VARCHAR(32) NOT NULL,
    interval_hours INT NOT NULL,
    settlement_time TIMESTAMPTZ NOT NULL,
    funding_rate NUMERIC(18, 8) NOT NULL,
    position_notional NUMERIC(38, 18) NOT NULL,
    payment_amount NUMERIC(38, 18) NOT NULL,
    reconciliation_state VARCHAR(16) NOT NULL DEFAULT 'UNRECONCILED',
    CONSTRAINT unique_venue_market_settlement UNIQUE (venue, market_symbol, settlement_time)
);
