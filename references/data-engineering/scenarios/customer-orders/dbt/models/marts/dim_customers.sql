-- dim_customers.sql
-- SCD Type 2: track customer attribute changes over time

WITH customer_orders AS (
    SELECT
        customer_id,
        MIN(created_at) AS first_order_date,
        MAX(created_at) AS last_order_date
    FROM {{ ref('stg_orders') }}
    GROUP BY 1
)

SELECT
    c.customer_id,
    c.first_order_date,
    c.last_order_date,
    CURRENT_TIMESTAMP AS dbt_updated_at,
    '9999-12-31'::timestamp AS dbt_valid_to,  -- sentinel for "current"
    TRUE AS is_current
FROM customer_orders c
