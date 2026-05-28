-- fact_orders.sql
-- Transaction-level fact table for BI reporting

WITH orders AS (
    SELECT
        order_id,
        customer_id,
        product_id,
        amount,
        currency,
        status,
        created_at
    FROM {{ ref('stg_orders') }}
),

-- Snapshot exchange rates (simplified: hardcoded for illustration)
exchange_rates AS (
    SELECT 'USD' AS currency, 1.0 AS rate_to_aud
    UNION ALL SELECT 'SGD', 1.14
    UNION ALL SELECT 'EUR', 1.63
    UNION ALL SELECT 'GBP', 1.91
)

SELECT
    o.order_id,
    o.customer_id,
    o.product_id,
    o.amount,
    o.currency,
    o.amount * COALESCE(e.rate_to_aud, 1.0) AS amount_aud,
    o.status,
    o.created_at AS order_date,
    DATE_TRUNC('day', o.created_at) AS order_day_id
FROM orders o
LEFT JOIN exchange_rates e ON o.currency = e.currency
