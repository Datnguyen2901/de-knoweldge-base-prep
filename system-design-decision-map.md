# 🗺️ Data Engineering System Design Decision Map

A **domain-agnostic, vendor-neutral** checklist for any data engineering system design interview. Use this for fintech, e-commerce, healthcare, IoT, social media, or any data-intensive system.

---

## 📋 Interview Flow Overview

```
Start Interview
    ↓
1. Requirements Gathering (3-5 min)
    ↓
2. Scale Estimation (2-3 min)
    ↓
3. High-Level Architecture (5-8 min)
    ↓
4. Deep-Dive Rounds (10-15 min)
    │   ├─ Ingestion
    │   ├─ Storage
    │   ├─ Processing
    │   ├─ API / Serving
    │   ├─ Data Modeling
    │   └─ Quality & Governance
    ↓
5. Trade-off Analysis (3-5 min)
    ↓
6. Operational Rigor (3-5 min)
    ↓
7. Future Evolution (2-3 min)
    ↓
Wrap-up
```

---

## Phase 1: Requirements Gathering (3-5 min)

**Ask about these 5 dimensions BEFORE you design anything:**

- [ ] **Scale:** TPS/QPS, DAU/MAU, data volume (GB/TB/PB), peak vs baseline ratio
- [ ] **SLAs:** Latency tiers (online/near-RT/batch), availability %, hard deadlines, consistency requirements
- [ ] **Sources:** OLTP databases, APIs, IoT devices, mobile apps, third-party feeds — formats, frequency, CDC available?
- [ ] **Compliance:** Data residency, PII/PHI handling, audit trails, retention policies (e.g., GDPR, HIPAA, SOX)
- [ ] **Team & Constraints:** Team size, SRE presence, budget, cloud provider lock-in, managed vs self-hosted preference

### 🚩 Red Flag
Jumping straight to specific technologies ("I'll use Kafka and Spark") without understanding the problem.

### ✅ Green Flag
"Before I design, let me clarify: What are the latency requirements? Do we need sub-second responses or is hourly batch sufficient? What's the peak volume? Are there compliance constraints like data residency or PII handling?"

### 💡 Pro Tip
If the interviewer is vague, make reasonable assumptions and **state them explicitly**: *"I'm assuming 1,000 TPS peak based on 100K DAU. I'll note this assumption and adjust if needed."*

### Domain Adaptation Examples

| Domain | Key Questions to Ask |
|--------|----------------------|
| **E-commerce** | Peak during sales events (Black Friday), cart abandonment tracking, inventory sync |
| **Healthcare** | HIPAA compliance, PHI de-identification, patient consent workflows, audit trails |
| **IoT** | Device count, message frequency, offline buffering, edge computing needs |
| **Social Media** | Content moderation latency, viral content spikes, user-generated content volume |
| **Fintech** | Regulatory reporting deadlines, fraud detection SLA, transaction immutability |
| **Gaming** | Matchmaking latency, player state persistence, real-time leaderboards |

---

## Phase 2: Scale Estimation (2-3 min)

Do back-of-envelope math. Show you can reason about magnitude.

| Metric | Formula | Example |
|--------|---------|---------|
| **Peak Throughput** | `DAU × actions/day ÷ 86,400 × peak multiplier (2–3×)` | 100K DAU × 10 actions ÷ 86,400 × 2.5 = ~290 TPS |
| **Daily Data Volume** | `TPS × payload size × seconds/day` | 1,000 TPS × 2 KB × 86,400 = ~165 GB/day |
| **Annual Storage (raw)** | `Daily × 365 ÷ compression ratio` | 165 GB × 365 ÷ 4 (Parquet) = ~15 TB/year |
| **Network Bandwidth** | `Peak TPS × payload × 8 bits` | 2,000 × 2 KB × 8 = 32 Mbps |
| **Concurrent Processing** | `Peak TPS × processing time per event` | 2,000 × 50ms = 100 workers |
| **Read QPS (API)** | `MAU × reads/day ÷ 86,400 × peak` | 1M MAU × 20 reads ÷ 86,400 × 3 = ~700 QPS |

### 🚩 Red Flag
Not doing any math. Saying "a lot of data" or "millions of users" without quantifying.

### ✅ Green Flag
"At 2,000 TPS with 2KB payloads, we're looking at 4 MB/s peak — well within the capacity of modern systems. Annually that's roughly 120 TB raw, ~30 TB compressed with Parquet. This is medium scale, not internet-scale."

---

## Phase 3: High-Level Architecture (5-8 min)

Draw the end-to-end. Label latency tiers. Separate hot from cold.

```
┌─────────────────────────────────────────────────────────────┐
│                        DATA SOURCES                           │
│  OLTP DBs    APIs    IoT/Mobile    Event Streams    Files   │
└──────────────────────┬────────────────────────────────────────┘
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐
   │   CDC    │  │  API GW  │  │  Message │
   │ Debezium │  │  /Push   │  │  Queue   │
   └────┬─────┘  └────┬─────┘  └────┬─────┘
        └─────────────┴─────────────┘
                      │
    ┌─────────────────┼─────────────────┐
    │                 │                 │
    ▼                 ▼                 ▼
┌──────────┐   ┌──────────┐   ┌──────────┐
│  HOT     │   │  WARM    │   │  COLD    │
│ < 100ms  │   │ Seconds  │   │ Hours    │
│ Sync API │   │ Stream   │   │ Batch    │
│ Cache    │   │ Process  │   │ ETL/ELT  │
└────┬─────┘   └────┬─────┘   └────┬─────┘
     │              │              │
     ▼              ▼              ▼
┌──────────┐   ┌──────────┐   ┌──────────┐
│  Hot     │   │  Warm    │   │  Cold    │
│ Storage  │   │ Storage  │   │ Storage  │
│(KV cache)│   │(Lake)    │   │(Warehouse)│
└──────────┘   └──────────┘   └────┬─────┘
                                  │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
              ┌──────────┐   ┌──────────┐   ┌──────────┐
              │    BI    │   │ Notebooks│   │  Export  │
              │ Looker   │   │ Jupyter  │   │ Reports  │
              │ Tableau  │   │ Databricks│  │  APIs    │
              └──────────┘   └──────────┘   └──────────┘
```

**Checklist:**
- [ ] Draw **all data sources** relevant to the use case
- [ ] Draw **ingestion layer** (CDC, API gateway, message queue)
- [ ] Draw **3 latency tiers** with explicit labels and SLA numbers
- [ ] Draw **storage per tier** (cache, lake, warehouse)
- [ ] Draw **serving layer** (BI, notebooks, exports, APIs)
- [ ] Draw **governance** (encryption, catalog, lineage, masking)
- [ ] Draw **data flow arrows** — show which data goes where

### Latency Tiers (Generic)

| Tier | Latency | Use Cases | Pattern |
|------|---------|-----------|---------|
| **Online** | < 100ms | Real-time decisions, user-facing queries | Sync API + cache, no retries |
| **Near Real-Time** | Seconds–minutes | Alerts, operational dashboards, feature updates | Stream processing |
| **Batch** | Hours | Analytics, reporting, ML training, backups | Scheduled ETL/ELT |

