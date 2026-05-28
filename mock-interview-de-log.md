# Data Engineer Mock Interview Log

**Date:** 2026-05-25
**Interviewer:** OpenCode AI
**Candidate:** TBD
**Target Level:** Mid-Level (L5) — *adjustable based on candidate preference*

---

## Interview Structure

1. **Fundamentals** — Core DE concepts, ETL/ELT, storage, modeling
2. **SQL Coding** — Query writing, window functions, optimization
3. **Python / Pandas** — Data manipulation, efficiency, best practices
4. **PySpark** — Distributed processing, transformations, performance
5. **System Design / Use Case** — End-to-end architecture for a fintech scenario
6. **Behavioral / FAQ** — Teamwork, conflict, failure modes

---

## Rules
- For every question, the candidate answers first.
- After the answer, the interviewer logs:
  - **Interviewer Question**
  - **Candidate Answer** (verbatim or summary)
  - **Assessment** (Strong / Partial / Weak)
  - **Suggested / Best-Practice Answer**
- A running scorecard is updated after each section.

---

## Scorecard (Final)

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Fundamentals | Partial → Strong | Q1 Strong; Q2 Partial (missed compute shift/dbt); Q3 borderline Strong (good concepts, missed partition-overwrite specifics) |
| SQL Proficiency | Partial | SQL Q1 Weak (syntax errors, flawed date logic); SQL Q2 Partial (correct pattern but syntax error and non-deterministic tie-breaking) |
| Python / Pandas | Partial | Correct flow but multiple bugs: wrong filter method, operator precedence, missing date parse, ambiguous sort_values. Memory answer was vague. |
| PySpark | Partial | Q1 Strong; Q2 Partial (runtime bug: undefined variable q2_txn, wrong order of to_date vs filter); Q3 Partial (brief, no use-case examples) |
| System Design | Partial → Strong | Excellent requirements gathering, hot/cold separation, circuit breaker, layered modeling. Gaps: missing BI/analytics pipeline, no specific tech choices, no PII/DR discussion. |
| Communication & Clarity | Partial | Good intent but frequent grammar issues, vague phrasing. Needs sharper articulation. |

**Overall Verdict: Mid-Level (L5) — Partial → Strong with coding weaknesses**

---

## Q&A Log

### Round 1: Fundamentals

---

**Q1. Explain the difference between a Data Warehouse, a Data Lake, and a Data Lakehouse. When would you choose one over the other?**

**Candidate Answer:**
- Data Warehouse: is a database that stores structured data that columnar-based organized, it is optimized for multi dimensions read on aggregations (OLAP). Data Warehouse is a standard for querying processed, business-goal data for insights, reports. Data Warehouse has feature of schema, tables managements like normal database with access control
- Data Lake: is usually an object storage that contains both structured and unstructured data. It is flexible of data type and could store large object files. Data Lake is a good landing zone for multiple source of data. Data Lake usually comes with data encryption, permissions control.
- Data Lakehouse: is a combine of Data Warehouse and Data Lake. It could organized data into structured stored for optimized querying, also have a storage for semi-structured data for processing. Data Lakehouse comes with governance features, lineage, metadata management. Modern lakehouse also has RBAC and ABAC control on objects, rows and columns access.

**Assessment:** **Strong** (with nuance gaps)
- What was right: Accurately identified the structured vs. unstructured split, OLAP optimization, governance/RBAC/ABAC, and the Lakehouse as a hybrid. Good awareness of modern access controls.
- What was missing / could improve: Did not mention ACID transactions (Delta Lake / Iceberg / Hudi), the "schema-on-write" vs "schema-on-read" paradigm, or the decoupled storage/compute architecture that defines modern Lakehouses. Also missed the classic "data swamp" risk of an ungoverned Data Lake.

**Suggested Answer:**
- **Data Warehouse:** Schema-on-write, structured only, columnar storage optimized for OLAP/aggregations, strong consistency and access control. Best for curated business intelligence and reporting where schema is stable. Examples: Snowflake, BigQuery, Redshift.
- **Data Lake:** Schema-on-read, cheap object storage (S3, ADLS, GCS), stores structured, semi-structured, and unstructured data at petabyte scale. Best for data science, ML, and raw data archival. Risk: without governance it becomes a "data swamp".
- **Data Lakehouse:** Unifies both paradigms on open object storage using table formats like **Delta Lake, Apache Iceberg, or Apache Hudi**, adding ACID transactions, time travel, and schema evolution on top of cheap storage. It decouples storage from compute.

