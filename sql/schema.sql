-- Automated Refund & Fraud Detection - PostgreSQL Schema
-- Run with: psql -U postgres -d aifraud -f sql/schema.sql

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =============================================================================
-- USERS
-- =============================================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin', 'support')),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_created_at ON users(created_at);

-- =============================================================================
-- ORDERS
-- =============================================================================
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    order_number VARCHAR(64) NOT NULL UNIQUE,
    total_amount_cents BIGINT NOT NULL CHECK (total_amount_cents >= 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'paid', 'shipped', 'delivered', 'cancelled', 'refunded')),
    shipping_country VARCHAR(2),
    shipping_city VARCHAR(255),
    shipping_postal_code VARCHAR(32),
    shipping_address_line1 VARCHAR(512),
    ip_address INET,
    user_agent TEXT,
    device_id VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_order_number ON orders(order_number);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created_at ON orders(created_at);
CREATE INDEX idx_orders_user_created ON orders(user_id, created_at DESC);

-- =============================================================================
-- PAYMENTS
-- =============================================================================
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    provider VARCHAR(50) NOT NULL CHECK (provider IN ('stripe', 'paypal', 'other')),
    provider_payment_id VARCHAR(255),
    amount_cents BIGINT NOT NULL CHECK (amount_cents >= 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'succeeded', 'failed', 'refunded', 'disputed')),
    card_last4 VARCHAR(4),
    card_brand VARCHAR(50),
    card_fingerprint VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_payments_order_id ON payments(order_id);
CREATE INDEX idx_payments_provider ON payments(provider, provider_payment_id);
CREATE INDEX idx_payments_card_fingerprint ON payments(card_fingerprint) WHERE card_fingerprint IS NOT NULL;

-- =============================================================================
-- REFUND REQUESTS
-- =============================================================================
CREATE TABLE refund_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    idempotency_key VARCHAR(64) UNIQUE,
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount_cents BIGINT NOT NULL CHECK (amount_cents >= 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    reason VARCHAR(50) CHECK (reason IN ('defective', 'wrong_item', 'not_as_described', 'duplicate', 'other')),
    reason_detail TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'escalated', 'refunded', 'failed')),
    decision VARCHAR(50) CHECK (decision IN ('auto_approve', 'auto_reject', 'manual_review', 'manual_approved', 'manual_rejected')),
    decision_reason TEXT,
    risk_score INTEGER CHECK (risk_score >= 0 AND risk_score <= 100),
    evaluation_id UUID,
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refund_requests_order_id ON refund_requests(order_id);
CREATE INDEX idx_refund_requests_user_id ON refund_requests(user_id);
CREATE INDEX idx_refund_requests_status ON refund_requests(status);
CREATE INDEX idx_refund_requests_idempotency ON refund_requests(idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX idx_refund_requests_created_at ON refund_requests(created_at);

-- =============================================================================
-- FRAUD RULES (configurable from DB)
-- =============================================================================
CREATE TABLE fraud_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_key VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    rule_type VARCHAR(50) NOT NULL,
    config JSONB NOT NULL DEFAULT '{}',
    weight DECIMAL(5,2) NOT NULL DEFAULT 10.0 CHECK (weight >= 0 AND weight <= 100),
    is_enabled BOOLEAN NOT NULL DEFAULT true,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_fraud_rules_key ON fraud_rules(rule_key);
CREATE INDEX idx_fraud_rules_enabled ON fraud_rules(is_enabled);
CREATE INDEX idx_fraud_rules_sort ON fraud_rules(sort_order);

-- =============================================================================
-- FRAUD EVALUATIONS (decision trace)
-- =============================================================================
CREATE TABLE fraud_evaluations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    refund_request_id UUID NOT NULL REFERENCES refund_requests(id) ON DELETE CASCADE,
    final_score INTEGER NOT NULL CHECK (final_score >= 0 AND final_score <= 100),
    decision VARCHAR(50) NOT NULL CHECK (decision IN ('approve', 'reject', 'escalate')),
    decision_reason TEXT,
    triggered_rules JSONB NOT NULL DEFAULT '[]',
    rule_contributions JSONB NOT NULL DEFAULT '[]',
    ml_score DECIMAL(5,4),
    ml_used BOOLEAN NOT NULL DEFAULT false,
    features_snapshot JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_fraud_evaluations_refund_id ON fraud_evaluations(refund_request_id);
CREATE INDEX idx_fraud_evaluations_created_at ON fraud_evaluations(created_at);

-- =============================================================================
-- CHARGEBACKS
-- =============================================================================
CREATE TABLE chargebacks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    order_id UUID REFERENCES orders(id) ON DELETE SET NULL,
    payment_id UUID REFERENCES payments(id) ON DELETE SET NULL,
    provider VARCHAR(50) NOT NULL,
    provider_chargeback_id VARCHAR(255),
    amount_cents BIGINT NOT NULL CHECK (amount_cents >= 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    reason VARCHAR(100),
    status VARCHAR(50) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'won', 'lost')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_chargebacks_user_id ON chargebacks(user_id);
CREATE INDEX idx_chargebacks_order_id ON chargebacks(order_id);
CREATE INDEX idx_chargebacks_created_at ON chargebacks(created_at);

-- =============================================================================
-- AUDIT LOGS
-- =============================================================================
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id VARCHAR(255),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);

