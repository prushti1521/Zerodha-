-- 1. Monthly growth and cumulative transaction value (CTE + Window Functions).
WITH monthly AS (
    SELECT
        month,
        transaction_count,
        transaction_value,
        active_accounts,
        synthetic_fraud_count,
        lag(transaction_value) OVER (ORDER BY month) AS previous_value,
        sum(transaction_value) OVER (ORDER BY month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_value
    FROM analytics.monthly_activity
)
SELECT
    month,
    transaction_count,
    round(transaction_value, 2) AS transaction_value,
    round(previous_value, 2) AS previous_value,
    round(100.0 * (transaction_value - previous_value) / NULLIF(previous_value, 0), 2) AS growth_pct,
    round(cumulative_value, 2) AS cumulative_value,
    active_accounts,
    synthetic_fraud_count
FROM monthly
ORDER BY month;

-- 2. Regional transaction exposure, fraud rate, and ranking.
SELECT
    region,
    region_name,
    customer_count,
    account_count,
    transactions,
    round(value, 2) AS total_value_cad,
    avg_ticket_cad,
    fraud_count,
    fraud_rate_pct,
    rank() OVER (ORDER BY value DESC) AS region_rank
FROM analytics.regional_exposure
ORDER BY region_rank;

-- 3. Daily rolling 7-day and 30-day volume and spend (including zero-activity days).
WITH daily AS (
    SELECT
        d.day,
        count(t.transaction_id) AS volume,
        coalesce(sum(t.amount_cents), 0) / 100.0 AS daily_value_cad
    FROM analytics.dim_date d
    LEFT JOIN analytics.fact_transactions t USING (day)
    GROUP BY d.day
)
SELECT
    day,
    volume,
    round(daily_value_cad, 2) AS daily_value_cad,
    sum(volume) OVER (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW) AS rolling_7d_volume,
    round(avg(daily_value_cad) OVER (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW), 2) AS rolling_7d_avg_cad,
    round(avg(daily_value_cad) OVER (ORDER BY day RANGE BETWEEN INTERVAL '29 days' PRECEDING AND CURRENT ROW), 2) AS rolling_30d_avg_cad
FROM daily
ORDER BY day;

-- 4. Channel mix and fraud risk monitoring.
SELECT
    ch.channel_code,
    ch.channel_name,
    ch.channel_group,
    count(t.transaction_id) AS transactions,
    round(coalesce(sum(t.amount_cents), 0) / 100.0, 2) AS total_value_cad,
    round(100.0 * count(t.transaction_id) / NULLIF(sum(count(t.transaction_id)) OVER (), 0), 2) AS volume_share_pct,
    count(*) FILTER (WHERE t.synthetic_fraud) AS fraud_count,
    round(100.0 * count(*) FILTER (WHERE t.synthetic_fraud) / NULLIF(count(t.transaction_id), 0), 3) AS fraud_rate_pct
FROM analytics.dim_channel ch
LEFT JOIN analytics.fact_transactions t ON t.channel = ch.channel_code
GROUP BY ch.channel_code, ch.channel_name, ch.channel_group
ORDER BY total_value_cad DESC;

-- 5. Customer cohort retention summary (first 6 months).
WITH cohort_sizes AS (
    SELECT cohort_month, max(active_customers) AS cohort_size
    FROM analytics.customer_cohorts
    WHERE months_since_cohort = 0
    GROUP BY cohort_month
)
SELECT
    cc.cohort_month,
    cs.cohort_size,
    cc.months_since_cohort,
    cc.active_customers,
    round(100.0 * cc.active_customers / NULLIF(cs.cohort_size, 0), 2) AS retention_pct,
    cc.cohort_value_cad
FROM analytics.customer_cohorts cc
JOIN cohort_sizes cs USING (cohort_month)
WHERE cc.months_since_cohort BETWEEN 0 AND 6
ORDER BY cc.cohort_month, cc.months_since_cohort;

-- 6. High-value outlier risk monitoring (transactions > 3x channel mean).
WITH channel_stats AS (
    SELECT
        channel,
        avg(amount_cents) AS mean_cents,
        stddev_pop(amount_cents) AS std_cents
    FROM analytics.fact_transactions
    GROUP BY channel
)
SELECT
    t.transaction_id,
    t.account_id,
    t.day,
    t.channel,
    round(t.amount_cents / 100.0, 2) AS amount_cad,
    round((t.amount_cents - cs.mean_cents) / NULLIF(cs.std_cents, 0), 2) AS z_score,
    t.synthetic_fraud
FROM analytics.fact_transactions t
JOIN channel_stats cs ON cs.channel = t.channel
WHERE t.amount_cents > cs.mean_cents + 3 * coalesce(cs.std_cents, 0)
ORDER BY t.amount_cents DESC
LIMIT 100;