**When to choose:**
- DW: Small-to-mid scale, stable schemas, pure BI/reporting.
- Lake: Massive scale, ML-first workloads, need to land raw everything.
- Lakehouse: Modern default for most greenfield projects.

---

**Q2. Compare ETL vs ELT. In what scenarios do you prefer ELT over ETL, and what are the trade-offs?**

**Candidate Answer:**
- ETL : extract-transform-load: you get the data transformed before loading into a destination. Do ETL when you want the data being into marts before using. Kimball approach -> data gathered in warehouse and then being used after that. Pros: data is organized and categorized beforehand, easy to single query. Cons: when need combined, joined data, need further transformation. If the aggregation is frequent, do it everytime query
- ELT: extract-load-transform: The raw data being pushed first to the destination then apply transformation later. Do ELT when you want a more flexible way of preparing the data. Transform after load help create multiple stages and being reused at ease. Pros: flexible stages table, high reusability. Cons: complex transformation, lineage, schema change management

**Assessment:** **Partial**
- What was right: Correctly identified the sequence difference, mentioned Kimball vs flexibility, and noted reusability as an ELT advantage.
- What was wrong / missing: The ETL "cons" are slightly confused. Did not mention the **compute location** shift (ETL = external compute like Spark/Airflow; ELT = pushdown to warehouse engine like Snowflake/BigQuery SQL). Did not mention cost/performance trade-offs or modern ELT tools (dbt, Fivetran).

**Suggested Answer:**
- **ETL:** Data transformed in external processing layer *before* landing in warehouse. Best for heavy cleansing, complex joins, or when warehouse is expensive.
  - *Pros:* Clean data lands; can handle complex logic outside warehouse constraints.
  - *Cons:* Brittle pipelines; slower to iterate.
- **ELT:** Raw data lands first, then transformations pushed down *inside* warehouse engine (SQL/dbt).
  - *Pros:* Speed of iteration; raw data available for debugging; leverages warehouse scalability.
  - *Cons:* Raw data visible until models run → governance risk.
- **Trade-off summary:** ETL when heavy pre-cleansing needed. ELT when you want agility and the warehouse is cloud-native. Most modern teams do **ELT for 80%** and reserve ETL for streaming/heavy sanitation.

---

**Q3. What is idempotency in the context of data pipelines? Why does it matter, and how do you enforce it in a daily batch job that writes to a partitioned table?**

**Candidate Answer:**
- Idempotency: is the principle that with the same input, no matter how many times you run the same pipeline, it should create the same status. In data pipeline, it means that if you run multiple times with the same input or retries a failed run multiple times, the output data should be the same.
- It matters to ensure the integrity and consistency of data, so that the used data is correct. To enforce idempotency, we should have implemented some mechanisms:
- Deduplication: use Merge with when matched/not matched, Upsert on unique key to ensure no duplications
- Timestamp and version: apply these to make records being loaded with timeline
- Use checkpoint: to better resume from last run or failure
- Atomic commit: use open data format like delta lake, iceberg with support for atomic commit to prevent issues when writing
- Data Partioning and truncate: move data into corresponding place for fast scan and check idempotency

**Assessment:** **Partial → Strong** (borderline)
- What was right: Excellent definition of idempotency. Mentioned MERGE/UPSERT, atomic commits via Delta/Iceberg, checkpoints, and deduplication. These are production-grade concepts.
- What was missing / could improve: The specific scenario answer could be sharper. The classic pattern is **INSERT OVERWRITE PARTITION**. Also did not mention **deterministic transformations** (avoid `NOW()`, `RAND()`). Timestamp/versioning point was vague.

**Suggested Answer:**
- **Definition:** An idempotent pipeline produces the same output state given the same input, no matter how many times it runs.
- **Why it matters:** In production, failures and retries are inevitable. Without idempotency you get duplicate rows, inflated metrics, and corrupted downstream reports.
- **How to enforce it:**
  1. **Partition overwrite:** `INSERT OVERWRITE TABLE ... PARTITION (dt='YYYY-MM-DD')` so re-running replaces exactly that day's data.
  2. **MERGE INTO (Upsert):** `MERGE INTO target USING source ON key_columns WHEN MATCHED UPDATE / WHEN NOT MATCHED INSERT`.
  3. **Atomic commits:** Use Delta Lake, Iceberg, or Hudi for all-or-nothing writes.
  4. **Deterministic transformations:** Avoid `NOW()`, `RAND()`, non-deterministic UDFs.
  5. **Job boundaries & checkpoints:** For stateful streaming, use checkpointing to resume from exact offset.

