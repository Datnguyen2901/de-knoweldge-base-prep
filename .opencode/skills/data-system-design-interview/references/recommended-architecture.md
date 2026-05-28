# 🛠️ Recommended Fixes — Data Platform Architecture (Fintech Interview)

> **Context**: Corrected architecture addressing all 8 critical issues raised by the interviewer.  
> **Design Principles**: Hot/Cold path separation, managed services for 3-person team, APRA compliance by default.

---

## 1. Overall Architecture: Hot Path vs. Cold Path

You must present **two separate pipelines** that share a single source of truth (Kafka), but serve completely different latency, availability, and consistency requirements.

```mermaid
flowchart TB
    subgraph Sources["Data Sources"]
        PG[(PostgreSQL<br/>Payments/Lending/Accounts)]
        K[Kafka<br/>Payment Completion Events]
        API[Third-Party APIs<br/>KYC / Credit Bureau]
    end

    subgraph HotPath["HOT PATH — Real-Time Fraud Scoring<br/>Target: p99 < 150ms"]
        CDC[Managed CDC<br/>AWS DMS / Debezium
        Confluent Cloud]
        KCC[Confluent Cloud Kafka]
        FLINK[Managed Flink<br/>Confluent / AWS Kinesis Analytics]
        FS[(Online Feature Store<br/>Redis Cloud / DynamoDB<br/>Tecton)]
        FRAUD[Fraud Scoring API<br/>AWS Lambda / ECS]
    end

    subgraph ColdPath["COLD PATH — Analytics & Reporting<br/>Target: Minutes to Hours"]
        S3[(S3 Raw / Bronze<br/>Parquet / Delta Lake)]
        SPARK[Spark / dbt
        AWS Glue / Databricks]
        DW[(Snowflake / BigQuery
        Curated / Gold)]
        BI[Looker / BI]
        ML[Jupyter / SageMaker
        Feature Store Offline]
    end

    subgraph Regulatory["Regulatory Report Pipeline<br/>Hard Deadline: 08:00 AEST"]
        BATCH[Airflow / Managed Workflow
        Daily 02:00 Start]
        VAL[Validation Layer
        Row counts / Sums / Recon]
        SFTP[SFTP Upload
        07:30 Delivery]
        STANDBY[Warm Standby Pipeline
        Cross-AZ / Cross-Region]
    end

    subgraph Governance["Governance & Compliance"]
        ENC[Encryption
KMS / TLS 1.3]
        AUDIT[Audit Log
CloudTrail + DataHub]
        DQ[Data Quality
Great Expectations / Soda]
        LINEAGE[DataHub / OpenLineage]
    end

    PG -->|CDC| KCC
    K --> KCC
    API -->|Batch Poll| S3

    KCC -->|Stream| FLINK
    FLINK -->|Update Features| FS
    FS -->|Serve <10ms| FRAUD

    KCC -->|Mirror / Replay| S3
    S3 -->|ELT| SPARK
    SPARK -->|Gold Tables| DW
    DW --> BI
    DW --> ML

    DW -->|T-1 Slice| BATCH
    BATCH --> VAL
    VAL --> SFTP
    STANDBY -.->|Failover| SFTP

    Governance -.-> HotPath
    Governance -.-> ColdPath
    Governance -.-> Regulatory
```

---

## 2. Fix #1: The Hot Path (Fraud Scoring in <150ms)

### Why This Exists
The fraud scoring API is called **synchronously** by the Payments service during transaction authorization. It cannot wait for a batch job. It needs **pre-computed, low-latency features**.

### Architecture

```
Kafka (Transactions) → Flink Stream Processing → Online Feature Store (Redis/DynamoDB)
                                                          ↓
                                          Fraud Scoring API (Lambda/ECS)
                                                          ↓
                                               APPROVE / REVIEW / DECLINE
```

### Technology Choices (Managed-First)

| Component | Recommended | Why |
|-----------|-------------|-----|
| **Streaming Compute** | **Confluent Cloud with Flink** or **AWS Managed Flink** | 3 engineers cannot operate self-managed Flink on K8s with 99.99% uptime. Managed gives auto-scaling, checkpointing, and backpressure handling out of the box. |
| **Online Feature Store** | **Redis Cloud** (VPC-peered) or **AWS DynamoDB** | Sub-millisecond reads at scale. Redis Cloud is managed and can be VPC-peered in-region. DynamoDB is serverless with predictable latency. Avoid self-hosted Redis. |
| **Fraud API Compute** | **AWS Fargate (ECS)** or **AWS Lambda** | Fargate for consistent low-latency with warm containers. Lambda is acceptable if you keep it provisioned to avoid cold starts. |

