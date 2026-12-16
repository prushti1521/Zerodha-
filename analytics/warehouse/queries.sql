-- Monthly growth in transaction value.
WITH monthly AS (SELECT *, lag(transaction_value) OVER (ORDER BY month) AS previous_value FROM analytics.monthly_activity)
SELECT *, 100*(transaction_value-previous_value)/NULLIF(previous_value,0) AS growth_pct FROM monthly ORDER BY month;
-- Regional transaction exposure and ranking.
SELECT c.region, sum(t.amount_cents)/100.0 AS total_value, rank() OVER(ORDER BY sum(t.amount_cents) DESC) AS region_rank FROM analytics.fact_transactions t JOIN analytics.dim_account a USING(account_id) JOIN analytics.dim_customer c USING(customer_id) GROUP BY c.region;
-- Daily rolling seven-calendar-day volume (including days without activity).
WITH daily AS (SELECT d.day,count(t.transaction_id) AS volume FROM analytics.dim_date d LEFT JOIN analytics.fact_transactions t USING(day) GROUP BY d.day)
SELECT day,volume,sum(volume) OVER(ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW) AS rolling_volume FROM daily;