---

### Round 2: SQL Coding

---

**SQL Q1. Write a query to find the top 3 users by total completed transaction amount in the last 30 days. Return user_id and total_amount.**

**Candidate Answer:**
```sql
select
  user_id,
  sum(amount) as total_amount
from transactions
where transaction_date >= (select date_diff(max(transaction_date), 30 'days')
  and status = 'completed'
group by user_id
order by total_amount desc
limit 3
```

**Assessment:** **Weak**
- What was wrong: Syntax errors and flawed logic.
  1. `date_diff(max(transaction_date), 30 'days')` is not valid in standard SQL.
  2. Missing closing parenthesis for the `WHERE` clause predicate.
  3. "Last 30 days" should use `CURRENT_DATE`, not `MAX(transaction_date)`.

**Suggested Answer:**
```sql
SELECT
  user_id,
  SUM(amount) AS total_amount
FROM transactions
WHERE status = 'completed'
  AND transaction_date >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY user_id
ORDER BY total_amount DESC
LIMIT 3;
```

---

**SQL Q2. Write a query that returns, for each user, their most recent completed transaction (transaction_id, amount, transaction_date). If a user has no completed transactions, they should not appear in the result.**

**Candidate Answer:**
```sql
with cte as (
select
  user_id,
  transaction_id,
  amount,
  transaction_date
  row_number() over (partition by user_id order by transaction_date desc) as r_num
from transactions
where status = 'completed')
select *
from cte
where r_num = 1
```

**Assessment:** **Partial**
- What was right: Correct pattern — CTE + `ROW_NUMBER()` window function with `PARTITION BY user_id`. Filtering `status = 'completed'` in the CTE is correct.
- What was wrong:
  1. **Syntax error:** Missing comma between `transaction_date` and `row_number()`.
  2. **Non-deterministic tie-breaking:** If a user has two transactions on the same date, `ROW_NUMBER()` will arbitrarily pick one. Should add deterministic tie-breaker like `transaction_id DESC`.
  3. `select *` pulls in `r_num` column — should explicitly select needed columns.

**Suggested Answer:**
```sql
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
```

---

### Round 3: Python / Pandas

---

**Problem:** You have a CSV file `sales.csv` with columns: `order_id`, `product`, `quantity`, `price`, `order_date` (YYYY-MM-DD). Write a Python script using **pandas** to:
1. Read the CSV.
2. Compute a new column `revenue = quantity * price`.
3. Find the **total revenue per product** for **orders in Q1 2024** (January–March).
4. Return the result as a DataFrame sorted by total revenue descending.
Also, mention how you would handle a file that is **too large to fit in memory**.

**Candidate Answer:**
```python
import pandas as pd

df = pd.read_csv('sales.csv')
df['revenue'] = df['quantity'] * df['price']
df_q1 = df.filter(df['order_date'] >= '2024-01-01' & df['order_date'] < '2024-04-01')
df_q1_product_revenue = df_q1.groupby('product').agg({'revenue': 'sum'}).sort_values(ascending=False)
```
- If the file is too large to fit in the memory, try reading the file by chunk. Iterate over all the chunks and apply transformation into it, release when done on a chunk to free the space for the next chunk.

**Assessment:** **Partial**
- What was right: Understood overall flow. `revenue` calculation and `groupby.agg` are correct. Mentioned chunking.
- What was wrong:
  1. **`df.filter()` is incorrect:** `DataFrame.filter()` filters *columns* by label/regex, not rows by condition. Should use boolean indexing: `df[condition]`.
  2. **Operator precedence bug:** `&` binds tighter than `>=`. Need parentheses around each condition.
  3. **`order_date` is a string, not datetime:** Should use `parse_dates=['order_date']` in `read_csv`.
  4. **`sort_values()` is ambiguous:** Should specify column: `.sort_values('revenue', ascending=False)`.
  5. **Memory handling too vague:** Didn't explain how to aggregate *across* chunks (map-reduce pattern). Should mention PySpark / Dask / Polars for out-of-core processing.