### 🚩 Red Flag
Mixing hot and cold paths in one pipeline. Using batch tools for online latency requirements.

### ✅ Green Flag
"User-facing queries need sub-100ms latency, so they hit a pre-computed cache. Analytics can tolerate 5-minute delay, so they go through stream processing. The daily business report only needs hourly freshness, so it's batch ELT."

---

## Phase 4: Deep-Dive Rounds (10-15 min)

The interviewer will pick 2-3 components. Be ready to defend every box you drew. This section contains **interview-ready answers** — not just questions.

---

### 4A. Ingestion

**Interviewer Question:** *"How do you get data from the OLTP database into the analytics platform? What if the schema changes?"*

**How to Answer:**
> "I prefer CDC (Change Data Capture) over polling. Polling creates load on the source DB and misses deletes. CDC streams every INSERT, UPDATE, DELETE as an event. If CDC isn't available, I'd use a message queue API or a time-based incremental extract with a watermark column (e.g., `updated_at`).
>
> For schema changes, I use a **schema registry** (e.g., Confluent Schema Registry). Producers register schemas with BACKWARD compatibility — meaning new fields must be optional. If a breaking change happens, the pipeline fails fast instead of silently corrupting data. I also run a Great Expectations or dbt schema check at ingestion time."

**Key Points:**
- **CDC > Polling:** Debezium, AWS DMS, Azure Data Factory CDC. Polling wastes resources and doesn't capture deletes.
- **Exactly-Once vs At-Least-Once:** For financial/transactional data, exactly-once via idempotent producers + transactional writes. For logs/metrics, at-least-once + dedup downstream is fine.
- **Partitioning:** Partition by entity ID if ordering matters (e.g., user events). Use round-robin or hash if pure throughput is the goal.
- **Backpressure:** Buffer in Kafka (increase retention), scale consumers horizontally, or apply backpressure to the producer (stop accepting writes temporarily). Never silently drop data.

**Decision Matrix:**

| Scenario | Pattern |
|----------|---------|
| Need strict ordering per entity | Partition by entity ID |
| Maximize throughput, no ordering | Round-robin or hash partitioning |
| Exactly-once required | Transactional producers + idempotent consumers |
| At-least-once acceptable | Simple consumers + deduplication downstream |
| Schema evolution expected | Schema registry with BACKWARD compatibility |

---

### 4B. Storage Selection

**Interviewer Question:** *"Why did you choose [X] for hot storage and [Y] for the warehouse? What if you need to reprocess last month's data?"*

**How to Answer:**
> "Hot storage needs sub-millisecond latency, so I use an in-memory KV store (Redis, Memcached, or a managed equivalent). It holds pre-computed aggregates and feature vectors for real-time serving. It's eventually consistent and purely a cache — the immutable event log in the lake is the source of truth.
>
> For the warehouse, I chose a columnar MPP engine because our use case is analytical aggregations over billions of rows, not OLTP point lookups. If I need to reprocess last month, the raw Bronze layer in the data lake (Parquet/Avro with Delta/Iceberg) retains immutable snapshots. I can replay the raw events through the Silver/Gold dbt transformations without re-extracting from source."

**Key Points:**
- **Hot = Cache, Not Truth:** Cache accelerates reads but is ephemeral. Lake/Warehouse holds the immutable truth.
- **Time Travel:** Delta Lake and Iceberg support snapshot-based time travel. You can query `SELECT * FROM table TIMESTAMP AS OF '2024-05-01'` without a separate backup.
- **Partitioning Strategy:** Partition by `date` + `hour` for time-series queries. Partition by `region` if queries are geo-filtered. Don't over-partition (partitions < 1GB each cause metadata overhead).
- **Small File Problem:** Too many tiny files in a partition kills read performance. Fix with periodic compaction (Delta `OPTIMIZE`, Iceberg `rewrite_data_files`).

**Decision Matrix:**

| Need | Technology Category |
|------|---------------------|
| Sub-millisecond point reads | In-memory cache (Redis, Memcached) |
| Millisecond range queries | Document store (MongoDB, DynamoDB) |
| ACID on object storage | Lake table format (Delta, Iceberg, Hudi) |
| Time travel / audit | Delta Lake snapshots / Iceberg history |
| Ad-hoc analytics at scale | Cloud warehouse (Snowflake, BigQuery, Redshift) |
| Petabyte archive, rare access | Object storage archive tier (S3 Glacier, Azure Archive) |

---

### 4C. Processing

**Interviewer Question:** *"How do you handle late-arriving data in your stream processing? What about joining a stream with a slowly changing dimension table?"*

**How to Answer:**
> "Late arrivals are handled with **watermarks** and **allowed lateness**. I set an event-time watermark at, say, 5 minutes past the window end. Events arriving within that grace period update the window. Events arriving later go to a side output (late-data stream) for manual reconciliation or a separate batch backfill job.
>
> For stream-table joins, I use a **lookup join** pattern. The stream enriches events by querying the latest version of the dimension table (cached in Redis or broadcast in Flink). For slowly changing dimensions (SCD Type 2), the stream processor maintains a stateful copy of the dimension table and uses event timestamps to pick the correct historical version."

**Key Points:**
- **Watermarks:** Bound on out-of-orderness. Events before the watermark are considered complete. Windows trigger based on watermark, not wall-clock time.
- **Stateful Processing:** Use keyed state (e.g., Flink `ValueState`) for aggregations over sessions or user journeys. State must be checkpointed to durable storage (S3, HDFS) for recovery.
- **Stream-Stream Join:** Requires buffering both sides. Use time-bounded windows (e.g., 1-hour Tumble Window) and co-partition if possible (same key on both streams).
- **Idempotency in Streams:** Use deterministic processing (no `NOW()`, no `RAND()`) and idempotent sinks (UPSERT on a unique key, or overwrite partition).

**Decision Matrix:**

| Need | Engine Category |
|------|----------------|
| True streaming, event time, stateful | Flink, Kafka Streams |
| Unified batch + streaming, simpler ops | Spark Structured Streaming |
| Lightweight, embedded streaming | Kafka Streams, ksqlDB |
| SQL-first transformations | dbt, BigQuery SQL, Snowflake |
| Complex UDFs, ML integration | Spark, Dask, Ray |

---

### 4D. API / Serving Design

**Interviewer Question:** *"Design the API that serves the real-time dashboard. What happens if the database is slow?"*

