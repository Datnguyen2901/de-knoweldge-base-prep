## Fintech / Neobank Data Platform Architecture

**Context:** 5M MAU, 500K DAU, ~2,000 TPS peak. APRA compliance. Data sovereignty (Australia). Team: 3 DEs, 0 SRE.

### Latency Tiers

| Tier | Latency | Use Cases | Pattern |
|------|---------|-----------|---------|
| **Online** | < 100ms | Fraud decision API | Sync API, Feature Store lookup, Circuit Breaker + Fallback |
| **Near Real-Time** | Seconds | Feature updates, Anomaly alerts, Operational dashboards | Spark Streaming / Flink on Kafka |
| **Batch** | Hours | Regulatory reporting, Mart rebuilds, Historical analytics | Airflow + Spark + dbt, Partition overwrite |

### Architecture Diagram

```mermaid
graph TB
    subgraph Sources["📡 Data Sources"]
        PG[(PostgreSQL<br/>Microservices)]
        KAFKA_PAYMENTS["Kafka<br/>payment.completions"]
        EXTERNAL["External APIs<br/>(Identity, Credit Bureau)"]
    end

    subgraph Ingestion["🔄 Ingestion Layer"]
        DEBEZIUM["Debezium CDC"]
        KAFKA_CONNECT["Kafka Connect"]
        KAFKA_MAIN["Kafka Cluster<br/>(MSK / Confluent)"]
    end

    subgraph HotPath["🔥 Hot Path <br/>&lt; 200ms"]
        FRAUD_API["Fraud Decision API<br/>(API Gateway + Lambda)"]
        FEATURE_STORE["Feature Store<br/>(Redis / DynamoDB)<br/>Sub-ms reads"]
        RULES["Heuristic Rules<br/>(Circuit Breaker Fallback)"]
    end

    subgraph WarmPath["⚡ Warm Path <br/>Seconds"]
        STREAM_PROC["Stream Processor<br/>(Spark Streaming / Flink)"]
        FEATURE_UPDATE["Feature Store Update"]
        ALERTING["Anomaly Alerting<br/>(PagerDuty / Slack)"]
        OP_DASH["Operational Dashboards<br/>(Hourly refresh)"]
    end

    subgraph ColdPath["❄️ Cold / Batch Path <br/>Hours"]
        S3_RAW["S3 Raw Storage<br/>(Bronze Layer)"]
        DELTA["Delta Lake / Iceberg<br/>(ACID, Time Travel)"]
        AIRFLOW["Apache Airflow<br/>(Astronomer / MWAA)"]
        SPARK_BATCH["Spark Batch Jobs"]
        DBT["dbt Transformations<br/>(Silver + Gold)"]
    end

    subgraph Warehouse["🏛️ Data Warehouse"]
        WAREHOUSE[(Snowflake / BigQuery<br/>Australian Region)]
        STAGING["Staging (Silver)<br/>Cleaned, Deduplicated"]
        MARTS["Data Marts (Gold)<br/>Star Schema / OBT"]
        REG_REPORT["Regulatory Report Tables<br/>Exact Precision"]
    end

    subgraph Serving["📊 Serving Layer"]
        LOOKER["Looker BI<br/>Dashboards"]
        NOTEBOOKS["Jupyter / Databricks<br/>Notebooks"]
        REG_SYSTEM["APRA Regulatory<br/>Reporting System"]
    end

    subgraph Compliance["🔒 Compliance & Governance"]
        KMS["KMS Encryption<br/>At Rest + In Transit"]
        CATALOG["Data Catalog<br/>(Unity Catalog / DataHub)"]
        LINEAGE["Data Lineage<br/>Audit Trail"]
        MASKING["PII Masking<br/>Column-level RBAC"]
    end

    PG -->|CDC| DEBEZIUM
    DEBEZIUM --> KAFKA_MAIN
    KAFKA_PAYMENTS --> KAFKA_MAIN
    EXTERNAL -->|API Gateway| KAFKA_CONNECT
    KAFKA_CONNECT --> KAFKA_MAIN

    KAFKA_MAIN -->|Transaction Events| FRAUD_API
    FRAUD_API -->|Read Features| FEATURE_STORE
    FRAUD_API -->|Fallback| RULES
    FRAUD_API -->|Log Decision| KAFKA_MAIN

    KAFKA_MAIN -->|Stream| STREAM_PROC
    STREAM_PROC -->|Update Features| FEATURE_UPDATE
    FEATURE_UPDATE --> FEATURE_STORE
    STREAM_PROC -->|Alerts| ALERTING
    STREAM_PROC -->|Metrics| OP_DASH

    KAFKA_MAIN -->|Batch Sink| S3_RAW
    S3_RAW --> DELTA
    DELTA -->|Orchestrated by| AIRFLOW
    AIRFLOW -->|Triggers| SPARK_BATCH
    SPARK_BATCH -->|Load| WAREHOUSE
    WAREHOUSE -->|Transform| DBT
    DBT -->|Build| STAGING
    DBT -->|Build| MARTS
    DBT -->|Build| REG_REPORT

    MARTS --> LOOKER
    MARTS --> NOTEBOOKS
    REG_REPORT --> REG_SYSTEM

    S3_RAW -.->|Encrypted by| KMS
    WAREHOUSE -.->|Encrypted by| KMS
    DELTA -.->|Governed by| CATALOG
    DBT -.->|Lineage tracked| LINEAGE
    WAREHOUSE -.->|Access controlled| MASKING

    style FRAUD_API fill:#ff6b6b,stroke:#c0392b,stroke-width:3px,color:#fff
    style FEATURE_STORE fill:#ff6b6b,stroke:#c0392b,stroke-width:2px,color:#fff
    style RULES fill:#ff6b6b,stroke:#c0392b,stroke-width:2px,color:#fff
    style STREAM_PROC fill:#4ecdc4,stroke:#16a085,stroke-width:2px,color:#fff
    style FEATURE_UPDATE fill:#4ecdc4,stroke:#16a085,stroke-width:2px,color:#fff
    style ALERTING fill:#4ecdc4,stroke:#16a085,stroke-width:2px,color:#fff
    style OP_DASH fill:#4ecdc4,stroke:#16a085,stroke-width:2px,color:#fff
    style S3_RAW fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style DELTA fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style SPARK_BATCH fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style AIRFLOW fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style DBT fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style WAREHOUSE fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style STAGING fill:#45b7d1,stroke:#2980b9,stroke-width:2px,color:#fff
    style MARTS fill:#96ceb4,stroke:#27ae60,stroke-width:2px,color:#fff
    style REG_REPORT fill:#96ceb4,stroke:#27ae60,stroke-width:2px,color:#fff
    style LOOKER fill:#96ceb4,stroke:#27ae60,stroke-width:2px,color:#fff
    style NOTEBOOKS fill:#96ceb4,stroke:#27ae60,stroke-width:2px,color:#fff
    style REG_SYSTEM fill:#96ceb4,stroke:#27ae60,stroke-width:2px,color:#fff
```