**Suggested Answer:**
```python
import pandas as pd

df = pd.read_csv('sales.csv', parse_dates=['order_date'])
df['revenue'] = df['quantity'] * df['price']

q1_mask = (
    (df['order_date'] >= '2024-01-01') &
    (df['order_date'] < '2024-04-01')
)
df_q1 = df.loc[q1_mask]

result = (
    df_q1
    .groupby('product', as_index=False)
    .agg(total_revenue=('revenue', 'sum'))
    .sort_values('total_revenue', ascending=False)
    .reset_index(drop=True)
)
```

**Memory handling:**
1. **Chunked processing:** Use `pd.read_csv(..., chunksize=100_000)`. Aggregate per chunk, combine partial results.
2. **Better alternatives:** PySpark / Dask / Polars for out-of-core processing.
3. **DuckDB:** Query CSV directly without loading into memory.

---

### Round 4: PySpark

---

**PySpark Q1. Write PySpark code to compute the total completed transaction amount per user, and also the average amount per user. Return columns: user_id, total_amount, avg_amount.**

**PySpark Q2. The transaction_date is a STRING. Convert it to a proper Date type, then filter to transactions from Q1 2024 (Jan–Mar). For each product, compute the sum of amount in Q1 2024. Return product and q1_total.**

**PySpark Q3. What is the difference between groupBy().agg() and pivot() in PySpark? When would you use one over the other?**

**Candidate Answer (from `pyspark/candidate.py`):**
```python
# Q1
completed_txn = transactions.where(col("status") == "completed")
q1_agg = completed_txn.groupBy("user_id").agg(
    sum("amount").alias("total_amount"), avg("amount").alias("avg_amount")
)
q1_result = q1_agg.select("user_id", "total_amount", "avg_amount")

# Q2
q1_txn = transactions.where(
    (col("transaction_date") >= "2024-01-01") & (col("transaction_date") < "2024-04-01")
).withColumn("transaction_date", to_date(col("transaction_date")))
q2_result = (
    q2_txn.groupBy("product")
    .agg(sum("amount").alias("q1_total"))
    .select("product", "q1_total")
)

# Q3 (comment block)
"""
groupBy().agg(): group multiple rows into separate group, aggregate multiple columns within rows of each group
pivot(): split a column's values into separate corresponding columns
"""
```

**Assessment:**
- **Q1: Strong.** Clean, idiomatic PySpark.
- **Q2: Partial.**
  1. **NameError:** `q2_txn` is undefined; previous line defines `q1_txn`.
  2. **Wrong order:** Filtered using string comparison *before* converting to Date. Should convert first, then filter.
  3. Missing `to_date` format string.
- **Q3: Partial.** Definitions directionally correct but too brief. No use-case examples.

**Overall Round 4 Assessment:** **Partial** (Q1 Strong, Q2 Partial, Q3 Partial)

**Suggested Answers:**

**Q1:**
```python
from pyspark.sql.functions import col, sum as spark_sum, avg as spark_avg

q1_result = (
    transactions
    .filter(col("status") == "completed")
    .groupBy("user_id")
    .agg(
        spark_sum("amount").alias("total_amount"),
        spark_avg("amount").alias("avg_amount")
    )
    .orderBy(col("total_amount").desc())
)
```

**Q2:**
```python
from pyspark.sql.functions import col, to_date, sum as spark_sum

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
```

**Q3:**
- **`groupBy().agg()`:** Aggregates rows within groups into summary statistics. Output: long format. Use for standard metrics like "total revenue per product".
- **`pivot()`:** Rotates categorical column values into separate columns. Output: wide format. Use for crosstab/matrix views like "revenue per product per month".

---

### Round 5: System Design / Use Case

---

**Scenario:** Mid-size fintech / neobank, 5M MAU, 500K DAU, ~2,000 TPS peak. Needs real-time fraud detection (< 200ms), daily regulatory reporting (8 AM hard deadline), customer analytics (Looker + notebooks), and operational dashboards. Team: 3 DEs, 0 SRE. APRA compliance. Data must stay in Australia.

**Candidate Answer:**