**How to Answer:**
> "The API serves pre-computed aggregates from a cache (Redis), not from the warehouse directly. This guarantees sub-100ms p99 latency.
>
> **Request:** `GET /v1/metrics/{entity_id}?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
> **Response:** `{ 'entity_id': '123', 'metrics': { 'total_views': 15000, 'avg_duration_sec': 45.2 }, 'cached_at': '2024-05-26T10:00:00Z' }`
>
> If the cache is cold or the DB is slow:
> 1. **Circuit breaker:** After 3 consecutive timeouts (> 200ms), the breaker opens.
> 2. **Fallback:** Return `stale` data with a `cache_status: STALE` flag, or return default zeros if no data exists.
> 3. **Client timeout:** 150ms. Server timeout: 100ms. If the server can't respond in 100ms, it stops trying and triggers the fallback.
> 4. **Idempotency:** `Idempotency-Key` header ensures retry storms don't create duplicate work."

**Key Points:**
- **Never Retry Sync APIs:** Retries multiply latency. Use circuit breaker + fallback only.
- **Cache-Aside vs Read-Through:** Cache-Aside (application manages cache) gives more control. Read-Through (cache fetches from DB) is simpler but harder to debug.
- **Rate Limiting:** Token bucket for burst tolerance. Sliding window for stricter enforcement.
- **Versioning:** URL path (`/v1/`) is simplest. Header versioning (`Accept-Version: v1`) is cleaner but requires client discipline.

**🚩 Red Flag:** "The API returns JSON." That's not API design. What's the schema? Error contract? Retry policy?

**✅ Green Flag:** "The API uses gRPC with Protobuf for sub-100ms latency. Request: {user_id, entity_id, timestamp}. Response: {status: SUCCESS|FAILURE|PENDING, score: float, version: string}. Idempotency-Key header prevents duplicates. Circuit breaker opens after 5 errors in 30s, fallback returns cached result or default value."

---

### 4E. Data Modeling

**Interviewer Question:** *"Walk me through your data model from raw ingestion to the final report. How do you handle schema evolution?"*

**How to Answer:**
> "I use a **Medallion Architecture** with three layers:
>
> **Bronze (Raw):** Immutable event log in Parquet/Avro on object storage. Partitioned by `ingestion_date`. Schema is whatever the producer sent — no transformations, no rejects. This is the **source of truth**.
>
> **Silver (Cleaned):** dbt models apply standardization: snake_case columns, type casting, deduplication via `ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC)`, PII masking (e.g., `SHA256(email)`), and referential integrity checks. Schema here is enforced — bad rows go to a quarantine table.
>
> **Gold (Marts):** Business-friendly tables. A **star schema** for BI (`fact_transactions`, `dim_users`, `dim_products`). An **OBT** (One Big Table) for ad-hoc exploration where analysts don't want to join. A dedicated **regulatory report table** with exact precision and audit columns.
>
> **Schema Evolution:** New columns are added as nullable with defaults. Breaking changes (rename, drop, type change) require a **dbt model version bump** and a backfill job. The schema registry enforces backward compatibility on the ingestion side."

**Key Points:**
- **Bronze = Immutable:** Never UPDATE or DELETE Bronze data. If you need to correct data, write a correction record and handle it in Silver.
- **Surrogate Keys:** Use `HASH(id, source_system)` or auto-incrementing SKs in the warehouse. Don't use business keys as primary keys (they can change or collide across sources).
- **SCD Type 2:** For dimension tables that change over time, add `valid_from`, `valid_to`, `is_current` columns. Track history for audit and point-in-time analysis.
- **Partitioning Best Practice:** Partition by the column most commonly filtered in `WHERE` clauses. Time-based for event data. Region-based for geo-sharded data.

**Decision Matrix:**

| Use Case | Model |
|----------|-------|
| Standard BI reporting | Star schema (facts + dimensions) |
| Many sources, audit-heavy, historical tracking | Data Vault (hubs, links, satellites) |
| Ad-hoc exploration, wide analytical queries | OBT (One Big Table) |
| Real-time serving, ML inference | Key-value / wide-column (entity-centric) |
| Time-series analytics | Time-partitioned, sorted by timestamp |

---

### 4F. Quality & Governance

**Interviewer Question:** *"How do you ensure data quality? What happens when a dbt test fails at 3 AM?"*

**How to Answer:**
> "I define four SLIs and catch issues at three layers:
>
> **SLIs:**
> 1. **Freshness:** 99% of marts updated within 1 hour of raw data arrival.
> 2. **Completeness:** 99.9% of expected rows present (compared to source system counts).
> 3. **Accuracy:** Key metrics (e.g., revenue) match within 0.1% of the source-of-truth system.
> 4. **Schema Validity:** 100% of incoming data matches the registered schema.
>
> **Quality Layers:**
> 1. **Ingestion:** Great Expectations validates schema, nulls, and ranges before Bronze write.
> 2. **Transformation:** dbt tests (`not_null`, `unique`, `accepted_values`, `relationships`) run on every PR and in CI.
> 3. **Anomaly Detection:** A tool like Monte Carlo or Soda checks distribution drift weekly (e.g., avg transaction amount shouldn't drop 50% overnight).
>
> **Failure at 3 AM:**
> The dbt test failure blocks downstream marts via Airflow `trigger_rule=all_success`. PagerDuty alerts the on-call engineer. The `dbt test` output shows exactly which table/row failed. If it's a source data bug, I notify the source team and use the previous day's partition as a temporary fallback for critical dashboards."

**Key Points:**
- **Fail Fast:** Block downstream pipelines on test failure. Don't propagate bad data.
- **Observability:** Every quality check must emit a metric. "0 failed tests" is a metric you alert on.
- **Data Contracts:** Upstream teams commit to schema + volume SLAs. If they break the contract, the pipeline stops, and they get the alert — not the data team.
- **Lineage:** DataHub / OpenLineage tracks every transformation. When a test fails, you can trace exactly which downstream dashboards are affected.

**✅ Green Flag:** "Freshness SLI: 99% of marts updated within SLA. Completeness: 99.9% of expected rows. We use dbt tests for schema constraints and an anomaly detection tool for distribution drift. All transformations are versioned in git with lineage tracked from raw to mart."

---

## Appendix: Data Ingestion Patterns — Interview Q&A

A complete guide to handling **Full, Incremental, CDC, SCD Type 2, Snapshot, and Streaming** data in system design interviews.

---

### Pattern 1: Full Load

**Interviewer Question:** *"When would you use a full load vs incremental? What are the trade-offs?"*

**How to Answer:**
> "A **full load** replaces the entire target table every run. I use it when:
> - The source table is small (< 1M rows) and fits in memory.
> - The source has no reliable `updated_at` or CDC mechanism.
> - We need a perfect snapshot for audit or compliance (e.g., 'what did the source look like at 2 AM?').
>
> **Trade-offs:** Simple and guarantees consistency, but wasteful for large tables. A 100M-row table reloaded hourly burns network and compute. For large tables, I prefer incremental or CDC."

**SQL Implementation:**
```sql
-- Basic full load (has downtime window)
TRUNCATE TABLE target_table;
INSERT INTO target_table SELECT * FROM source_table;

-- Zero-downtime full load (swapping pattern)
CREATE TABLE target_table_tmp AS SELECT * FROM source_table;
ALTER TABLE target_table RENAME TO target_table_old;
ALTER TABLE target_table_tmp RENAME TO target_table;
DROP TABLE target_table_old;
```

**PySpark Implementation:**
```python
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

# Read source
source_df = spark.read.jdbc(url="jdbc:postgresql://host/db", table="source_table")

# Write with overwrite (idempotent)
source_df.write \
    .mode("overwrite") \
    .partitionBy("dt") \
    .parquet("s3://bucket/target_table/")

