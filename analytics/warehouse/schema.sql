CREATE SCHEMA IF NOT EXISTS analytics;

-- Reference / Dimension tables
CREATE TABLE IF NOT EXISTS analytics.dim_region(
    region_code text PRIMARY KEY CHECK(region_code IN ('ON','BC','QC','AB')),
    region_name text NOT NULL,
    country text NOT NULL DEFAULT 'CA',
    timezone text NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_channel(
    channel_code text PRIMARY KEY CHECK(channel_code IN ('WEB','BRANCH','MOBILE')),
    channel_name text NOT NULL,
    channel_group text NOT NULL,
    is_digital boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.dim_customer(
    customer_id bigint PRIMARY KEY,
    region text NOT NULL CHECK(region IN ('ON','BC','QC','AB'))
);
ALTER TABLE analytics.dim_customer ADD COLUMN IF NOT EXISTS segment text NOT NULL DEFAULT 'STANDARD';
ALTER TABLE analytics.dim_customer ADD COLUMN IF NOT EXISTS risk_tier text NOT NULL DEFAULT 'LOW';

CREATE TABLE IF NOT EXISTS analytics.dim_account(
    account_id bigint PRIMARY KEY,
    customer_id bigint NOT NULL REFERENCES analytics.dim_customer
);
ALTER TABLE analytics.dim_account ADD COLUMN IF NOT EXISTS account_type text NOT NULL DEFAULT 'CHEQUING';
ALTER TABLE analytics.dim_account ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'ACTIVE';

CREATE TABLE IF NOT EXISTS analytics.dim_date(
    day date PRIMARY KEY
);
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS year integer;
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS quarter integer;
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS month integer;
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS month_name text;
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS day_of_week integer;
ALTER TABLE analytics.dim_date ADD COLUMN IF NOT EXISTS is_weekend boolean;

-- Fact table
CREATE TABLE IF NOT EXISTS analytics.fact_transactions(
    transaction_id bigint PRIMARY KEY,
    account_id bigint NOT NULL REFERENCES analytics.dim_account,
    day date NOT NULL REFERENCES analytics.dim_date,
    amount_cents bigint NOT NULL CHECK(amount_cents > 0),
    currency text NOT NULL CHECK(currency = 'CAD'),
    channel text NOT NULL CHECK(channel IN ('WEB','BRANCH','MOBILE')),
    synthetic_fraud boolean NOT NULL
);
ALTER TABLE analytics.fact_transactions ADD COLUMN IF NOT EXISTS source_format text NOT NULL DEFAULT 'CSV';
ALTER TABLE analytics.fact_transactions ADD COLUMN IF NOT EXISTS batch_id bigint;
ALTER TABLE analytics.fact_transactions ADD COLUMN IF NOT EXISTS ingested_at timestamptz NOT NULL DEFAULT now();

CREATE INDEX IF NOT EXISTS fact_transactions_day_idx ON analytics.fact_transactions(day);
CREATE INDEX IF NOT EXISTS fact_transactions_account_idx ON analytics.fact_transactions(account_id);
CREATE INDEX IF NOT EXISTS fact_transactions_channel_idx ON analytics.fact_transactions(channel);
CREATE INDEX IF NOT EXISTS fact_transactions_fraud_idx ON analytics.fact_transactions(synthetic_fraud) WHERE synthetic_fraud = true;

-- ETL Governance, Monitoring, Lineage & Quality tables
CREATE TABLE IF NOT EXISTS analytics.pipeline_runs(
    run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    completed_at timestamptz DEFAULT now(),
    accepted bigint NOT NULL,
    rejected bigint NOT NULL
);
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS source_format text NOT NULL DEFAULT 'CSV';
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS source_file text;
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS schema_version text NOT NULL DEFAULT '2.0.0';
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS duration_ms integer DEFAULT 0;
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'SUCCESS';
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS incremental boolean NOT NULL DEFAULT false;
ALTER TABLE analytics.pipeline_runs ADD COLUMN IF NOT EXISTS duplicates_skipped bigint NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS analytics.quarantine(
    run_id bigint REFERENCES analytics.pipeline_runs,
    row_number bigint NOT NULL,
    reason text NOT NULL,
    PRIMARY KEY(run_id, row_number)
);
ALTER TABLE analytics.quarantine ADD COLUMN IF NOT EXISTS raw_payload text;

CREATE TABLE IF NOT EXISTS analytics.schema_versions(
    version_id serial PRIMARY KEY,
    schema_version text NOT NULL UNIQUE,
    applied_at timestamptz NOT NULL DEFAULT now(),
    description text NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.source_checkpoints(
    source_name text PRIMARY KEY,
    source_format text NOT NULL,
    last_file_hash text NOT NULL,
    last_max_transaction_id bigint NOT NULL DEFAULT 0,
    last_max_date date,
    row_count bigint NOT NULL DEFAULT 0,
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analytics.data_profiles(
    profile_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint REFERENCES analytics.pipeline_runs,
    table_name text NOT NULL,
    row_count bigint NOT NULL,
    null_count bigint NOT NULL DEFAULT 0,
    duplicate_count bigint NOT NULL DEFAULT 0,
    min_amount_cents bigint,
    max_amount_cents bigint,
    avg_amount_cents numeric(14,2),
    min_date date,
    max_date date,
    profiled_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analytics.data_lineage(
    lineage_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint REFERENCES analytics.pipeline_runs,
    source_path text NOT NULL,
    source_format text NOT NULL,
    file_sha256 text NOT NULL,
    target_table text NOT NULL,
    records_read bigint NOT NULL,
    records_loaded bigint NOT NULL,
    records_quarantined bigint NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analytics.reconciliation_log(
    reconciliation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint REFERENCES analytics.pipeline_runs,
    source_total_cents bigint NOT NULL,
    warehouse_total_cents bigint NOT NULL,
    source_row_count bigint NOT NULL,
    warehouse_row_count bigint NOT NULL,
    status text NOT NULL CHECK(status IN ('MATCHED','MISMATCH')),
    checked_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS analytics.fraud_alert_reviews(
    transaction_id bigint PRIMARY KEY REFERENCES analytics.fact_transactions,
    status text NOT NULL CHECK(status IN ('PENDING','REVIEWED','ESCALATED','DISMISSED')),
    reviewer text NOT NULL DEFAULT 'analyst',
    notes text NOT NULL DEFAULT '',
    reviewed_at timestamptz NOT NULL DEFAULT now()
);

-- Seed reference data idempotently
INSERT INTO analytics.dim_region(region_code, region_name, country, timezone) VALUES
    ('ON', 'Ontario', 'CA', 'America/Toronto'),
    ('BC', 'British Columbia', 'CA', 'America/Vancouver'),
    ('QC', 'Quebec', 'CA', 'America/Toronto'),
    ('AB', 'Alberta', 'CA', 'America/Edmonton')
ON CONFLICT (region_code) DO UPDATE
    SET region_name = excluded.region_name,
        timezone = excluded.timezone;

INSERT INTO analytics.dim_channel(channel_code, channel_name, channel_group, is_digital) VALUES
    ('WEB', 'Web Banking', 'Digital', true),
    ('MOBILE', 'Mobile App', 'Digital', true),
    ('BRANCH', 'In-Branch Teller', 'Physical', false)
ON CONFLICT (channel_code) DO UPDATE
    SET channel_name = excluded.channel_name,
        channel_group = excluded.channel_group,
        is_digital = excluded.is_digital;

INSERT INTO analytics.schema_versions(schema_version, description) VALUES
    ('1.0.0', 'Initial star schema with dim_customer, dim_account, dim_date, fact_transactions'),
    ('2.0.0', 'Expanded reference dimensions, data profiling, lineage, checkpoints, reconciliation, and analytical views')
ON CONFLICT (schema_version) DO NOTHING;

-- Analytical Views
CREATE OR REPLACE VIEW analytics.monthly_activity AS
SELECT
    date_trunc('month', day::timestamp)::date AS month,
    count(*) AS transaction_count,
    sum(amount_cents) / 100.0 AS transaction_value,
    count(DISTINCT account_id) AS active_accounts,
    count(*) FILTER (WHERE synthetic_fraud) AS synthetic_fraud_count
FROM analytics.fact_transactions
GROUP BY 1;

CREATE OR REPLACE VIEW analytics.regional_exposure AS
SELECT
    r.region_code AS region,
    r.region_name,
    count(DISTINCT c.customer_id) AS customer_count,
    count(DISTINCT a.account_id) AS account_count,
    count(t.transaction_id) AS transactions,
    coalesce(sum(t.amount_cents), 0) / 100.0 AS value,
    round(coalesce(avg(t.amount_cents), 0) / 100.0, 2) AS avg_ticket_cad,
    count(*) FILTER (WHERE t.synthetic_fraud) AS fraud_count,
    round(100.0 * count(*) FILTER (WHERE t.synthetic_fraud) / NULLIF(count(t.transaction_id), 0), 3) AS fraud_rate_pct
FROM analytics.dim_region r
LEFT JOIN analytics.dim_customer c ON c.region = r.region_code
LEFT JOIN analytics.dim_account a ON a.customer_id = c.customer_id
LEFT JOIN analytics.fact_transactions t ON t.account_id = a.account_id
GROUP BY r.region_code, r.region_name
ORDER BY r.region_code;

CREATE OR REPLACE VIEW analytics.data_freshness AS
SELECT
    (SELECT max(day) FROM analytics.fact_transactions) AS latest_transaction_day,
    (SELECT max(completed_at) FROM analytics.pipeline_runs) AS latest_pipeline_run,
    round(extract(epoch FROM (now() - (SELECT max(completed_at) FROM analytics.pipeline_runs))) / 3600.0, 2) AS hours_since_last_run,
    (SELECT count(*) FROM analytics.fact_transactions) AS warehouse_transactions,
    (SELECT coalesce(sum(rejected), 0) FROM analytics.pipeline_runs) AS total_quarantined_rows;

CREATE OR REPLACE VIEW analytics.customer_cohorts AS
WITH customer_first AS (
    SELECT
        a.customer_id,
        date_trunc('month', min(t.day)::timestamp)::date AS cohort_month
    FROM analytics.fact_transactions t
    JOIN analytics.dim_account a USING (account_id)
    GROUP BY a.customer_id
),
monthly_cust AS (
    SELECT DISTINCT
        a.customer_id,
        date_trunc('month', t.day::timestamp)::date AS activity_month,
        sum(t.amount_cents) / 100.0 AS spend_cad
    FROM analytics.fact_transactions t
    JOIN analytics.dim_account a USING (account_id)
    GROUP BY a.customer_id, date_trunc('month', t.day::timestamp)::date
)
SELECT
    cf.cohort_month,
    mc.activity_month,
    ((extract(year FROM mc.activity_month) - extract(year FROM cf.cohort_month)) * 12
     + (extract(month FROM mc.activity_month) - extract(month FROM cf.cohort_month)))::integer AS months_since_cohort,
    count(DISTINCT mc.customer_id) AS active_customers,
    round(sum(mc.spend_cad), 2) AS cohort_value_cad
FROM customer_first cf
JOIN monthly_cust mc USING (customer_id)
GROUP BY cf.cohort_month, mc.activity_month
ORDER BY cf.cohort_month, mc.activity_month;