-- =============================================================================
-- REVIEW TASKS (for escalated refunds)
-- =============================================================================
CREATE TABLE review_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    refund_request_id UUID NOT NULL REFERENCES refund_requests(id) ON DELETE CASCADE UNIQUE,
    assigned_to UUID REFERENCES users(id) ON DELETE SET NULL,
    priority VARCHAR(20) NOT NULL DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    status VARCHAR(50) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_review_tasks_refund_id ON review_tasks(refund_request_id);
CREATE INDEX idx_review_tasks_assigned ON review_tasks(assigned_to);
CREATE INDEX idx_review_tasks_status ON review_tasks(status);

-- =============================================================================
-- TRIGGERS
-- =============================================================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER orders_updated_at BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER payments_updated_at BEFORE UPDATE ON payments
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER refund_requests_updated_at BEFORE UPDATE ON refund_requests
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER fraud_rules_updated_at BEFORE UPDATE ON fraud_rules
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER chargebacks_updated_at BEFORE UPDATE ON chargebacks
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();
CREATE TRIGGER review_tasks_updated_at BEFORE UPDATE ON review_tasks
    FOR EACH ROW EXECUTE PROCEDURE update_updated_at();

-- =============================================================================
-- SEED DEFAULT FRAUD RULES
-- =============================================================================
INSERT INTO fraud_rules (rule_key, name, description, rule_type, config, weight, is_enabled, sort_order) VALUES
('high_refund_frequency', 'High Refund Frequency', 'User has many refunds in recent period', 'frequency', '{"window_days": 90, "max_refunds": 3, "score_per_refund": 15}', 15, true, 1),
('multiple_cards', 'Multiple Cards Per Account', 'Account has multiple payment methods', 'card', '{"max_cards": 3, "score_per_extra_card": 10}', 12, true, 2),
('ip_mismatch', 'IP vs Shipping Mismatch', 'Request IP country differs from shipping address', 'geo', '{"score_if_mismatch": 25}', 25, true, 3),
('high_value_refund', 'High Value Refund', 'Refund amount exceeds threshold', 'amount', '{"threshold_cents": 50000, "score_contribution": 20}', 20, true, 4),
('first_time_high_value', 'First-Time Buyer High Value', 'First order is high value and requesting refund', 'behavior', '{"threshold_cents": 30000, "score": 30}', 30, true, 5),
('chargeback_history', 'Chargeback History', 'User has prior chargebacks', 'history', '{"score_per_chargeback": 40}', 40, true, 6),
('suspicious_geolocation', 'Suspicious Geolocation', 'IP from high-risk country or VPN/proxy', 'geo', '{"high_risk_countries": ["XX"], "vpn_score": 20}', 20, true, 7);
