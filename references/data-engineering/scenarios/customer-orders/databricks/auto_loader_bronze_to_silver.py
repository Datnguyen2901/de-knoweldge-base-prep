# Databricks Notebook: Auto Loader — Bronze → Silver
# Triggered by Airflow via DatabricksRunNowOperator

from pyspark.sql.functions import col, current_timestamp, input_file_name, md5

# ── Config ──────────────────────────────────────────────────────
source_bucket = dbutils.widgets.get("source_bucket")
landing_prefix = dbutils.widgets.get("landing_prefix")

bronze_table = "bronze.orders"
silver_table = "silver.orders"
checkpoint_bronze = "/mnt/checkpoints/bronze_orders"
checkpoint_silver = "/mnt/checkpoints/silver_orders"


# ── Step 1: Auto Loader — Raw JSON → Bronze (immutable) ────────
(spark.readStream
  .format("cloudFiles")
  .option("cloudFiles.format", "json")
  .option("cloudFiles.schemaLocation", "/mnt/schemas/bronze_orders")
  .option("cloudFiles.schemaEvolutionMode", "rescue")
  .option("rescuedDataColumn", "_rescued_data")
  .option("cloudFiles.inferColumnTypes", "true")
  .load(f"s3://{source_bucket}/{landing_prefix}")
  .withColumn("_ingested_at", current_timestamp())
  .withColumn("_source_file", input_file_name())
  .writeStream
  .option("checkpointLocation", checkpoint_bronze)
  .trigger(availableNow=True)
  .toTable(bronze_table))
# ── End Bronze ──────────────────────────────────────────────────


# ── Step 2: Bronze → Silver (clean, dedup, type-cast) ──────────
bronze_df = spark.table(bronze_table)

silver_df = (
    bronze_df
    # Re-cast known types (schema drift captured in _rescued_data)
    .withColumn("amount", col("amount").cast("decimal(12,2)"))
    .withColumn("created_at", col("created_at").cast("timestamp"))
    .withColumn("processed_at", current_timestamp())

    # Deduplicate: keep first occurrence per order_id
    .dropDuplicates(["order_id"])

    # Filter out records flagged by schema validation
    .filter(col("status").isNotNull())

    # Add a deterministic row hash for change detection
    .withColumn("_row_hash", md5(col("order_id").cast("string")))
)

# Merge into Silver (SCD Type 1 — upsert by order_id)
from delta.tables import DeltaTable

silver_delta = DeltaTable.forName(spark, silver_table)

silver_delta.alias("target").merge(
    silver_df.alias("source"),
    "target.order_id = source.order_id",
).whenNotMatchedInsertAll().whenMatchedUpdateAll().execute()
# ── End Silver ──────────────────────────────────────────────────
