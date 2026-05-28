# Data Engineering System Design Interview — Comprehensive Guide

> **Purpose**: A complete framework for tackling data system design interviews at Staff / Principal Data Engineer level, integrating architecture components, trade-off analysis, production readiness, and interview delivery strategy.

---

## Table of Contents
1. [Interview Strategy & Delivery Framework](#1-interview-strategy--delivery-framework)
2. [The Core Lifecycle (Components & Flow)](#2-the-core-lifecycle-components--flow)
3. [Data Modeling & Consumption](#3-data-modeling--consumption)
4. [The Architectural Mindset (Thinking & Trade-offs)](#4-the-architectural-mindset-thinking--trade-offs)
5. [Scalability & Performance Deep-Dive](#5-scalability--performance-deep-dive)
6. [System Evaluation (Solution Criteria)](#6-system-evaluation-solution-criteria)
7. [Monitoring, Alerting, and Observability](#7-monitoring-alerting-and-observability)
8. [Security, Compliance & Disaster Recovery](#8-security-compliance--disaster-recovery)

---

## System Architecture Overview

### High-Level Data Platform Architecture

```mermaid
flowchart TB
    subgraph Sources["🔵 Data Sources"]
        A1[Application Databases<br/>Postgres / MySQL / MongoDB]
        A2[Event Streams<br/>Clickstream / IoT / Logs]
        A3[Third-Party APIs<br/>SaaS / Partners]
        A4[Files & Logs<br/>CSV / JSON / Parquet]
    end

    subgraph Ingestion["🟡 Ingestion Layer"]
        B1[Batch Ingestion<br/>Airflow / Spark / Glue]
        B2[Streaming Ingestion<br/>Kafka / Kinesis / PubSub]
        B3[CDC Pipelines<br/>Debezium / Fivetran]
        B4[API Connectors<br/>Custom / Airbyte]
    end

    subgraph Storage["🟢 Storage Layers"]
        C1[Raw Zone<br/>Data Lake S3 / GCS / Blob]
        C2[Processed Zone<br/>Delta Lake / Iceberg / Hudi]
        C3[Curated Warehouse<br/>Snowflake / BigQuery / Redshift]
        C4[Feature Store<br/>Tecton / Feast / SageMaker]
    end

    subgraph Processing["🟠 Transformation & Processing"]
        D1[Batch ETL/ELT<br/>dbt / Spark / Flink]
        D2[Stream Processing<br/>Flink / Kafka Streams / Spark Streaming]
        D3[ML Feature Engineering<br/>Spark / Python / SQL]
    end

    subgraph Serving["🔴 Serving & Consumption"]
        E1[BI & Analytics<br/>Tableau / Looker / Mode]
        E2[Reverse ETL<br/>Hightouch / Census / Airbyte]
        E3[ML Platforms<br/>SageMaker / Vertex AI / Databricks]
        E4[Operational APIs<br/>REST / GraphQL / Cache Layer]
    end

    subgraph Governance["🟣 Governance & Operations"]
        F1[Data Quality<br/>Great Expectations / Soda / Deequ]
        F2[Lineage & Catalog<br/>DataHub / Collibra / Amundsen]
        F3[Orchestration<br/>Airflow / Dagster / Prefect]
        F4[Monitoring<br/>Datadog / Prometheus / Monte Carlo]
    end

    Sources --> Ingestion
    Ingestion --> Storage
    Storage --> Processing
    Processing --> Storage
    Storage --> Serving
    Governance -.-> Ingestion
    Governance -.-> Processing
    Governance -.-> Storage
    Governance -.-> Serving
```

### Zone-Based Data Flow

```mermaid
flowchart LR
    subgraph Bronze["🥉 Bronze (Raw)"]
        B[Unstructured / Semi-structured<br/>Immutable<br/>Schema-on-read<br/>Partitioned by date]
    end

    subgraph Silver["🥈 Silver (Processed)"]
        S[Cleaned / Deduplicated<br/>Schema-enforced<br/>Standardized formats<br/>Idempotent pipelines]
    end

    subgraph Gold["🥇 Gold (Curated)"]
        G[Business-ready<br/>Aggregated / Modeled<br/>Optimized for query<br/>SLA-backed]
    end

    B -->|dbt / Spark<br/>Validation & Enrichment| S
    S -->|dbt / SQL<br/>Business Logic & Modeling| G
    G -->|BI / API / ML| Consumers[Data Consumers]
```

---

## 1. Interview Strategy & Delivery Framework

> **Goal**: Structure your answer so the interviewer can follow your reasoning and challenge specific areas.

### The 5-Step Interview Flow

```
┌─────────────────────────────────────────────────────────────────┐
│  Step 1: Clarify Requirements                                   │
│  ├── Functional: What metrics? What business questions?         │
│  ├── Non-Functional: SLA, volume, latency, retention, budget      │
│  └── Constraints: Compliance (APRA), existing tech stack          │
├─────────────────────────────────────────────────────────────────┤
│  Step 2: Estimate Scale                                         │
│  ├── Data volume per day / per second                           │
│  ├── Query concurrency (QPS for APIs, users for BI)             │
│  └── Growth projections (10x in 2 years?)                         │
├─────────────────────────────────────────────────────────────────┤
│  Step 3: Draw the High-Level Architecture                       │
│  ├── Draw boxes (Sources → Ingestion → Storage → Serving)       │
│  ├── Name specific technologies with justification              │
│  └── Highlight data flow direction                              │
├─────────────────────────────────────────────────────────────────┤
│  Step 4: Deep-Dive on 2–3 Critical Components                   │
│  ├── Pick areas based on interviewer interest                   │
│  ├── Discuss alternatives and justify your choice               │
│  └── Mention trade-offs (CAP, cost, complexity)                 │
├─────────────────────────────────────────────────────────────────┤
│  Step 5: Discuss Operations, Trade-offs, and Future Evolution   │
│  ├── Monitoring, on-call, disaster recovery                     │
│  ├── What if scale 10x? What breaks first?                      │
│  └── Data mesh / decentralization potential                     │
└─────────────────────────────────────────────────────────────────┘
```

### Time Allocation (45-minute interview)
- **0–5 min**: Requirements & scale
- **5–15 min**: High-level architecture diagram
- **15–30 min**: Deep-dive (streaming semantics, warehouse modeling, or compliance)
- **30–40 min**: Trade-offs, alternatives, and operational concerns
- **40–45 min**: Wrap-up and questions

---

## 2. The Core Lifecycle (Components & Flow)

### 2.1 Ingestion Patterns

```
┌─────────────────┐     ┌──────────────────┐
│   Batch Load    │     │   Streaming      │
├─────────────────┤     ├──────────────────┤
│ • Airflow DAGs  │     │ • Kafka / Kinesis│
│ • Cron + Spark  │     │ • Pub/Sub        │
│ • Fivetran      │     │ • Flink / Spark  │
│ • Glue / Data   │     │ • CDC (Debezium) │
│   Factory       │     │ • Event bus      │
├─────────────────┤     ├──────────────────┤
│ Hourly / Daily  │     │ Sub-second /     │
│ Full / Delta    │     │ Near-real-time   │
│ Idempotent      │     │ At-least-once /  │
│ Backfillable    │     │ Exactly-once     │
└─────────────────┘     └──────────────────┘
```

**When to use which?**
- **Batch**: Financial reporting, historical analysis, cost-sensitive workloads, complex joins.
- **Streaming**: Fraud detection, real-time recommendations, monitoring/alerting, operational dashboards.
- **Hybrid (Lambda / Kappa)**: Use streaming for real-time + batch for reconciliation and historical correction.

### 2.2 Storage Layers

| Layer | Technology | Purpose | Access Pattern |
|-------|-----------|---------|---------------|
| **Data Lake** | S3, GCS, ADLS, MinIO | Cheap, durable raw storage | Write-once, read-many |
| **Lakehouse** | Delta Lake, Iceberg, Hudi | ACID transactions on lake | Time travel, schema evolution |
| **Data Warehouse** | Snowflake, BigQuery, Redshift | Structured analytics, SQL | High-concurrency querying |
| **OLAP** | Druid, Pinot, ClickHouse | Real-time aggregations | Sub-second slice-and-dice |
| **Feature Store** | Tecton, Feast, SageMaker | ML feature serving | Low-latency feature retrieval |

### 2.3 Transformation & Orchestration

- **dbt**: SQL-based transformations, testing, documentation — best for warehouse-native ELT.
- **Apache Airflow**: DAG-based orchestration, dependency management, backfills.
- **Spark / Flink**: Large-scale distributed processing, stream processing, complex logic.
- **Dagster / Prefect**: Modern alternatives with better asset-based lineage and testing.

---

## 3. Data Modeling & Consumption

### 3.1 Modeling Approaches

```
┌─────────────────────────────────────────────────────────────┐
│                    Modeling Strategies                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  🌟 Kimball (Dimensional)                                   │
│     ├── Star / Snowflake schemas                            │
│     ├── Fact + Dimension tables                             │
│     └── Best for: BI reporting, intuitive for analysts      │
│                                                             │
│  🏛️ Data Vault                                              │
│     ├── Hubs, Links, Satellites                             │
│     ├── Audit-friendly, agile to source changes             │
│     └── Best for: Enterprise DWHs, regulatory environments  │
│                                                             │
│  📊 One Big Table (OBT) / Wide Tables                       │
│     ├── Denormalized, fast reads                            │
│     └── Best for: Feature stores, high-performance APIs     │
│                                                             │
│  🔗 Data Mesh (Domain-oriented)                           │
│     ├── Domain ownership of data products                   │
│     └── Best for: Large orgs, decentralization, scale       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Consumption Patterns

| Consumer | Pattern | Tools | Latency |
|----------|---------|-------|---------|
| **BI Analysts** | SQL queries on warehouse | Looker, Tableau, Mode | Seconds–minutes |
| **Data Scientists** | Notebook + feature store | Jupyter, Databricks, Tecton | Minutes |
| **Operational Apps** | Reverse ETL or API | Hightouch, Census, custom | Seconds |
| **ML Models (Online)** | Feature store serving | Feast, Tecton, Redis | Milliseconds |
| **Executives** | Pre-computed dashboards | Metric layers, Cube.dev | Sub-second |

### 3.3 Semantic / Metrics Layer
- Centralize metric definitions (e.g., "active user" = one source of truth).
- Tools: dbt metrics, Cube.dev, Looker LookML, MetricFlow.
- Prevents metric divergence across BI tools.

---

## 4. The Architectural Mindset (Thinking & Trade-offs)

### 4.1 Requirements Gathering

**Functional Requirements (What the system does):**
- What business metrics and reports are needed?
- Who are the consumers (analysts, ML, applications, regulators)?
- What are the data sources and their formats?

**Non-Functional Requirements (How the system behaves):**
- **Latency**: Batch (hourly/daily) vs. near-real-time (minutes) vs. real-time (sub-second).
- **Throughput**: Events per second, GB per day, expected growth.
- **Durability & Retention**: How long must data be retained? (e.g., 7 years for banking).
- **Freshness SLA**: "Dashboards must reflect data within 4 hours."
- **Cost budget**: Managed services vs. self-hosted trade-offs.

### 4.2 The CAP Theorem & PACELC

```
┌──────────────────────────────────────────────────────────┐
│  CAP Theorem: In a distributed system, you can only      │
│  guarantee 2 of 3 during a partition:                    │
│                                                          │
│     Consistency ─────┐                                   │
│     Availability ────┼──► Choose based on use case       │
│     Partition Tolerance ──┘ (always required)            │
│                                                          │
│  PACELC extends this:                                    │
│  If Partitioned (P) → choose Availability (A) or         │
│                       Consistency (C)                  │
│  Else (E) → choose Latency (L) or Consistency (C)      │
│                                                          │
│  Data Engineering Context:                               │
│  • Kafka: AP (favors availability, consumers handle)     │
│  • Snowflake: CP (strong consistency, slight latency)    │
│  • Delta Lake: C + P (serializable isolation on lake)    │
└──────────────────────────────────────────────────────────┘
```

### 4.3 Cost vs. Security vs. Performance

| Scenario | Trade-off | Decision Framework |
|----------|-----------|-------------------|
| Startup | Cost > Performance | S3 + Spark on EMR, open-source tools |
| Enterprise Bank | Security > Cost | Snowflake + private link, encryption everywhere |
| Real-time Product | Performance > Cost | Kinesis + DynamoDB + ElastiCache |
| Regulated Industry | Compliance > All | On-prem or sovereign cloud, full audit logs |

---

## 5. Scalability & Performance Deep-Dive

### 5.1 Handling Scale

```
┌─────────────────────────────────────────────────────────────┐
│  Scaling Strategies                                          │
├─────────────────────────────────────────────────────────────┤
│  Storage:                                                    │
│  ├── Partitioning: Time-based (dt=YYYY-MM-DD) for scans    │
│  ├── Bucketing: Hash-based for joins / deduplication         │
│  └── Compression: Parquet + Snappy/Zstd for columnar       │
│                                                              │
│  Compute:                                                    │
│  ├── Warehouse: Separate storage from compute (Snowflake)    │
│  ├── Streaming: Partition scaling, consumer groups           │
│  └── Autoscaling: Kubernetes / EMR auto-termination          │
│                                                              │
│  Query Performance:                                          │
│  ├── Materialized Views: Pre-compute aggregations            │
│  ├── Clustering keys: Sort data for filter pruning           │
│  └── Result caching: Warehouse-level and BI-tool caching      │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 Streaming-Specific Concerns

| Problem | Solution | Tooling |
|---------|----------|---------|
| Late-arriving data | Watermarks + allowed lateness | Flink, Spark Streaming |
| Backpressure | Dynamic buffering, partition expansion | Kafka, Kinesis |
| Exactly-once semantics | Idempotent consumers + transactional writes | Flink + Kafka, Spark + Delta |
| State management | Stateful operators with TTL | Flink State, Kafka Streams |

### 5.3 Cost Optimization (FinOps for Data)

- **Storage tiering**: S3 Standard → Infrequent Access → Glacier for cold data.
- **Compute on-demand vs. reserved**: Use reserved instances for predictable ETL; on-demand for ad-hoc.
- **Partition pruning**: Ensure queries filter on partition keys to avoid full scans.
- **Materialized views**: Reduce repeated expensive computations.
- **Deduplication strategy**: Merge-on-read vs. copy-on-write — choose based on read/write ratio.

---

## 6. System Evaluation (Solution Criteria)

### 6.1 Idempotency & Fault Tolerance

```
┌─────────────────────────────────────────────────────────────┐
│  Idempotency Checklist                                       │
├─────────────────────────────────────────────────────────────┤
│  ✅ Pipeline can be re-run for the same input without       │
│     creating duplicates                                      │
│  ✅ Upsert semantics (MERGE INTO) for target tables          │
│  ✅ Deterministic transformations (no random() in business   │
│     logic unless seeded)                                     │
│  ✅ Checkpoint / watermark tracking for stream consumers       │
│  ✅ Dead-letter queues for unprocessable records             │
│  ✅ Airflow retry policies with exponential backoff            │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 Data Quality & Governance

| Concern | Implementation | Tooling |
|---------|---------------|---------|
| **Schema Evolution** | Backward/forward compatible schemas, Confluent Schema Registry | Avro, Protobuf, Schema Registry |
| **Data Contracts** | SLAs between producers and consumers | dbt tests, Soda, custom |
| **Data Lineage** | Track table → table, column → column dependencies | DataHub, OpenLineage, Collibra |
| **Data Catalog** | Searchable metadata, ownership tags | Amundsen, DataHub, Alation |
| **SLIs / SLOs** | Freshness, volume, schema, distribution checks | Monte Carlo, Metaplane, custom dashboards |

### 6.3 Data Quality Checks by Zone

```mermaid
flowchart LR
    Bronze["Bronze (Raw)"]
    Silver["Silver (Cleaned)"]
    Gold["Gold (Curated)"]

    BQ["Quality Checks"]
    SQ["Quality Checks"]
    GQ["Quality Checks"]

    Bronze --> BQ -->|Schema valid?<br/>File arrived?<br/>Basic type checks| Silver
    Silver --> SQ -->|Uniqueness<br/>Referential integrity<br/>Null thresholds| Gold
    Gold --> GQ -->|Business logic<br/>Reconciliation<br/>Anomaly detection| Consumers
```

---

## 7. Monitoring, Alerting, and Observability

### 7.1 The Three Pillars of Data Observability

```
┌─────────────────────────────────────────────────────────────┐
│  1. Pipeline Health (Infrastructure)                         │
│     ├── Airflow DAG failure rate, task duration trends       │
│     ├── Kafka consumer lag, partition skew                   │
│     └── Spark job memory / spill metrics                     │
├─────────────────────────────────────────────────────────────┤
│  2. Data Health (Content)                                    │
│     ├── Freshness: "Table X hasn't updated in 4 hours"       │
│     ├── Volume: "Yesterday's load had 30% fewer rows"         │
│     ├── Schema: "New column appeared" / "Column type changed"│
│     └── Distribution: "Null rate jumped from 2% to 40%"      │
├─────────────────────────────────────────────────────────────┤
│  3. System Health (Platform)                                 │
│     ├── Warehouse credit consumption spikes                  │
│     ├── Query queue times and compilation latency            │
│     └── API latency and error rates for serving layer        │
└─────────────────────────────────────────────────────────────┘
```

### 7.2 Alerting Tiers

| Tier | Condition | Channel | Response |
|------|-----------|---------|----------|
| **P0 (Critical)** | Pipeline down, Gold table stale | PagerDuty / Phone | Page on-call immediately |
| **P1 (High)** | Schema drift, significant data quality failure | Slack / Email | Respond within 1 hour |
| **P2 (Warning)** | Consumer lag growing, cost spike | Slack / Dashboard | Investigate same day |
| **P3 (Info)** | Performance degradation trend | Dashboard only | Review in weekly ops |

---

## 8. Security, Compliance & Disaster Recovery

### 8.1 Security Layers

```mermaid
flowchart TB
    subgraph Perimeter["Perimeter"]
        P1[VPC / PrivateLink<br/>Firewall / WAF]
    end

    subgraph Access["Access Control"]
        A1[IAM / RBAC<br/>Row-level / Column-level Security]
    end

    subgraph Data["Data Protection"]
        D1[Encryption at Rest<br/>AES-256 / KMS]
        D2[Encryption in Transit<br/>TLS 1.3]
        D3[PII Masking / Tokenization<br/>Dynamic / Static]
    end

    subgraph Audit["Audit & Compliance"]
        E1[Audit Logs<br/>Who accessed what, when]
        E2[Data Lineage<br/>Provenance tracking]
        E3[Retention Policies<br/>Legal hold / GDPR deletion]
    end

    Perimeter --> Access --> Data --> Audit
```

### 8.2 Regulatory Compliance (APRA CPS 230 Context)

Given your banking interview context, specifically address:

| Requirement | Architectural Response |
|-------------|----------------------|
| **Data sovereignty** | Store data in-region; use sovereign cloud if required. |
| **Encryption** | End-to-end encryption; customer-managed keys (CMK) in KMS. |
| **Access logging** | Immutable audit trails for all data access and transformations. |
| **Lineage & provenance** | Full traceability from source to report for regulatory reporting. |
| **Operational resilience** | CPS 230 requires DR testing; architecture must support failover drills. |
| **Third-party risk** | Vendor assessments for managed services; exit strategy if vendor fails. |

### 8.3 Disaster Recovery (DR)

```
┌─────────────────────────────────────────────────────────────┐
│  Disaster Recovery Metrics                                   │
├─────────────────────────────────────────────────────────────┤
│  • RPO (Recovery Point Objective): Max acceptable data loss │
│    → "We can lose 15 minutes of data" (streaming backup)   │
│    → "We can lose 0 data" (synchronous replication)          │
│                                                              │
│  • RTO (Recovery Time Objective): Max acceptable downtime    │
│    → "Critical pipelines must restore within 1 hour"         │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  DR Strategies                                               │
├─────────────────────────────────────────────────────────────┤
│  • Backup & Restore: Cheap, high RPO/RTO (S3 cross-region)   │
│  • Pilot Light: Core systems always running, scale on DR    │
│  • Warm Standby: Reduced capacity replica, quick promotion   │
│  • Hot Standby / Multi-Active: Zero RPO, lowest RTO       │
└─────────────────────────────────────────────────────────────┘
```

### 8.4 Cross-Region Architecture

```mermaid
flowchart TB
    subgraph Primary["☀️ Primary Region (Active)"]
        P1[Airflow / Kafka]
        P2[S3 Primary]
        P3[Snowflake Primary]
    end

    subgraph Secondary["🌙 Secondary Region (Standby)"]
        S1[Airflow / Kafka Replica]
        S2[S3 Cross-Region Replication]
        S3[Snowflake Replication / Failover]
    end

    P1 -->|Replicate configs| S1
    P2 -->|CRR / Event-driven| S2
    P3 -->|Account replication| S3

    S3 -->|DNS / LB Failover| Users[Consumers]
```

---

## Quick Reference: Technology Choices by Scenario

| Scenario | Ingestion | Storage | Processing | Serving | Governance |
|----------|-----------|---------|------------|---------|------------|
| **Startup (cost-focused)** | Airbyte + Airflow | S3 + Postgres | dbt Core + Spark | Metabase | Great Expectations |
| **Scale-up (performance)** | Kafka + Debezium | S3 + Delta Lake | Flink + dbt | Looker + Redis | DataHub + Soda |
| **Enterprise (governance)** | Fivetran + Kafka | ADLS + Snowflake | Spark + dbt Cloud | Tableau + Hightouch | Collibra + Monte Carlo |
| **Banking (compliance)** | IBM InfoSphere + GoldenGate | On-prem + Snowflake (VPCE) | Spark + custom ETL | Internal BI + APIs | DataHub + internal audit |

---

## Final Checklist Before the Interview

```
□ Can I draw the architecture diagram from memory in under 5 minutes?
□ Can I justify each technology choice with 2 pros and 1 con?
□ Can I calculate rough capacity (storage, compute, network) for a given scenario?
□ Can I explain idempotency and exactly-once semantics clearly?
□ Can I discuss CAP theorem in the context of my chosen tools?
□ Can I outline a DR plan with RPO and RTO?
□ Can I describe how I would detect and alert on a data quality issue?
□ Can I speak to regulatory requirements relevant to the company/industry?
```

---

> **Pro Tip**: In the interview, always start by saying *"Before I propose a solution, I'd like to clarify the requirements and constraints..."* This immediately signals senior thinking and buys you time to structure your answer.