### Feature Examples Pre-Computed by Flink

| Feature | Computation Window | Update Frequency |
|---------|--------------------|------------------|
| `user_tx_count_5min` | Rolling 5 minutes | Real-time |
| `user_avg_tx_amount_1h` | Rolling 1 hour | Real-time |
| `user_velocity_score` | Deviation from 30-day average | Real-time |
| `device_fingerprint_match` | Last seen device vs. current | Per transaction |
| `merchant_risk_score` | Historical chargeback rate at merchant | Daily refresh from cold path |

### Key Design Decisions
- **Dual-write to Kafka + Feature Store**: Flink writes to both the online store (for API serving) and back to Kafka (for cold path audit trail).
- **Feature freshness SLA**: 99.9% of features updated within 5 seconds of transaction event.
- **Fail-open behavior**: If feature store is unreachable, fraud API returns `REVIEW` (safe default) rather than blocking payments.

---

## 3. Fix #2: The Cold Path (Analytics, ML, Reporting)

### Architecture

```
Kafka → S3 (Bronze) → Spark/dbt (Silver) → Snowflake/BigQuery (Gold) → BI / ML / Reports
```

### Technology Choices

| Component | Recommended | Why |
|-----------|-------------|-----|
| **Raw Storage** | **S3 with Delta Lake** | ACID transactions, time travel, schema evolution. At 15M txns/day, Parquet + Delta gives compression and columnar query performance. |
| **Batch Processing** | **dbt Cloud + Snowflake** | 3 engineers can own this. dbt handles testing, documentation, and lineage natively. Snowflake separates storage/compute and has native Australian region. |
| **Reconciliation / Heavy ETL** | **Spark on AWS Glue** or **Databricks Serverless** | For the daily regulatory report validation (row counts, sum checks), Spark handles large-scale cross-table reconciliation better than pure SQL. |

### Zone Definitions

| Zone | Location | Format | Purpose | Retention |
|------|----------|--------|---------|-----------|
| **Bronze (Raw)** | S3 | Delta Lake / Parquet | Immutable raw events and CDC snapshots | 7 years |
| **Silver (Cleaned)** | S3 or Snowflake external tables | Parquet | Deduplicated, schema-validated, PII-tokenized | 7 years |
| **Gold (Curated)** | Snowflake | Native tables | Business-ready aggregates, star schema | 2 years |

### Partitioning Strategy
- **Bronze**: `s3://bucket/bronze/payments/dt=2024-01-01/hour=14/`
- **Silver**: Same as Bronze, but also **bucketed by `customer_id`** for fast single-customer lookups (fraud investigation).
- **Gold**: Partitioned by `dt` for daily regulatory slice; clustered by `merchant_id` for BI performance.

---

## 4. Fix #3: Regulatory Report Pipeline (The 8 AM Hard Deadline)

### The Pipeline

```
02:00 AEST: Airflow DAG triggers (T-1 slice: yesterday 00:00–23:59)
    ↓
02:05: Snowflake export to S3 (Parquet/CSV per regulator spec)
    ↓
02:30: Spark validation job
         ├── Row count matches Gold table count
         ├── Sum of transaction_amount matches GL reconciliation
         ├── No nulls in mandatory fields
         └── Schema matches regulator template
    ↓
03:00: PII masking applied (if report is summary-level)
    ↓
03:30: File encrypted (PGP) and moved to staging SFTP bucket
    ↓
07:00: Automated SFTP push to regulator (or available for ops to trigger)
    ↓
07:30: Delivery confirmation + audit log written
    ↓
08:00: SLA checkpoint — if not confirmed, P0 alert fires
```

### Failure Recovery

| Scenario | Response |
|----------|----------|
| **Job fails at 02:30 (validation error)** | Auto-retry 2x with exponential backoff. If still failing, P1 alert to on-call. On-call has 4.5 hours to fix before 8 AM deadline. |
| **Infrastructure failure at 06:00** | **Warm standby pipeline** runs in alternate AZ / cross-region. Same Airflow DAG registered in secondary region with cross-region Snowflake replication. |
| **Data quality failure (recon mismatch)** | Pipeline halts. Alert to risk team. Manual investigation required. **This is the correct behavior** — never send a bad report to a regulator. |
| **SFTP network failure at 07:30** | Retry every 5 minutes. After 3 failures, ops manual upload via secure portal (documented runbook). |