# Or register as Hive table
source_df.write.mode("overwrite").saveAsTable("target_table")
```

**Key Points:**
- **Idempotency:** `TRUNCATE + INSERT` or Spark `overwrite` is naturally idempotent — re-running produces the same result.
- **Downtime:** The table is empty between TRUNCATE and INSERT. Use a **swapping pattern** (load to `target_table_tmp`, then `ALTER TABLE RENAME`) for zero-downtime.
- **When to avoid:** Tables > 10M rows, tables with high churn, or when source has hard query limits.

---

### Pattern 2: Incremental Load

**Interviewer Question:** *"How do you implement an incremental load? What if the source doesn't have a timestamp column?"*

**How to Answer:**
> "An **incremental load** only fetches rows changed since the last run. The standard pattern is:
> 1. Record the **high watermark** (max `updated_at` from the previous run).
> 2. Query source: `WHERE updated_at > last_watermark`.
> 3. Merge into target: insert new rows, update changed rows.
> 4. Update the watermark for the next run.
>
> If the source has no `updated_at`, I have three options:
> 1. **Add a timestamp column** to the source (best, but requires app changes).
> 2. **Use a change-tracking table** (SQL Server CT, Oracle Flashback) to detect changes.
> 3. **Fall back to full load** or **CDC** if the table is small or changes are frequent."

**SQL Implementation (Watermark-based):**
```sql
-- Step 1: Get last watermark from target
SELECT MAX(updated_at) AS watermark INTO @last_watermark
FROM target_table;

-- Step 2: Extract delta from source
CREATE TABLE staging AS
SELECT * FROM source_table
WHERE updated_at > @last_watermark
  AND updated_at <= CURRENT_TIMESTAMP;  -- upper bound for idempotency

-- Step 3: Merge into target
MERGE INTO target_table AS target
USING staging AS source
ON target.id = source.id
WHEN MATCHED AND source.updated_at > target.updated_at THEN
  UPDATE SET
    target.name = source.name,
    target.amount = source.amount,
    target.updated_at = source.updated_at
WHEN NOT MATCHED THEN
  INSERT (id, name, amount, updated_at)
  VALUES (source.id, source.name, source.amount, source.updated_at);

-- Step 4: Update watermark for next run
INSERT INTO watermark_table (table_name, last_watermark)
VALUES ('target_table', CURRENT_TIMESTAMP)
ON CONFLICT (table_name) DO UPDATE SET last_watermark = CURRENT_TIMESTAMP;
```

**PySpark Implementation (Watermark-based):**
```python
from pyspark.sql.functions import col, max as spark_max

# Step 1: Read last watermark
watermark_df = spark.table("watermark_table").filter(col("table_name") == "target_table")
last_watermark = watermark_df.select(spark_max("last_watermark")).collect()[0][0]

# Step 2: Read source with filter (partition pushdown if source is JDBC)
source_df = spark.read.jdbc(
    url="jdbc:postgresql://host/db",
    table="(SELECT * FROM source_table WHERE updated_at > '{}' ) AS tmp".format(last_watermark)
)

# Step 3: Merge into Delta Lake target
from delta.tables import DeltaTable

target_table = DeltaTable.forName(spark, "target_table")

# Deduplicate staging within this batch
source_deduped = source_df.withColumn(
    "rn",
    row_number().over(Window.partitionBy("id").orderBy(col("updated_at").desc()))
).filter(col("rn") == 1).drop("rn")

target_table.alias("target").merge(
    source_deduped.alias("source"),
    "target.id = source.id"
).whenMatchedUpdate(
    condition="source.updated_at > target.updated_at",
    set={
        "target.name": "source.name",
        "target.amount": "source.amount",
        "target.updated_at": "source.updated_at"
    }
).whenNotMatchedInsertAll().execute()

# Step 4: Update watermark
spark.createDataFrame([( "target_table", spark.current_timestamp() )], ["table_name", "last_watermark"]) \
    .write.mode("overwrite").saveAsTable("watermark_table")
```

**Key Points:**
- **Watermarks:** Use `updated_at >= last_watermark AND updated_at < current_watermark` to avoid missing rows at the boundary. Never use `=` on both sides.
- **Late-arriving data:** If a row is updated with `updated_at` in the past (e.g., a backdated correction), watermark-based incremental loads **miss it**. CDC or snapshot-diff is safer for this.
- **Deletes:** Incremental loads based on `updated_at` **do not detect deletes**. You need a separate "full count validation" or CDC for delete detection.
- **Idempotency:** The merge must be deterministic. Use `MERGE INTO` or `INSERT OVERWRITE` on the partition, not `INSERT INTO` which appends duplicates.

---

### Pattern 3: CDC (Change Data Capture)

**Interviewer Question:** *"Explain CDC. How is it different from incremental? When do you use Debezium vs database-native CDC?"*

**How to Answer:**
> "**CDC** captures every change (INSERT, UPDATE, DELETE) from the source database's transaction log in real-time. It is fundamentally different from incremental:
> - **Incremental** asks the source: 'what changed since yesterday?' (pull-based, misses deletes, batch cadence).
> - **CDC** listens to the transaction log: 'here is every change as it happens' (push-based, captures deletes, near real-time).
>
> **Debezium vs Native CDC:**
> - **Debezium** is vendor-neutral (works with Postgres, MySQL, SQL Server, MongoDB). It reads the WAL/binlog and publishes to Kafka. Best for polyglot environments or when you already use Kafka.
> - **Native CDC** (e.g., AWS DMS, Azure Data Factory, Oracle GoldenGate) is managed by the cloud provider. Easier to set up but less flexible and potentially vendor-locked.
>
> I use CDC when:
> - The source table is large (> 10M rows) and changes frequently.
> - Deletes must be captured (e.g., user account deletion for GDPR).
> - Near real-time analytics are needed (e.g., fraud detection, inventory updates)."

**Architecture:**
```
Source DB WAL/binlog → Debezium / DMS → Kafka → Stream Processor → Data Lake
```

**PySpark Implementation (Kafka → Delta Lake with CDC):**
```python
from pyspark.sql.functions import col, from_json, schema_of_json
from pyspark.sql.types import StructType, StructField, StringType, LongType

# Step 1: Read CDC events from Kafka
kafka_df = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9092") \
    .option("subscribe", "db.cdc.events") \
    .option("startingOffsets", "latest") \
    .load()

# Step 2: Parse CDC payload (Debezium format)
schema = StructType([
    StructField("op", StringType(), True),  # c=create, u=update, d=delete
    StructField("lsn", LongType(), True),   # Log Sequence Number
    StructField("before", StringType(), True),
    StructField("after", StringType(), True),
    StructField("source", StringType(), True)
])

parsed_df = kafka_df.select(
    from_json(col("value").cast("string"), schema).alias("cdc")
).select("cdc.*")

# Step 3: Flatten after-image for upserts
from pyspark.sql.functions import json_tuple

delta_df = parsed_df.select(
    col("op"),
    col("lsn"),
    from_json(col("after"), "id STRING, name STRING, amount DOUBLE, updated_at TIMESTAMP").alias("data")
).select("op", "lsn", "data.*")

# Step 4: Merge into Delta Lake (idempotent via LSN)
from delta.tables import DeltaTable

target_table = DeltaTable.forName(spark, "target_table")

