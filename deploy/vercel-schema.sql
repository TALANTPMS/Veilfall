-- Run once on an isolated preview Postgres database before deployment.
BEGIN;

CREATE TABLE IF NOT EXISTS veilfall_demo_state (
    id SMALLINT PRIMARY KEY CHECK (id = 1),
    image BYTEA CHECK (octet_length(image) <= 8388608)
);
INSERT INTO veilfall_demo_state (id) VALUES (1) ON CONFLICT (id) DO NOTHING;

COMMIT;