### Idempotency
- The Airflow DAG is parameterized by `execution_date` (T-1).
- If re-run, it **overwrites** the staging file in S3 and re-validates.
- Snowflake query uses `dt = execution_date` partition pruning — no accidental full-table scans.

---

## 5. Fix #4: CDC Design (Real-Time, Not Just Historical)

### Technology: AWS DMS (Managed) or Debezium via Confluent Cloud

**Recommendation**: **AWS Database Migration Service (DMS)** for initial phase.
- **Why**: Fully managed. No connector management. Native integration with S3 and Kafka.
- **Tables captured**: All tables in Payments, Lending, and Accounts microservices.
- **Initial load**: DMS performs a one-time full table dump to S3 (Bronze historical snapshot), then switches to CDC mode.

### Handling Schema Changes
- **PostgreSQL logical replication** captures `ALTER TABLE` events.
- **Confluent Schema Registry** enforces Avro/Protobuf schemas.
- **Delta Lake `mergeSchema`** allows Bronze tables to evolve gracefully.
- **Policy**: All schema changes must be backward-compatible for 1 week (add-only columns, no renames without dual-writing).

### Replication Lag Monitoring
- Alert if DMS replication lag > 60 seconds for > 5 minutes.
- During PostgreSQL bulk updates (e.g., end-of-month interest accrual), lag can spike. Pre-warn the risk team to expect feature store staleness.

---

## 6. Fix #5: Storage Format & Schema Evolution

### S3 Storage Details

```
s3://fintech-data-lake-prod-au/
├── bronze/
│   ├── payments_transactions/
│   │   ├── dt=2024-01-01/
│   │   │   ├── hour=00/
│   │   │   │   └── part-00001.parquet
│   │   │   └── ...
│   │   └── _delta_log/
│   ├── lending_applications/
│   └── accounts_users/
├── silver/
│   └── ... (same structure, cleaned + tokenized)
└── regulatory/
    └── dt=2024-01-01/
        └── report_transactions_apra_20240101.csv.pgp
```

### Format Choices

| Layer | Format | Justification |
|-------|--------|--------------|
| **Bronze** | **Parquet + Delta Lake** | Columnar compression (10x vs CSV). Time travel for audit. ACID guarantees for concurrent CDC + batch writes. |
| **Silver** | **Parquet** | Read-optimized for Spark/dbt. Partitioned + bucketed. |
| **Gold (Warehouse)** | **Snowflake native micro-partitions** | No file management. Automatic clustering. Separate compute scaling. |
| **Online Feature Store** | **Redis HASH / DynamoDB items** | Key-value optimized for point lookups. |

### Schema Evolution Handling
- **Schema Registry**: All Kafka topics use Confluent Schema Registry with backward-compatible Avro.
- **Delta Lake `MERGE`**: Silver jobs use `mergeSchema = true` to gracefully handle new columns.
- **Data Contract**: Producers (microservices) register schemas. Consumers (data platform) validate. Breaking changes block deployment via CI/CD gate.

---

## 7. Fix #6: Governance, Compliance & Security (APRA-Ready)

### Encryption

| Layer | Mechanism | Key Management |
|-------|-----------|--------------|
| **S3 at rest** | SSE-KMS (Customer-managed key in AWS KMS AU) | KMS key rotation every 90 days. |
| **Kafka in transit** | TLS 1.3 | Confluent Cloud managed. |
| **Snowflake** | Tri-secret secure + customer-managed key | Snowflake native. |
| **Feature Store (Redis)** | TLS in transit, AES-256 at rest | Redis Cloud VPC peered, no public endpoint. |
| **Regulatory report** | PGP encryption per regulator spec | Dedicated PGP key pair stored in AWS Secrets Manager. |

### PII Handling
- **Tokenization in Silver layer**: `customer_id` → UUID token using Vault or AWS tokenization. Original `customer_id` never lands in Gold unless required.
- **Column-level masking in Snowflake**: Support agents see last-4 digits of card only. Analysts see fully tokenized IDs.
- **Data access audit**: Every query in Snowflake is logged via `ACCOUNT_USAGE` views. Every S3 access is logged via CloudTrail. Logs immutable for 7 years.

