# Customer Orders Pipeline — Reference Implementation

## Architecture

## Key Patterns

### 1. Schema Validation with Quarantine
Bad records are written to `quarantine/orders/` instead of failing the DAG. The pipeline processes valid records and surfaces quarantined records for investigation.

From `airflow/dag.py` `validate_and_land()`:
```python
try:
    OrderSchema(**record)
except ValidationError:
    # Write bad record to quarantine (not fail)
    s3.put_object(Bucket=BUCKET, Key=quarantine_key, Body=...)
```

### 2. Auto Loader with Schema Evolution
The `rescuedDataColumn` captures unexpected fields — the pipeline never breaks on schema drift:

```python
.option("cloudFiles.schemaEvolutionMode", "rescue")
.option("rescuedDataColumn", "_rescued_data")
```

New columns landing in `_rescued_data` are visible in Bronze while Silver processes only known columns. You add them to Silver when ready.

### 3. Delta Merge for Silver (Idempotent Upsert)
```python
silver_delta.alias("target").merge(
    silver_df.alias("source"), "target.order_id = source.order_id"
).whenNotMatchedInsertAll().whenMatchedUpdateAll().execute()
```
Running the pipeline twice produces the same result — no duplicate rows.

### 4. dbt with Databricks Unity Catalog
The `profiles.yml` connects dbt directly to Databricks. dbt models are materialized as views (staging) and tables (marts) in Unity Catalog schemas.

### 5. dbt Tests as Data Quality Gate
`dbt test` runs after `dbt run`. If `unique` or `not_null` tests fail on `fact_orders`, the Airflow DAG marks the run as failed and Gold tables are not promoted.

## Handling Schema Changes (Interview Talking Point)

| Scenario | Auto Loader | dbt |
|---|---|---|
| New column appears in JSON | Captured in `_rescued_data` | Ignored until you add to `stg_orders.sql` |
| Column type changes (e.g., int→string) | `schemaEvolutionMode=rescue` preserves original | `stg_orders` CAST handles it |
| Column removed | Bronze keeps it, Silver columns become NULL | dbt references fail — explicit error |