1. **High-Level Architecture:**
   - Data from Postgres DB → enable Debezium (CDC) → Kafka topic → send to processor (streaming)
   - Data from external → gateway → processor → storage (lookup data)
   - **Hot path:** transactions data from the stream → fraud decision API → lookup info inside a feature store (Redis / DynamoDB) (sub-ms read) → return decision + update feature store
   - **Cold path:** txn data is ingested into a storage (batch) before at least 2 AM tomorrow → go through report creation script → run report creation at 8 AM

2. **Latency Tiers:**
   - Hot Path: ms latency for e2e call fraud decision
   - Cold path: batch, daily for report

3. **Data Modeling:**
   - Data in feature store is key/value based or document-based; make sure that the unique key is distributed evenly (unique id, key,...) to prevent hot read partition.
   - Data in cold path for reports: could apply transformation after data sunk in the storage. Separate models into layers (staging, intermediate, marts) → Use marts model for reporting

4. **Failure Handling:**
   - Hot path: as the sync API, apply circuit-breaker and fallback. If not success, open circuit breaker to a fallback → heuristic rule to determine fraud decision, mark as REVIEW later
   - Cold path: apply idempotent mechanism. Merge / upsert for deduplication, read with checkpoint

**Assessment:** **Partial → Strong** (borderline)

**Green Flags:**
- Asked clarifying questions before designing — excellent requirements gathering
- CDC (Debezium) from PostgreSQL — correct modern pattern
- Hot/cold path separation — correctly identified two latency tiers
- Feature store (Redis/DynamoDB) for sub-ms fraud lookups — appropriate for < 200ms SLA
- Circuit breaker + fallback for sync fraud API — exactly right
- REVIEW mode fallback — correct business decision for revenue paths (fail-open)
- Layered data modeling (staging, intermediate, marts) — correct medallion architecture

**Red Flags / Gaps:**
- Missing specific storage technologies for cold path (S3? Snowflake? BigQuery?)
- Missing analytics/BI pipeline entirely — where does Looker connect?
- Missing operational dashboards
- Cutting it close on regulatory deadline (only 6 hours buffer)
- No mention of data quality, lineage, or catalog for APRA compliance
- No PII handling / encryption
- No disaster recovery / RPO/RTO
- No scale estimation (2,000 TPS × 2 KB = 4 MB/s; ~120 TB/year raw)
- Checkpoint for cold path is slightly confused — more relevant to streaming

**Suggested Answer:**

**1. High-Level Architecture:**
- **Sources:** PostgreSQL → Debezium CDC → Kafka; External APIs → Kafka Connect
- **Hot path:** Fraud API → Feature Store (Redis/DynamoDB, sub-ms reads) → Decision → Event Log
- **Warm path:** Spark Streaming/Flink → Feature Store updates + alerting (seconds latency)
- **Cold path:** S3 (raw) → Delta Lake / Iceberg → Snowflake/BigQuery/Redshift (Australian regions) → dbt → Looker + notebooks
- **Orchestration:** Apache Airflow (managed)
- **Compliance:** PII encrypted at rest (KMS) and in transit (TLS 1.3), data catalog + lineage (Unity Catalog / DataHub)

**2. Latency Tiers:**
- **Online (< 100ms):** Fraud decision API. Synchronous. Cannot retry. Circuit breaker + fallback only.
- **Near Real-Time (seconds):** Feature store updates, anomaly alerts, operational dashboards.
- **Batch (hours):** Regulatory reporting, daily mart rebuilds, historical analytics.

**3. Data Modeling:**
- **Raw layer (Bronze):** Immutable event logs in S3 with Delta Lake/Iceberg. Source of truth.
- **Cleaned layer (Silver):** dbt models applying standardization, deduplication, PII masking.
- **Mart layer (Gold):** Star schema for BI, OBT for Looker, dedicated regulatory report tables.
- **Feature store:** Key-value for fraud. Document/JSON for complex nested features.

**4. Failure Handling:**
- **Hot path (sync API):** Circuit breaker + fallback. If feature store unreachable, fail-open with heuristic rules (e.g., allow under $100, flag above). Never retry synchronously. Immutable event log guarantees replay.
- **Cold path (batch):** Airflow retries with exponential backoff. dbt tests catch data quality issues. Partition overwrite for idempotency. Report generated by 6 AM with 2-hour buffer. If fails at 7:45 AM: fallback to yesterday's report + manual reconciliation (APRA requires documented exception process).
- **Disaster Recovery:** RPO: 1 hour. RTO: 4 hours for batch, immediate failover for hot path (multi-AZ Redis/DynamoDB).

