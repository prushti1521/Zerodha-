-- Source-to-KPI Reconciliation Queries for Power BI Validation
-- Run against PostgreSQL `analytics` schema and compare against Power BI KPI cards.

-- 1. Executive KPI totals
SELECT
    count(*) AS transaction_count,
    round(coalesce(sum(amount_cents), 0) / 100.0, 2) AS transaction_value_cad,
    round(coalesce(avg(amount_cents), 0) / 100.0, 2) AS avg_ticket_cad,
    count(DISTINCT account_id) AS active_accounts,
    count(*) FILTER (WHERE synthetic_fraud) AS synthetic_fraud_count,
    round(100.0 * count(*) FILTER (WHERE synthetic_fraud) / NULLIF(count(*), 0), 3) AS synthetic_fraud_rate_pct
FROM analytics.fact_transactions;

-- 2. Regional reconciliation
SELECT
    region,
    transactions,
    round(value, 2) AS transaction_value_cad,
    fraud_count,
    fraud_rate_pct
FROM analytics.regional_exposure
ORDER BY region;

-- 3. Channel reconciliation
SELECT
    channel,
    count(*) AS transactions,
    round(sum(amount_cents) / 100.0, 2) AS transaction_value_cad
FROM analytics.fact_transactions
GROUP BY channel
ORDER BY channel;

-- 4. Latest ETL reconciliation status
SELECT run_id, source_total_cents, warehouse_total_cents, source_row_count, warehouse_row_count, status
FROM analytics.reconciliation_log
ORDER BY run_id DESC
LIMIT 10;
