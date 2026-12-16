CREATE SCHEMA IF NOT EXISTS analytics;
CREATE TABLE IF NOT EXISTS analytics.dim_customer(customer_id bigint PRIMARY KEY, region text NOT NULL CHECK(region IN ('ON','BC','QC','AB')));
CREATE TABLE IF NOT EXISTS analytics.dim_account(account_id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES analytics.dim_customer);
CREATE TABLE IF NOT EXISTS analytics.dim_date(day date PRIMARY KEY);
CREATE TABLE IF NOT EXISTS analytics.fact_transactions(transaction_id bigint PRIMARY KEY, account_id bigint NOT NULL REFERENCES analytics.dim_account, day date NOT NULL REFERENCES analytics.dim_date, amount_cents bigint NOT NULL CHECK(amount_cents>0), currency text NOT NULL CHECK(currency='CAD'), channel text NOT NULL CHECK(channel IN ('WEB','BRANCH','MOBILE')), synthetic_fraud boolean NOT NULL);
CREATE INDEX IF NOT EXISTS fact_transactions_day_idx ON analytics.fact_transactions(day);
CREATE INDEX IF NOT EXISTS fact_transactions_account_idx ON analytics.fact_transactions(account_id);
CREATE TABLE IF NOT EXISTS analytics.pipeline_runs(run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, completed_at timestamptz DEFAULT now(), accepted bigint NOT NULL, rejected bigint NOT NULL);
CREATE TABLE IF NOT EXISTS analytics.quarantine(run_id bigint REFERENCES analytics.pipeline_runs, row_number bigint NOT NULL, reason text NOT NULL, PRIMARY KEY(run_id,row_number));
CREATE OR REPLACE VIEW analytics.monthly_activity AS
SELECT date_trunc('month',day::timestamp)::date AS month, count(*) AS transaction_count, sum(amount_cents)/100.0 AS transaction_value, count(DISTINCT account_id) AS active_accounts, count(*) FILTER (WHERE synthetic_fraud) AS synthetic_fraud_count FROM analytics.fact_transactions GROUP BY 1;
