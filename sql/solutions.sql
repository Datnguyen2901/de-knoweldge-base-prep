-- ============================================================
-- SQL Coding Interview — Reference Solutions
-- ============================================================

-- ----------------------------------------------------------
-- Q1: Top 3 users by total completed transaction amount
--     in the last 30 days (from CURRENT_DATE)
-- ----------------------------------------------------------

-- Standard SQL / PostgreSQL / SQLite / SparkSQL
SELECT
  user_id,
  SUM(amount) AS total_amount
FROM transactions
WHERE status = 'completed'
  AND transaction_date >= DATE('now', '-30 days')   -- SQLite syntax
GROUP BY user_id
ORDER BY total_amount DESC
LIMIT 3;

-- BigQuery
-- SELECT
--   user_id,
--   SUM(amount) AS total_amount
-- FROM transactions
-- WHERE status = 'completed'
--   AND transaction_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
-- GROUP BY user_id
-- ORDER BY total_amount DESC
-- LIMIT 3;

-- Snowflake
-- SELECT
--   user_id,
--   SUM(amount) AS total_amount
-- FROM transactions
-- WHERE status = 'completed'
--   AND transaction_date >= DATEADD(day, -30, CURRENT_DATE)
-- GROUP BY user_id
-- ORDER BY total_amount DESC
-- LIMIT 3;

-- ----------------------------------------------------------
-- Q2: Most recent completed transaction per user
-- ----------------------------------------------------------

WITH ranked AS (
  SELECT
    user_id,
    transaction_id,
    amount,
    transaction_date,
    ROW_NUMBER() OVER (
      PARTITION BY user_id
      ORDER BY transaction_date DESC, transaction_id DESC
    ) AS rn
  FROM transactions
  WHERE status = 'completed'
)
SELECT
  user_id,
  transaction_id,
  amount,
  transaction_date
FROM ranked
WHERE rn = 1;

-- Alternative using a correlated subquery (works everywhere, less performant)
-- SELECT t.*
-- FROM transactions t
-- WHERE status = 'completed'
--   AND transaction_date = (
--     SELECT MAX(transaction_date)
--     FROM transactions t2
--     WHERE t2.user_id = t.user_id
--       AND t2.status = 'completed'
--   );