def upsert_to_delta(microBatchDF, batchId):
    microBatchDF.createOrReplaceTempView("cdc_batch")
    
    spark.sql("""
        MERGE INTO target_table t
        USING cdc_batch s
        ON t.id = s.id
        WHEN MATCHED AND s.op = 'd' THEN DELETE
        WHEN MATCHED AND s.lsn > t.lsn THEN UPDATE SET *
        WHEN NOT MATCHED AND s.op != 'd' THEN INSERT *
    """)

# Step 5: Write stream with checkpoint
delta_df.writeStream \
    .foreachBatch(upsert_to_delta) \
    .option("checkpointLocation", "s3://bucket/checkpoints/cdc") \
    .trigger(processingTime="10 seconds") \
    .start()
```

**Key Points:**
- **Schema Evolution:** CDC events include the schema version. Use a schema registry to enforce backward compatibility. A breaking schema change in the source will break the CDC consumer until the target schema is updated.
- **Initial Snapshot:** CDC captures changes from the moment it starts, but what about existing data? Debezium offers an **ad-hoc snapshot** mode that reads the full table once, then switches to streaming changes.
- **Ordering:** CDC preserves transaction order within a partition. If you need global ordering, you must use a single partition (sacrificing throughput) or accept per-table ordering.
- **Backpressure:** If the consumer falls behind and the WAL is purged (Postgres `wal_keep_size` limit), you lose data. Monitor consumer lag and size WAL retention accordingly.
- **Idempotency:** CDC events have a unique LSN (Log Sequence Number). Upsert into the target using `lsn` as a version: `MERGE ... ON target.lsn < source.lsn` to ensure newer changes overwrite older ones during replays.

---

### Pattern 4: SCD Type 2 (Slowly Changing Dimensions)

**Interviewer Question:** *"How do you track historical changes in a dimension table? Walk me through SCD Type 2."*

**How to Answer:**
> "**SCD Type 2** tracks the full history of a dimension by creating a new row for every change, rather than overwriting. This is critical when you need to answer 'what did the customer look like at the time of the transaction?' (point-in-time analysis).
>
> For each dimension row, I add four audit columns:
> - `valid_from`: timestamp when this version became active
> - `valid_to`: timestamp when this version was superseded (NULL for current)
> - `is_current`: boolean flag for the latest version
> - `version` or `hash`: optional versioning for debugging
>
> When a change arrives: close the current version, insert the new version.
>
> Joining facts to dimensions uses `BETWEEN valid_from AND COALESCE(valid_to, '9999-12-31')` to pick the version active at the time of the transaction."

**SQL Implementation:**
```sql
-- Step 1: Stage incoming changes with hash for change detection
CREATE TABLE staging_customers AS
SELECT
    id,
    name,
    tier,
    updated_at,
    MD5(CONCAT(name, tier)) AS row_hash
FROM source_customers;

-- Step 2: Identify changed rows (hash mismatch or new id)
CREATE TABLE changed_rows AS
SELECT s.*
FROM staging_customers s
LEFT JOIN dim_customers d
  ON s.id = d.id AND d.is_current = TRUE
WHERE d.id IS NULL
   OR s.row_hash != d.row_hash;

-- Step 3: Close current versions
UPDATE dim_customers
SET valid_to = CURRENT_TIMESTAMP,
    is_current = FALSE
WHERE id IN (SELECT id FROM changed_rows)
  AND is_current = TRUE;

-- Step 4: Insert new versions
INSERT INTO dim_customers (id, name, tier, valid_from, valid_to, is_current, row_hash)
SELECT id, name, tier, CURRENT_TIMESTAMP, NULL, TRUE, row_hash
FROM changed_rows;

-- Step 5: Point-in-time join for fact table
SELECT f.*, d.name, d.tier
FROM fact_orders f
JOIN dim_customers d
  ON f.customer_id = d.customer_id
 AND f.order_date BETWEEN d.valid_from AND COALESCE(d.valid_to, '9999-12-31');
```

**PySpark Implementation (Delta Lake SCD Type 2):**
```python
from pyspark.sql.functions import col, md5, concat_ws, current_timestamp, lit, when
from delta.tables import DeltaTable

# Step 1: Read source and compute hash
source_df = spark.table("source_customers").withColumn(
    "row_hash",
    md5(concat_ws("|", col("name"), col("tier")))
)

# Step 2: Read current dimension
 dim_df = spark.table("dim_customers").filter(col("is_current") == True)

# Step 3: Identify changed rows (anti-join + hash mismatch)
new_rows = source_df.join(dim_df, "id", "left_anti")  # completely new customers

changed_rows = source_df.join(dim_df, "id", "inner").filter(
    col("source.row_hash") != col("dim.row_hash")
)

all_changes = new_rows.unionByName(changed_rows)

# Step 4: Close current versions in Delta
dim_table = DeltaTable.forName(spark, "dim_customers")

dim_table.update(
    condition=(col("id").isin([r.id for r in all_changes.select("id").collect()])) & (col("is_current") == True),
    set={
        "valid_to": current_timestamp(),
        "is_current": lit(False)
    }
)

# Step 5: Insert new versions
all_changes.withColumn("valid_from", current_timestamp()) \
    .withColumn("valid_to", lit(None).cast("timestamp")) \
    .withColumn("is_current", lit(True)) \
    .write.mode("append").saveAsTable("dim_customers")
```

**Key Points:**
- **SCD Type 0:** Never changes (e.g., `date_dim`). No history tracked.
- **SCD Type 1:** Overwrite in place. Fast but loses history. Use for corrections (e.g., fixing a typo in a product name).
- **SCD Type 2:** Full history. Use when historical accuracy matters (e.g., customer tier, sales rep territory, product price).
- **SCD Type 3:** Add a 'previous value' column. Limited history (only one previous version). Rarely used.
- **SCD Type 4:** History table. Current version in the main table, old versions in a separate history table. Good for performance if you query current 95% of the time.
- **Performance:** SCD Type 2 bloats dimension tables. Index on `(id, is_current)` and `(id, valid_from, valid_to)` for fast joins.
- **Idempotency:** If the CDC pipeline replays, you must detect that the 'new' version is identical to the current version (using a hash or checksum) to avoid creating duplicate SCD rows.

---

### Pattern 5: Snapshot Load

**Interviewer Question:** *"What is a snapshot load? When do you use it instead of CDC?"*

**How to Answer:**
> "A **snapshot load** captures the entire state of a source table at a point in time, typically daily or weekly. Unlike CDC which captures deltas, a snapshot is a full copy.
>
> I use snapshots when the source is a third-party API or file drop that doesn't support CDC, the table is small (< 10M rows), or we need a daily immutable audit for compliance.
>
> Storage optimization: partition by `snapshot_date`, use Delta Lake time travel, or run a diff between today and yesterday to only store changed rows."

**SQL Implementation (Partitioned Snapshot):**
```sql
-- Daily snapshot with partition
INSERT INTO inventory_snapshots
SELECT *, CURRENT_DATE() AS snapshot_date
FROM source_inventory;

-- Query historical snapshot
SELECT * FROM inventory_snapshots
WHERE snapshot_date = '2024-03-15';

