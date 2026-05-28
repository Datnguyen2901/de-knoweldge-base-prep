-- dim_products.sql
-- Product dimension sourced from Silver product catalog

WITH products AS (
    SELECT DISTINCT product_id
    FROM {{ ref('stg_orders') }}
)

SELECT
    product_id,
    -- Future: join to product master for name, category, price
    CURRENT_TIMESTAMP AS dbt_loaded_at
FROM products