### Data Lineage (APRA Audit Requirement)
- **Tool**: **DataHub** or **OpenLineage** integrated with dbt, Airflow, and Snowflake.
- **Coverage**: Source table → Kafka topic → S3 file → dbt model → Snowflake table → BI dashboard / Regulatory report.
- **Column-level lineage**: Regulator asks: *"Show me every transformation of `transaction_amount` from Postgres to report.*" DataHub answers this in <2 minutes.

### Operational Resilience (CPS 230)
- **Quarterly DR drills**: Fail primary Snowflake account, promote secondary. Validate RTO < 4 hours for critical pipelines.
- **Immutable audit trail**: All lineage, access logs, and pipeline runs stored in write-once S3 bucket with object lock.

---

## 8. Fix #7: Team Reality Check — Managed Service Roster

With **3 data engineers and no SRE**, every self-hosted component is a liability. Here is the managed-first roster:

| Component | Managed Choice | Avoid |
|-----------|---------------|-------|
| **Kafka** | Confluent Cloud (AU region) | Self-managed Kafka on EC2/K8s |
| **Flink** | Confluent Cloud Flink or AWS Managed Flink | Self-managed Flink on K8s |
| **CDC** | AWS DMS | Self-managed Debezium |
| **Workflow Orchestration** | Astronomer (managed Airflow) or AWS Step Functions | Self-managed Airflow on EC2 |
| **Warehouse** | Snowflake (AU region) | Self-managed Presto/Trino cluster |
| **Feature Store Online** | Redis Cloud / DynamoDB | Self-hosted Redis cluster |
| **Feature Store Offline** | Snowflake (native) + Feast (managed) | Self-managed Feast on K8s |
| **BI** | Looker Cloud | Self-hosted Metabase/Superset |
| **Data Quality** | Soda Cloud or dbt tests | Self-hosted Great Expectations infra |
| **Lineage** | DataHub Cloud / Acryl | Self-hosted DataHub on K8s |

### What the Team Actually Operates
- dbt project code (SQL + tests).
- Airflow DAG definitions.
- Snowflake RBAC, warehousing, and cost monitoring.
- Feature engineering logic in Flink SQL.
- Monitoring dashboards and alert thresholds.

**Everything else is SaaS/PaaS with Terraform/IaC definitions.**

---

## 9. Fix #8: Monitoring & Alerting Tiers

| Tier | Metric | Condition | Response |
|------|--------|-----------|----------|
| **P0** | Fraud feature store unavailable | p99 read latency > 100ms for 2 min | Page on-call immediately. Fail-open to `REVIEW` mode. |
| **P0** | Regulatory report not delivered | 07:45 AEST and no SFTP confirmation | Page + auto-escalate to risk officer. |
| **P1** | Kafka consumer lag (Flink) | Lag > 10,000 messages for 5 min | Slack alert. Engineer investigates within 30 min. |
| **P1** | dbt test failure (Gold table) | freshness anomaly or schema test fail | Slack alert. Block downstream BI refresh. |
| **P2** | Snowflake credit consumption | 2x daily average | Email + dashboard review. |
| **P2** | S3 replication lag | Cross-region replication > 1 hour | Ticket for next business day. |

---

## 10. Summary Checklist for Interview Delivery

When you redraw this in the interview, make sure you explicitly say:

- [ ] **"There are two paths: hot for fraud, cold for analytics. They share Kafka as the source of truth but separate at ingestion."**
- [ ] **"Fraud scoring uses an online feature store (Redis/DynamoDB) because a data warehouse cannot serve APIs in 150ms."**
- [ ] **"The regulatory report is a dedicated batch pipeline starting at 2 AM with validation, PGP encryption, and warm standby for the 8 AM SLA."**
- [ ] **"CDC is managed via AWS DMS with initial full load to S3, then continuous replication to Kafka."**
- [ ] **"Storage is Delta Lake on S3 for Bronze, partitioned by date and bucketed by customer for fast lookups."**
- [ ] **"Everything is managed service because we have 3 engineers and no SRE."**
- [ ] **"Compliance is built in: SSE-KMS encryption, column-level masking, DataHub lineage, and immutable CloudTrail audit logs for APRA."**

---

**End of Recommended Fixes**