-- Rolling retention: delete old daily snapshots
DELETE FROM inventory_snapshots
WHERE snapshot_date < CURRENT_DATE - INTERVAL '30 days'
  AND snapshot_date NOT IN (
    SELECT DISTINCT snapshot_date
    FROM inventory_snapshots
    WHERE EXTRACT(DAY FROM snapshot_date) = 1  -- keep 1st of each month
  );
```

**PySpark Implementation (Diff-based Snapshot):**
```python
from pyspark.sql.functions import col, current_date, lit

# Step 1: Read today's snapshot
today_df = spark.read.jdbc(url="jdbc:postgresql://host/db", table="source_inventory") \
    .withColumn("snapshot_date", current_date())

# Step 2: Read yesterday's snapshot
yesterday_df = spark.table("inventory_snapshots") \
    .filter(col("snapshot_date") == current_date() - 1)

# Step 3: Compute diff (only changed + new + deleted rows)
from pyspark.sql.functions import coalesce

today_hashes = today_df.withColumn("row_hash", md5(concat_ws("|", *today_df.columns)))
yesterday_hashes = yesterday_df.withColumn("row_hash", md5(concat_ws("|", *yesterday_df.columns)))

# Full outer join to detect changes, inserts, and deletes
diff_df = today_hashes.join(
    yesterday_hashes,
    "id",
    "full_outer"
).select(
    coalesce(today_hashes.id, yesterday_hashes.id).alias("id"),
    today_hashes["*"],  # today's data if exists
    yesterday_hashes.snapshot_date.alias("prev_snapshot_date")
).filter(
    (col("row_hash").isNull()) |  # deleted in source
    (col("prev_snapshot_date").isNull()) |  # newly inserted
    (col("row_hash") != col("yesterday_hashes.row_hash"))  # changed
)

# Step 4: Write only diff + metadata pointer
# Option A: Store full snapshot (simple, expensive)
today_df.write.mode("append").partitionBy("snapshot_date").saveAsTable("inventory_snapshots")

# Option B: Store only diff + reference to base snapshot (complex, cheap)
# Not shown for brevity — requires a base snapshot + delta chain
```

**Key Points:**
- **Snapshot vs CDC:** Snapshot is simpler but higher latency (daily) and higher storage. CDC is real-time and storage-efficient but more complex to set up.
- **Partitioning:** Always partition snapshots by `snapshot_date` to enable fast time-range queries.
- **Retention:** Snapshots accumulate forever. Implement a **rolling retention policy** (e.g., keep daily for 30 days, then monthly for 2 years, then yearly for 7 years for compliance).
- **Late-arriving corrections:** Snapshots are immune to late-arriving data because they capture the full state at the moment of extraction. If the source backdates a correction, it will appear in the next snapshot, not retroactively.

---

### Pattern 6: Streaming / Delta Load (Event Sourcing)

**Interviewer Question:** *"How do you handle a stream of events where each event is a partial update? For example, an order status changes from 'pending' to 'shipped' to 'delivered'."*

**How to Answer:**
> "This is an **event-sourcing** pattern. Each event is an immutable fact: `{order_id: 123, status: 'shipped', timestamp: '2024-05-26T10:00:00Z'}`. The current state is the **latest event** for that entity.
>
> In the streaming layer, I use a keyed stream processor (e.g., Flink `KeyedProcessFunction`) that maintains the latest state per `order_id` in a keyed state store. In the batch layer, the Silver layer computes the current state with a `ROW_NUMBER()` window over the immutable Bronze event log."

**SQL Implementation (Batch — Current State from Event Log):**
```sql
-- Bronze: immutable event log
CREATE TABLE bronze_order_events (
    event_id STRING,
    order_id STRING,
    event_type STRING,  -- 'status_change', 'payment', 'refund'
    payload STRING,     -- JSON with changed fields
    event_timestamp TIMESTAMP,
    ingestion_date DATE
);

-- Silver: current state (latest event per order)
WITH ranked AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY event_timestamp DESC, event_id DESC
        ) AS rn
    FROM bronze_order_events
    WHERE ingestion_date BETWEEN '2024-05-01' AND '2024-05-31'
)
SELECT order_id, event_type, payload, event_timestamp
FROM ranked
WHERE rn = 1;

-- Gold: historical reconstruction (state at any point in time)
SELECT order_id, event_type, payload
FROM bronze_order_events
WHERE event_timestamp <= '2024-05-15T10:00:00'
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY event_timestamp DESC) = 1;
```

**PySpark Implementation (Streaming + Batch):**
```python
from pyspark.sql.functions import col, from_json, schema_of_json, row_number, current_timestamp
from pyspark.sql.window import Window
from pyspark.sql.types import StructType, StructField, StringType, TimestampType

# ========== STREAMING LAYER ==========
# Read events from Kafka
kafka_df = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9092") \
    .option("subscribe", "order_events") \
    .load()

# Parse JSON payload
payload_schema = StructType([
    StructField("order_id", StringType(), False),
    StructField("status", StringType(), True),
    StructField("amount", StringType(), True),
    StructField("event_timestamp", TimestampType(), False)
])

events_df = kafka_df.select(
    from_json(col("value").cast("string"), payload_schema).alias("data")
).select("data.*")

# Stateful aggregation: keep latest state per order_id
def update_state(events, state):
    if events is None:
        return state
    # Merge events into state, keeping latest by timestamp
    all_rows = (state or []) + events
    latest = max(all_rows, key=lambda r: r.event_timestamp)
    return [latest]

# (Flink pseudo-code — PySpark Structured Streaming uses mapGroupsWithState)
from pyspark.sql.functions import pandas_udf, PandasUDFType

# ========== BATCH LAYER ==========
# Read bronze event log
bronze_df = spark.table("bronze_order_events")

# Compute current state
window_spec = Window.partitionBy("order_id").orderBy(col("event_timestamp").desc(), col("event_id").desc())

current_state_df = bronze_df.withColumn("rn", row_number().over(window_spec)) \
    .filter(col("rn") == 1) \
    .drop("rn")

# Write to Silver
 current_state_df.write.mode("overwrite").partitionBy("date").saveAsTable("silver_order_current_state")

# ========== COMPACTION ==========
# Periodically compact old events to reduce storage
# Keep last event per order per day, archive full log to cold storage
bronze_df.filter(col("event_timestamp") < current_date() - 30) \
    .withColumn("rn", row_number().over(Window.partitionBy("order_id", "date").orderBy(col("event_timestamp").desc()))) \
    .filter(col("rn") == 1) \
    .write.mode("overwrite").partitionBy("date").parquet("s3://archive/bronze_compacted/")