---

### Round 6: Behavioral / Frequently Asked Questions

---

**Behavioral Q1. Tell me about a time when a data pipeline you built failed in production. What happened, how did you find out, and what did you do to fix it and prevent it from happening again?**

**Candidate Answer:**
There was a time when the data pipeline fails to ingest the daily data that run normally. After the auto retries of the pipeline are over, it still fails and send the alert through my email. The error is that the schema has been changed from the feature team without notification. First fire a notification to the stakeholder, relevant teams and assess if it is critical to fast-fix. To fix it, a process of changing the schema-on-write is made before the next daily run. Modify the schema constraint of the pipeline to ingest the new schema data, keep the old data separately for usage and backfill at the off-office hour. When fillback, create a rollback flow if the backfill is failed. Monitoring the pipeline for the next day and notice success once the pipeline back to normal for usage. To prevent it from happening again, enforce a data contract that only registered schema is loaded, whenever changed, it should go through a process to update the running data with new column, backfill the old data of the new column.

**Assessment:** **Partial → Strong** (borderline)
- What was right: Clear incident narrative with good structure. Auto-alerting via email. Correctly identified root cause: unannounced schema change. Communication to stakeholders. Backfill during off-hours. Rollback flow. Data contract as preventive measure.
- What was missing / could improve:
  1. No MTTR / impact quantification.
  2. "Schema-on-write" terminology confusion.
  3. No blameless postmortem process.
  4. Could mention dbt tests or Great Expectations to catch schema drift before failure.
  5. Grammar and clarity issues.

**Suggested Answer:**
> "I owned a daily ETL pipeline that materialized a `fact_orders` table for the finance team. One morning at 6 AM, our Airflow alerting (PagerDuty + Slack) fired because the `dbt run` failed with a `DatabaseError: column "discount_code" does not exist`. 
>
> I immediately checked the DAG logs and saw that an upstream microservice team had deployed a new app version at 2 AM that added `discount_code` to the `orders` table without notifying us. 
>
> **Impact:** The pipeline was blocked for 3 hours. The daily revenue report — which the CFO reviewed at 8 AM — was delayed. I quantified the blast radius: one downstream Looker dashboard and two scheduled email reports were stale.
>
> **Immediate fix:** I added `discount_code` as a nullable column to our staging model with a default `NULL`, re-ran the DAG, and validated row counts matched the previous day. I backfilled the past 7 days during off-peak hours (11 PM–1 AM) to ensure trend continuity.
>
> **Prevention:** I initiated a blameless postmortem with the microservice team. We agreed on three actions:
> 1. **Data contract:** They would publish an Avro/JSON schema to a registry (Confluent Schema Registry) and any breaking change required a 48-hour notice.
> 2. **dbt tests:** I added `not_null` and `accepted_values` tests to the staging model so schema drift would be caught at the *staging* layer, not the mart layer.
> 3. **Monitoring:** I added a Great Expectations checkpoint that validates upstream schema against a reference before the main transformation runs.
>
> The pipeline never had an unplanned schema failure again."

---

**Behavioral Q2. Describe a situation where you had a disagreement with a stakeholder about data requirements or definitions. How did you resolve it?**

**Candidate Answer:**
Once a time i had a disagreement with a stakeholder about the requirements. It is urgent to:
- clarify the unreasonable to the stakeholder
- assess the unqualified nature, impact to the product
- negotiate with some changes, another approach
- re-evaluate the goal and timeline for the requirements

**Assessment:** **Partial**
- What was right: Identified reasonable conflict-resolution framework. Mentioned impact assessment and timeline negotiation.
- What was wrong / missing:
  1. No concrete example — entirely generic.
  2. Grammar and tone: "clarify the unreasonable to the stakeholder" sounds confrontational.
  3. No resolution outcome.
  4. Missing empathy and communication skills.