### Technology Stack (Managed Services for 3-DE Team)

#### 🔥 Hot Path (Online < 200ms)
- **API Gateway:** AWS API Gateway / Azure API Management
- **Compute:** AWS Lambda / ECS Fargate (auto-scaling)
- **Feature Store:** AWS ElastiCache Redis (Cluster Mode) / DynamoDB (Global Tables in ap-southeast-2)
- **Circuit Breaker:** Resilience4j (Java) / py-breaker (Python) / AWS App Mesh

#### ⚡ Warm Path (Near Real-Time, Seconds)
- **Stream Processing:** Spark Structured Streaming on Databricks / AWS EMR / Flink on EKS
- **Messaging:** Kafka (MSK / Confluent Cloud) — 7-day retention minimum
- **Operational DB:** PostgreSQL read replicas / AWS Aurora for dashboard metadata

#### ❄️ Cold Path (Batch, Hours)
- **Object Storage:** AWS S3 (ap-southeast-2) — raw bronze layer
- **Table Format:** Delta Lake (Databricks) / Apache Iceberg (AWS Glue + Athena)
- **Orchestration:** Apache Airflow (Astronomer / AWS MWAA / GCP Cloud Composer)
- **Batch Compute:** Spark on Databricks / AWS EMR Serverless
- **Transformations:** dbt (dbt Core + dbt Cloud)
- **Warehouse:** Snowflake (AWS AU region) / BigQuery (AU region) / Redshift Serverless

#### 📊 Serving Layer
- **BI:** Looker / Tableau / Metabase on top of warehouse marts
- **Notebooks:** Databricks Notebooks / SageMaker Studio / JupyterHub
- **Regulatory:** Direct SQL exports + secure SFTP to APRA portal

#### 🔒 Compliance & Governance
- **Encryption:** AWS KMS (AES-256) at rest, TLS 1.3 in transit
- **Data Catalog:** Databricks Unity Catalog / AWS Glue Data Catalog + Apache Atlas
- **Lineage:** DataHub / OpenLineage integrated with dbt + Airflow
- **PII:** Column-level masking, row-level security, dynamic data masking in warehouse
- **Audit:** Immutable event log in Kafka + S3 with versioning

### Failure Handling

> 🚨 **Hot Path (Sync API):** Never retry synchronously — adds latency and cascades failures. Use **Circuit Breaker + Fallback**. If feature store is unreachable: fail-open with heuristic rules (allow < $100, flag REVIEW above). Immutable event log guarantees replay for later re-evaluation.

> 📋 **Cold Path (Batch):** Airflow retries with exponential backoff. dbt tests (not_null, unique, accepted_values) catch data quality issues. Partition overwrite for idempotency. Generate report by 6 AM with 2-hour buffer. If fails at 7:45 AM: fallback to yesterday's report + manual reconciliation per APRA exception process.

> 🔄 **Disaster Recovery:** RPO = 1 hour (Kafka retention + S3 cross-region replication to secondary AU region). RTO = 4 hours for batch, immediate failover for hot path (multi-AZ Redis / DynamoDB with auto-failover).

### Scale Estimates

- **Peak TPS:** 2,000 transactions/second
- **Avg Payload:** ~2 KB per transaction
- **Peak Throughput:** ~4 MB/s
- **Daily Volume:** ~150M AUD moved
- **Raw Storage (1 year):** ~120 TB (before compression)
- **Compressed (Parquet + Snappy):** ~30–40 TB
- **Warehouse Storage:** ~10–15 TB (deduplicated, curated marts)
