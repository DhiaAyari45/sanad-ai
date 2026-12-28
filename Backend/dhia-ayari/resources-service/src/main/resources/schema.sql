CREATE TABLE IF NOT EXISTS facility (
    id VARCHAR(36) PRIMARY KEY,
    owner_sub VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    zone VARCHAR(120) NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS medicine (
    code VARCHAR(80) PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);
CREATE TABLE IF NOT EXISTS stock (
    facility_id VARCHAR(36) NOT NULL REFERENCES facility(id),
    medicine_code VARCHAR(80) NOT NULL REFERENCES medicine(code),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    critical_threshold INTEGER NOT NULL CHECK (critical_threshold >= 0),
    version INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (facility_id, medicine_code)
);
CREATE TABLE IF NOT EXISTS stock_movement (
    id VARCHAR(36) PRIMARY KEY,
    facility_id VARCHAR(36) NOT NULL,
    medicine_code VARCHAR(80) NOT NULL,
    delta INTEGER NOT NULL,
    actor_sub VARCHAR(255) NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS campaign (
    id VARCHAR(36) PRIMARY KEY,
    owner_sub VARCHAR(255) NOT NULL,
    need_id VARCHAR(36) NOT NULL,
    target_quantity INTEGER NOT NULL CHECK (target_quantity > 0),
    donated_quantity INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS donation (
    id VARCHAR(36) PRIMARY KEY,
    campaign_id VARCHAR(36) NOT NULL REFERENCES campaign(id),
    donor_sub VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    idempotency_key VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (donor_sub, idempotency_key)
);
CREATE TABLE IF NOT EXISTS resource_outbox (
    id VARCHAR(36) PRIMARY KEY,
    routing_key VARCHAR(80) NOT NULL,
    payload TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMPTZ
);