```

**Key Points:**
- **Event Sourcing:** The raw event log is the source of truth. The 'current state' is a derived view. This enables time travel, debugging, and replay.
- **Out-of-order events:** If a 'delivered' event arrives before 'shipped' (network delay), the `ROW_NUMBER()` window with `ORDER BY timestamp` still picks the correct latest state because 'delivered' has a later timestamp. However, if the timestamps are identical, add a `sequence_number` or `event_id` as a tie-breaker.
- **Compaction:** The event log grows forever. Run periodic compaction jobs that replace old events with the latest state per key, while keeping the full log in cold storage for audit.
- **Partial updates:** If an event only contains changed fields (e.g., `{order_id: 123, status: 'shipped'}` without the `amount`), the stream processor must merge the delta with the existing state. Maintain the full state in a state store and apply patches.

---

### Pattern 7: Merge / Upsert Patterns

**Interviewer Question:** *"How do you handle duplicate rows in an incremental load? What if the same row arrives in two different batches?"*

**How to Answer:**
> "I use **merge / upsert** logic with a deterministic tie-breaker. The pattern is: stage the incoming batch, merge into the target using a unique key, on match update only if the incoming row is 'newer' (based on `updated_at` or `version`), on no match insert.
>
> If the same row arrives in two batches (e.g., pipeline replay), the `updated_at` comparison prevents the older batch from overwriting the newer one. If `updated_at` is identical, I add a secondary tie-breaker like `source_sequence_number` or `ingestion_timestamp`."

**SQL Implementation (Delta Lake / BigQuery / Snowflake):**
```sql
-- Delta Lake MERGE
MERGE INTO target_table t
USING staging_table s
ON t.id = s.id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- BigQuery / Snowflake: deduplicate staging first, then merge
MERGE INTO target t
USING (
    SELECT * EXCEPT(rn)
    FROM (
        SELECT *,
            ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC, ingestion_timestamp DESC) AS rn
        FROM staging
    )
    WHERE rn = 1
) s
ON t.id = s.id
WHEN MATCHED AND s.updated_at > t.updated_at THEN
    UPDATE SET t.name = s.name, t.amount = s.amount, t.updated_at = s.updated_at
WHEN NOT MATCHED THEN
    INSERT (id, name, amount, updated_at)
    VALUES (s.id, s.name, s.amount, s.updated_at);

-- Postgres / MySQL: INSERT ON CONFLICT / INSERT ... ON DUPLICATE KEY UPDATE
INSERT INTO target_table (id, name, amount, updated_at)
SELECT id, name, amount, updated_at FROM staging
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    amount = EXCLUDED.amount,
    updated_at = EXCLUDED.updated_at
WHERE EXCLUDED.updated_at > target_table.updated_at;
```

**PySpark Implementation (Delta Lake MERGE):**
```python
from delta.tables import DeltaTable
from pyspark.sql.functions import col, row_number, current_timestamp
from pyspark.sql.window import Window

# Step 1: Read and deduplicate staging
staging_df = spark.read.parquet("s3://bucket/staging/")

staging_deduped = staging_df.withColumn(
    "rn",
    row_number().over(
        Window.partitionBy("id").orderBy(col("updated_at").desc(), col("ingestion_timestamp").desc())
    )
).filter(col("rn") == 1).drop("rn")

# Step 2: Delta Lake MERGE
target_table = DeltaTable.forName(spark, "target_table")

# Option A: MERGE with condition
target_table.alias("target").merge(
    staging_deduped.alias("source"),
    "target.id = source.id"
).whenMatchedUpdate(
    condition="source.updated_at > target.updated_at",
    set={
        "target.name": "source.name",
        "target.amount": "source.amount",
        "target.updated_at": "source.updated_at",
        "target.ingestion_timestamp": current_timestamp()
    }
).whenNotMatchedInsertAll().execute()

# Option B: Partition overwrite (simpler for daily batch)
# For idempotent daily jobs, overwrite the entire partition instead of merge
staging_deduped.write \
    .mode("overwrite") \
    .partitionBy("dt") \
    .parquet("s3://bucket/target_table/dt=2024-05-26")

# Option C: CDC + MERGE with LSN
target_table.alias("target").merge(
    cdc_df.alias("source"),
    "target.id = source.id"
).whenMatchedUpdate(
    condition="source.lsn > target.lsn",
    set={
        "target.status": "source.status",
        "target.lsn": "source.lsn",
        "target.updated_at": "source.updated_at"
    }
).whenNotMatchedInsertAll().execute()

# Option D: Soft delete handling
# If source uses soft deletes (deleted_at timestamp), set is_deleted instead of DELETE
MERGE INTO target_table t
USING staging_table s
ON t.id = s.id
WHEN MATCHED AND s.deleted_at IS NOT NULL THEN
    UPDATE SET t.is_deleted = TRUE, t.deleted_at = s.deleted_at
WHEN MATCHED AND s.updated_at > t.updated_at THEN
    UPDATE SET *
WHEN NOT MATCHED AND s.deleted_at IS NULL THEN
    INSERT *;
