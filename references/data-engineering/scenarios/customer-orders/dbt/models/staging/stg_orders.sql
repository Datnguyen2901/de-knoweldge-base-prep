-- stg_orders.sql
-- Source: Silver cleaned orders from Databricks Auto Loader

SELECT
    order_id,
    customer_id,
    product_id,
    CAST(amount AS decimal(12,2)) AS amount,
    currency,
    status,
    CAST(created_at AS timestamp) AS created_at,
    CAST(processed_at AS timestamp) AS processed_at
FROM {{ source('databricks', 'silver_orders') }}
WHERE status IS NOT NULL
