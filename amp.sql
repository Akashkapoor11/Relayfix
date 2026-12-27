-- Run once in your own Meko AMP database, with a separate schema owner.
CREATE TABLE IF NOT EXISTS relayfix_compatibility (
 code text NOT NULL, version text NOT NULL, PRIMARY KEY(code,version)
);
INSERT INTO relayfix_compatibility SELECT 'RF-0'||i,'v2' FROM generate_series(1,8) AS i ON CONFLICT DO NOTHING;
-- Give the runtime database user SELECT only on this table.