```

**Key Points:**
- **Deterministic tie-breaker:** Always have an unambiguous rule for "which row wins." `updated_at DESC` is common. Avoid tie-breakers that depend on execution order (e.g., `ROW_NUMBER()` without `ORDER BY`).
- **Partition overwrite for idempotency:** For daily batch jobs, `INSERT OVERWRITE TABLE ... PARTITION (dt='YYYY-MM-DD')` is simpler than merge. It replaces the entire day's data, guaranteeing no duplicates. Use merge only for incremental updates within a partition.
- **CDC + Merge:** CDC events carry an LSN. The merge condition should be `target.lsn < source.lsn` to ensure replayed events don't corrupt the target.
- **Soft deletes:** If the source uses soft deletes (`deleted_at` timestamp), the merge should set `is_deleted = TRUE` instead of physically deleting the row. This preserves history and enables undelete.

---

## Comparison Matrix

| Pattern | Use Case | Captures Deletes | Latency | Complexity | Storage |
|---------|----------|------------------|---------|------------|---------|
| **Full Load** | Small tables, perfect snapshots | Yes (implicitly) | Batch | Low | High (full copy) |
| **Incremental** | Tables with `updated_at` | No | Batch | Low | Medium |
| **CDC** | Large tables, real-time needs | Yes | Near real-time | High | Low (deltas only) |
| **SCD Type 2** | Dimension history tracking | N/A (history preserved) | Batch / Stream | Medium | High (versioned rows) |
| **Snapshot** | Audit, compliance, third-party APIs | Yes (implicitly) | Daily / Weekly | Low | Very High (unless diffed) |
| **Streaming Delta** | Event-sourcing, partial updates | Yes (event log) | Real-time | High | Medium (compaction needed) |
| **Merge/Upsert** | Deduplication, idempotent writes | Yes (if soft delete) | Batch / Stream | Medium | Low |

---

## Phase 5: Trade-off Analysis (3-5 min)

For every major tech choice, explain why X over Y. Justify by cost, complexity, team size, and risk.

| Decision | Trade-off Axes |
|----------|----------------|
| **Managed vs Self-hosted** | Operational simplicity vs vendor lock-in vs cost |
| **Strong vs Eventual Consistency** | Correctness vs latency vs availability (CAP theorem) |
| **SQL vs NoSQL** | Schema flexibility vs query flexibility vs scale |
| **Batch vs Streaming** | Accuracy / completeness vs latency / cost |
| **Denormalized vs Normalized** | Read performance vs write performance vs storage |
| **Sync vs Async** | User experience vs reliability vs complexity |

### 💡 Pro Tip
Frame trade-offs in business terms:
> *"A self-hosted Kafka cluster gives us vendor neutrality but requires 1 FTE for maintenance. With a 3-person team, managed streaming (Confluent Cloud / AWS MSK / Azure Event Hubs) reduces operational burden at a 20% premium — a worthwhile trade-off until we hire platform engineers."*

---

## Phase 6: Operational Rigor (3-5 min)

Show you've operated systems in production. Monitoring isn't just dashboards.

### Monitoring Tiers

| Tier | Latency | Purpose | Example |
|------|---------|---------|---------|
| L1: Metrics | 1–5 min | System health | Prometheus / Datadog: TPS, latency p50/p99/p999, error rate, CPU/memory |
| L2: Logs | Real-time | Debugging | Structured JSON logs → ELK / CloudWatch / Splunk |
| L3: Traces | Real-time | Request flow | Jaeger / Datadog APM: Distributed trace across services |
| L4: Alerts | < 2 min | Incident response | PagerDuty / Opsgenie: Severity-based escalation (P1 = revenue-impacting) |

### Failure Modes (Generic Framework)

For any component, define:
- **Detection:** How do you know it failed? (Metric threshold, log pattern, heartbeat)
- **Impact:** What's the blast radius? (One user? All users? One report?)
- **Mitigation:** What's the immediate fix? (Failover, fallback, scale up, rollback)
- **Prevention:** How do you stop it from recurring? (Tests, circuit breakers, guardrails)

**Example templates:**
- **Sync API timeout:** Circuit breaker opens → fallback response → alert on-call → check dependency health
- **Consumer lag:** Scale consumers → check for poison pill → alert if lag > threshold for N minutes
- **Warehouse slowness:** Check for small file problem → optimize partitioning → consider Z-ORDER / VACUUM
- **Pipeline failure:** Block downstream → alert team → fix in staging → rerun with partition overwrite

### Disaster Recovery

- [ ] **RPO (Recovery Point Objective):** Max acceptable data loss (1 hour? 1 minute? Zero?)
- [ ] **RTO (Recovery Time Objective):** Max acceptable downtime (4 hours? 15 minutes?)
- [ ] **Backup strategy:** Cross-region replication? Point-in-time restore? Snapshots?
- [ ] **Failover:** Active-active? Active-passive? What triggers it?
- [ ] **Testing:** Chaos engineering? Game days? Quarterly DR drills?

---

## Phase 7: Future Evolution (2-3 min)

What breaks at 10x scale? How do you mitigate?

- [ ] **10x throughput:** Shard message queues. Add cache read replicas. Reduce batch window.
- [ ] **10x storage:** Object storage is infinite, but query performance degrades → compaction, partitioning, tiering.
- [ ] **New use case:** Sub-millisecond needs? → Add dedicated hot path. New compliance regime? → Add governance layer.
- [ ] **Cost growth:** Need reserved capacity, spot/preemptible instances for batch, or data tiering (hot→warm→cold→archive).
- [ ] **Team growth:** Move from managed services to self-hosted for cost control? Or add platform engineering team?
- [ ] **Tech evolution:** New table format? New warehouse? Plan migration strategy (dual-write, backfill, cutover).

---

## 🚩 Instant Red Flags (Domain-Agnostic)

| Red Flag | Why It's Wrong |
|----------|----------------|
| **Mixing latency tiers** | Using batch tools (Spark) for online requirements (< 100ms). Batch = minutes, not milliseconds. |
| **Cache as source of truth** | "Redis is our primary storage." Cache is ephemeral. Lake/Warehouse is the immutable source of truth. |
| **Fail-closed for revenue** | "If the API fails, reject all requests." Safer but costs revenue. Fail-open with REVIEW/AUDIT fallback. |
| **Retrying sync APIs** | "If the API times out, retry 3 times." Adds N× latency. Circuit breaker + fallback only. |
| **No scale math** | "This will handle any scale." Numbers show engineering rigor. |
| **Over-engineering** | "We'll use Kubernetes for everything." Small team + no SRE = managed services. |
| **Ignoring compliance** | "We'll encrypt... somehow." Specifics matter: KMS, TLS version, masking, retention. |
| **Missing API contract** | "The API returns data." What's the schema? Error format? Retry policy? Versioning? |
| **No fallback plan** | "Our system never fails." Everything fails. What's the degraded mode? |
| **Single region** | "We only need one datacenter." What if it burns down? Compliance may require multi-region. |

## ✅ Green Flags (Senior+ Signals)

- [ ] Asks clarifying questions before drawing anything
- [ ] Explicitly labels latency tiers (Online / Near-RT / Batch)
- [ ] Separates hot and cold paths architecturally
- [ ] Circuit breaker + fallback for synchronous APIs
- [ ] Immutable raw layer as source of truth
- [ ] Managed services chosen based on team size
- [ ] Quantifies scale, cost, risk, RPO/RTO
- [ ] Mentions data quality, lineage, and governance proactively
- [ ] Thinks about 10x scaling and migration path
- [ ] Considers compliance (PII, encryption, residency) without prompting

---

## 🎯 Generic Decision Cheat Sheet

| If you need... | Consider... | Typically Avoid... |
|----------------|-------------|-------------------|
| Sub-millisecond point reads | In-memory cache (Redis, Memcached) | Disk-based databases |
| Millisecond range queries | Document store, wide-column store | Relational DBs at high scale |
| ACID on object storage | Delta Lake, Apache Iceberg, Apache Hudi | Raw files without transactions |
| Time travel / audit history | Table formats with snapshot support | Mutable tables without versioning |
| Ad-hoc analytics at scale | Cloud data warehouse | Self-hosted query engines without ops team |
| Petabyte archive, rare access | Object storage archive tiers | Hot storage for cold data |
| Exactly-once streaming | Flink, Kafka with transactions | Micro-batch approximations |
| Unified batch + stream | Spark (same API) | Separate systems without shared storage |
| SQL-first transformations | dbt, cloud warehouse SQL | Custom Python orchestration scripts |
| Schema enforcement | Schema registry (Avro, Protobuf, JSON Schema) | "We trust all producers" |
| Real-time ML serving | TFServing, TorchServe, Seldon | Loading model per request |
| Compliance audit trail | Immutable event log + catalog | Mutable warehouse-only storage |

---

## 🧠 How to Adapt This Map to Any Domain

### Step 1: Map the 5 requirements to your domain
Replace "fraud" with your actual use case. The dimensions don't change.

### Step 2: Identify your latency tiers
Most systems have 2–3 of these:
- **Online:** User-facing, revenue-impacting (e.g., checkout, recommendations)
- **Near Real-Time:** Operational, alerting (e.g., inventory alerts, anomaly detection)
- **Batch:** Reporting, analytics, ML training (e.g., daily sales report, model retraining)

### Step 3: Pick 2–3 components to deep-dive
The interviewer will probe where your design is weakest or most interesting. Be ready to defend:
- If you have a sync API → they will drill API design + circuit breaker
- If you have streaming → they will drill delivery semantics + state management
- If you have a warehouse → they will drill data modeling + partitioning

### Step 4: Always end with operational rigor + future evolution
Even if time is short, mention: monitoring tiers, one failure mode, and what breaks at 10x.

---

**Good luck with your system design interviews! 🚀**
