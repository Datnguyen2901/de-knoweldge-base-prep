"""
PySpark Interview — Reference Solution
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_date, sum as spark_sum, avg as spark_avg, count

spark = SparkSession.builder.appName("DE-Interview").master("local[*]").getOrCreate()

# Run setup
exec(open('setup.py').read())

# ============================================================
# Q1: Total and average completed amount per user
# ============================================================

q1_result = (
    transactions
    .filter(col("status") == "completed")
    .groupBy("user_id")
    .agg(
        spark_sum("amount").alias("total_amount"),
        spark_avg("amount").alias("avg_amount"),
        count("transaction_id").alias("txn_count")
    )
    .orderBy(col("total_amount").desc())
)

print("=== Q1: Total and Avg per User ===")
q1_result.show()

# ============================================================
# Q2: Q1 2024 revenue per product
# ============================================================

q2_result = (
    transactions
    .withColumn("txn_date", to_date(col("transaction_date"), "yyyy-MM-dd"))
    .filter(
        (col("txn_date") >= "2024-01-01") &
        (col("txn_date") <= "2024-03-31")
    )
    .groupBy("product")
    .agg(spark_sum("amount").alias("q1_total"))
    .orderBy(col("q1_total").desc())
)

print("=== Q2: Q1 2024 Revenue per Product ===")
q2_result.show()

# ============================================================
# Q3: groupBy().agg() vs pivot()
# ============================================================

"""
groupBy().agg():
- Aggregates rows within groups into summary statistics (sum, avg, count, max, etc.).
- Output: one row per group with aggregate columns.
- Use when: you need metrics like "total revenue per product" or "average order size per user".

pivot():
- Rotates group values into separate columns (transposes group values into the schema).
- Usually chained after groupBy(): df.groupBy("A").pivot("B").agg(sum("C"))
- Output: one row per pivot-key group, with one column per distinct value of the pivoted column.
- Use when: you need a crosstab/matrix view, e.g., "revenue per product per month" where months become columns.

Example:
  # groupBy().agg() → long format
  product | month | revenue
  Widget-A| Jan   | 1000
  Widget-A| Feb   | 1500

  # pivot() → wide format
  product | Jan | Feb
  Widget-A| 1000| 1500
"""

# Example pivot
print("=== Q3: Pivot Example ===")
pivot_example = (
    transactions
    .withColumn("txn_date", to_date(col("transaction_date"), "yyyy-MM-dd"))
    .withColumn("month", date_format(col("txn_date"), "yyyy-MM"))
    .filter(col("status") == "completed")
    .groupBy("product")
    .pivot("month")
    .agg(spark_sum("amount"))
)
pivot_example.show()

# Show query plan
print("=== Query Plan for Q1 ===")
q1_result.explain()
