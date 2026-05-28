# Phase 1 Quiz — Data Engineering Senior-Level Model Answers

## Q1: DAG vs Task, Classic vs TaskFlow API

**Senior answer:**

A **DAG** defines the **orchestration graph** — task dependencies, schedule, catchup, retry policies. A **Task** is a single unit of work backed by an **Operator** (PythonOperator, BashOperator, S3KeySensor, etc.).

**Classic API:**
```python
from airflow import DAG
from airflow.operators.python import PythonOperator

with DAG(dag_id="my_dag", ...) as dag:
    def extract():
        return {"data": [1, 2, 3]}

    def transform(data):
        return [x * 2 for x in data]

    extract_task = PythonOperator(task_id="extract", python_callable=extract)
    transform_task = PythonOperator(
        task_id="transform", python_callable=transform
    )
    extract_task >> transform_task
    # XCom: need to push/pull explicitly via ti.xcom_push
```

**TaskFlow API (Python 3.9+):**
```python
from airflow.decorators import dag, task

@dag(schedule="@daily", ...)
def my_dag():
    @task
    def extract():
        return {"data": [1, 2, 3]}

    @task
    def transform(data: dict):
        return [x * 2 for x in data["data"]]

    transform(extract())

my_dag()
```

Key TaskFlow advantages:
- XCom is **invisible** — return values are auto-serialized/deserialized
- Dependencies are **passed as function arguments** (no `>>` operators)
- The DAG is a **callable function**, not a context manager
- Type hints are respected for serialization

## Q2: dbt model vs source vs ref

**Senior answer:**

| Concept | What it is | Usage |
|---|---|---|
| `source` | A raw table loaded by an EL tool (Fivetran, Airbyte, custom loader), **not created by dbt** | `{{ source('stripe', 'charges') }}` — can define freshness thresholds |
| `model` | A `.sql` file that **dbt materializes** (table, view, incremental, ephemeral) | `SELECT ... FROM {{ ref('stripe_charges') }}` |
| `ref` | References **another dbt model** — auto-resolves schema/table name and builds the DAG | `{{ ref('stripe_charges') }}` — upstream dependency |

`source()` → raw data you didn't create. `ref()` → another model you own. The `ref()` function is what enables dbt to build the **lineage graph** for impact analysis and incremental runs.

```sql
-- sources.yml
sources:
  - name: stripe
    tables:
      - name: charges
        freshness:
          error_after: {count: 1, period: day}

-- models/stg_stripe_charges.sql
WITH source AS (
    SELECT * FROM {{ source('stripe', 'charges') }}
)
SELECT id, amount, created_at, status FROM source

-- models/dim_customers.sql
SELECT
    c.id,
    SUM(c.amount) AS lifetime_value
FROM {{ ref('stg_stripe_charges') }} c
GROUP BY 1
```

## Q3: Medallion Architecture

**Senior answer:**

| Layer | Quality | Storage | Purpose |
|---|---|---|---|
| **Bronze** | Raw, immutable, append-only | Parquet/Delta — no transformations | Source of truth. Point-in-time reproduction. Audit trail. |
| **Silver** | Cleaned, deduplicated, validated | Delta — Z-order by high-cardinality keys | Self-serve analytics. Ad-hoc queries. Feature engineering. |
| **Gold** | Aggregated, business-logic applied | Delta — Star schema (dim + fact) | BI dashboards. Executive reporting. Customer-facing metrics. |

**Why Bronze is immutable:**
- Enables **time-travel** — querying data as it existed at any point in time
- **Reprocessing** — if a Silver/Gold transformation has a bug, you re-run from Bronze without re-ingesting from source
- **Compliance** — satisfies audit requirements for raw data retention (e.g., CPS230, SOC2)

```python
# Auto Loader — streaming ingestion into Bronze
(spark.readStream
  .format("cloudFiles")
  .option("cloudFiles.format", "json")
  .load(raw_path)
  .writeStream
  .option("checkpointLocation", bronze_checkpoint)
  .trigger(availableNow=True)
  .toTable("bronze_events"))
```

## Q4: Glue DynamicFrame vs Spark DataFrame, when to choose Glue

**Senior answer:**

| | DynamicFrame | Spark DataFrame |
|---|---|---|
| Schema | Schema-on-read, handles mixed types | Strict schema, typed |
| Performance | Slower (schema inference overhead) | Faster (optimized execution) |
| Code | Glue-specific methods (`resolveChoice`, `ApplyMapping`) | Standard Spark SQL/DataFrame API |
| State | Glue Job Bookmarks (track processed files) | Not built-in |

**DynamicFrame special methods:**
- `resolveChoice()` — handles ambiguous column types (e.g., column has both int and string)
- `ApplyMapping` — rename + cast in a single step
- `Relationalize` — flattens nested JSON into normalized tables (good for event data)

**When to choose Glue over EMR:**

| Factor | Glue | EMR |
|---|---|---|
| Management | Serverless — no cluster to manage | Must provision, scale, terminate cluster |
| Pricing | Per DPU-second (min 10 min) | Per EC2 instance-hour (min 1 hour) |
| Tuning | Limited (worker type, max concurrency) | Full control (Spark config, instance types, spot) |
| Best for | Ad-hoc ETL, schema-flexible data, JSON/nested | Large-scale ML training, custom Spark pipelines, long-running jobs |

## Q5: Airflow retry — skip re-download on task failure

**Senior answer:**

**Pattern: External storage + file existence check**

```python
from airflow.decorators import task
from airflow.providers.amazon.aws.hooks.s3 import S3Hook
import hashlib

SOURCE_URL = "https://example.com/large-file.csv"
BUCKET = "my-data-lake"
FILE_KEY = "raw/daily/file.csv"  # deterministic key based on content, not source URL

@task
def download_to_s3():
    hook = S3Hook()
    if hook.check_for_key(FILE_KEY, bucket_name=BUCKET):
        print(f"file already exists: s3://{BUCKET}/{FILE_KEY}")
        return FILE_KEY

    data = requests.get(SOURCE_URL).content
    hook.load_bytes(data, FILE_KEY, bucket_name=BUCKET, replace=True)
    return FILE_KEY

@task
def process(file_key: str):
    hook = S3Hook()
    data = hook.read_key(file_key, bucket_name=BUCKET)
    # ... processing logic ...

with DAG(...) as dag:
    file_key = download_to_s3()
    process(file_key)
```

**Key points:**
- Store the downloaded file in **S3/GCS/ADLS** with a **deterministic key**
- The download task is **idempotent** — if the file exists, skip
- The process task reads from storage on every retry — no re-download
- For Airflow-only (no cloud): use `LocalFilesystem` + `ShortCircuitOperator` + `previous_ti.xcom_pull`
