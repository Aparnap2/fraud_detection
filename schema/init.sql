-- Enable UUID extension for unguessable IDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Transactions (The Raw Feed)
CREATE TABLE IF NOT EXISTS transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    merchant_id VARCHAR(255),
    ip_address INET,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Decisions (The "Reasoning Trace" Storage)
CREATE TABLE IF NOT EXISTS decisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    transaction_id UUID NOT NULL REFERENCES transactions(id),
    tier VARCHAR(10) NOT NULL CHECK (tier IN ('tier0', 'tier1')),

    -- The Final Outcome
    verdict VARCHAR(20) NOT NULL CHECK (verdict IN ('ALLOW', 'CHALLENGE', 'BLOCK')),
    risk_score FLOAT CHECK (risk_score >= 0 AND risk_score <= 1.0),

    -- "Explainable AI" JSON (The product differentiator)
    reasoning_trace JSONB,

    -- Performance Metrics
    execution_time_ms INTEGER NOT NULL,
    model_version VARCHAR(50),

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Immutable Audit Log (The Compliance Feature)
CREATE TABLE IF NOT EXISTS audit_log (
    id BIGSERIAL PRIMARY KEY,
    transaction_id UUID NOT NULL,
    decision_id UUID REFERENCES decisions(id),
    actor VARCHAR(50) DEFAULT 'system_agent',
    action_type VARCHAR(50) NOT NULL,
    previous_hash VARCHAR(64),
    current_hash VARCHAR(64) NOT NULL,
    payload JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for speed
CREATE INDEX IF NOT EXISTS idx_decisions_txn ON decisions(transaction_id);
CREATE INDEX IF NOT EXISTS idx_audit_txn ON audit_log(transaction_id);
CREATE INDEX IF NOT EXISTS idx_decisions_created ON decisions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id);
