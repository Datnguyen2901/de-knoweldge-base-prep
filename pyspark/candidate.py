"""
PySpark Interview — Candidate Template
Fill in your solutions below.
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *

from pyspark.setup import transactions

spark = SparkSession.builder.appName("DE-Interview").master("local[*]").getOrCreate()

# Run setup first to create the 'transactions' DataFrame
exec(open("setup.py").read())

# ============================================================
# Q1: Total and average completed amount per user
# ============================================================
# TODO: filter status='completed', groupby user_id, agg sum+avg
completed_txn = transactions.where(col("status") == "completed")
q1_agg = completed_txn.groupBy("user_id").agg(
    sum("amount").alias("total_amount"), avg("amount").alias("avg_amount")
)

q1_result = q1_agg.select("user_id", "total_amount", "avg_amount")

print("=== Q1: Total and Avg per User ===")
q1_result.show()

# ============================================================
# Q2: Convert date string to Date, filter Q1 2024, sum per product
# ============================================================
# TODO: use to_date(), filter between '2024-01-01' and '2024-03-31', groupby product
q1_txn = transactions.where(
    (col("transaction_date") >= "2024-01-01") & (col("transaction_date") < "2024-04-01")
).withColumn("transaction_date", to_date(col("transaction_date")))
q2_result = (
    q2_txn.groupBy("product")
    .agg(sum("amount").alias("q1_total"))
    .select("product", "q1_total")
)

print("=== Q2: Q1 2024 Revenue per Product ===")
q2_result.show()

# ============================================================
# Q3: Conceptual
# What is the difference between groupBy().agg() and pivot()?
# When would you use one over the other?
# TODO: write your answer as a comment or print statement

"""
groupBy().agg(): group multiple rows into separate group, aggregate multiple columns within rows of each group
pivot(): split a column's values into separate corresponding columns

"""