**Suggested Answer:**
> "A product manager wanted a real-time 'unique active users' metric on a dashboard that refreshed every 5 minutes. I pushed back because computing an exact distinct count (`COUNT(DISTINCT user_id)`) on a 500M-row table every 5 minutes would cost ~$800/day in Snowflake compute and still not be truly real-time.
>
> Instead of saying 'no,' I asked *why* they needed it: they wanted to detect a marketing campaign spike within 15 minutes. I proposed an alternative:
> - **HyperLogLog approximate distinct count** in the stream (Flink) — 1% error, sub-second latency, near-zero cost.
> - A **daily exact count** in the warehouse for reconciliation.
> 
> We ran an A/B test: the PM looked at both dashboards for a week. The approximate metric caught the spike just as well. They dropped the 5-minute exact-count request. 
>
> **Lesson:** Always ask 'what business decision will this drive?' Sometimes stakeholders ask for X because they think X is the only way to get Y. Offer them Y directly."

---

**Behavioral Q3. Why do you want to leave your current role? What are you looking for in your next opportunity?**

**Candidate Answer:**
<personal> : give me your suggested answer

**Assessment:** N/A — Candidate requested suggested answer

**Suggested Answer:**
> "I've been at my current company for [X] years and have grown from [junior/mid] to owning the core analytics pipeline. I'm proud of what we've built, but I've reached a plateau: the data team is small and there isn't scope to work on streaming or distributed systems, which I'm deeply interested in.
>
> What I'm looking for next:
> 1. **Technical depth:** A team that operates at scale — where I can work on Kafka, Spark, and modern lakehouse architectures (Delta Lake / Iceberg).
> 2. **Impact:** A business where data is a first-class citizen — where the CEO asks questions that *only* the data platform can answer.
> 3. **Growth:** A mentorship culture where senior engineers invest in juniors, and where there's a path to Staff Engineer.
> 4. **Domain:** Fintech is exciting to me because the stakes are high — every pipeline affects revenue, compliance, and customer trust. That pressure forces rigor, and I thrive in that environment.
>
> I'm not leaving because I'm unhappy. I'm leaving because I want to be challenged by harder problems and surrounded by people who are even better than I am."

**Key principles for this answer:**
- **Never bad-mouth your current employer.** Focus on what you *want*, not what you're *escaping*.
- **Connect your desires to the company's strengths.**
- **Show ambition but not desperation.**
- **Be specific.** "I want to grow" is weak. "I want to design exactly-once stream processing pipelines" is strong.

---

## Final Scorecard

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Fundamentals | Partial → Strong | Q1 Strong; Q2 Partial (missed compute shift/dbt); Q3 borderline Strong (good concepts, missed partition-overwrite specifics) |
| SQL Proficiency | Partial | SQL Q1 Weak (syntax errors, flawed date logic); SQL Q2 Partial (correct pattern but syntax error and non-deterministic tie-breaking) |
| Python / Pandas | Partial | Correct flow but multiple bugs: wrong filter method, operator precedence, missing date parse, ambiguous sort_values. Memory answer was vague. |
| PySpark | Partial | Q1 Strong; Q2 Partial (runtime bug: undefined variable q2_txn, wrong order of to_date vs filter); Q3 Partial (brief, no use-case examples) |
| System Design | Partial → Strong | Excellent requirements gathering, hot/cold separation, circuit breaker, layered modeling. Gaps: missing BI/analytics pipeline, no specific tech choices, no PII/DR discussion. |
| Communication & Clarity | Partial | Good intent but frequent grammar issues, vague phrasing. Needs sharper articulation. |

**Overall Verdict: Mid-Level (L5) — Partial → Strong with coding weaknesses**

**Summary:**
- **Strengths:** Strong conceptual understanding of data architecture, excellent requirements gathering in system design, correct identification of production patterns (circuit breaker, idempotency, data contracts, hot/cold separation). Shows senior instincts in design despite mid-level coding gaps.
- **Weaknesses:** Coding rounds had syntax errors, runtime bugs, and imprecise API usage. SQL date functions were incorrect. Pandas filter method was wrong. PySpark had a NameError.
- **Recommendation for candidate:**
  1. Practice writing SQL queries in an actual engine before the real interview.
  2. Run every Python/PySpark script in an actual REPL before submitting.
  3. Prepare 3–4 STAR-format behavioral stories with real numbers and outcomes.
  4. In system design, always address *all* requirements explicitly.
  5. Work on English articulation — the ideas are good, but unclear phrasing undermines confidence.

---

**Mock Interview Complete.** Good luck with your real interview! 
