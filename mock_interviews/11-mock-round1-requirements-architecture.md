# 🎤 Data Engineering System Design Interview — Q&A Tracker

> **Interviewer Role**: Senior Staff Data Engineer at fintech / neobank  
> **Candidate Task**: Design end-to-end data platform for 5M MAU fintech (fraud detection, regulatory reporting, analytics, ops dashboards)  
> **Time Elapsed**: ~5 minutes  
> **Phase**: Requirements Clarification → High-Level Architecture

---

## 📊 Interview Scorecard Summary

| Dimension | Candidate Rating | Notes |
|-----------|-----------------|-------|
| **Requirements Gathering** | ⚠️ Partial | Asked some functional questions, missed scale, SLAs, compliance, and source breadth. Asked a solution-oriented question instead of a requirements-oriented one. |
| **System Thinking** | ⏳ TBD | Architecture not yet presented. |
| **Trade-off Analysis** | ⏳ TBD | Not yet tested. |
| **Operational Rigor** | ⏳ TBD | Not yet tested. |

---

## Round 1: Requirements Clarification

### 🔴 Question 1 — Interviewer Prompt

> *"What questions would you ask me (the business/product stakeholder) to clarify requirements before you start designing? Give me your list of clarifications — functional and non-functional — and then tell me what scale assumptions you'd make."*

---

### 🟡 Candidate Answer (Actual)

The candidate asked:

1. **"Is fraud detection an API-based call feature or is it integrated into the data pipeline?"**
2. **"What is the window time of the regulatory reporting (from yesterday 12 AM to today 12 AM)?"**
3. **"Customer analytics need dedicated gold tables?"**

---

### 🟢 Recommended / Strong Answer (What a Staff+ candidate should say)

A strong candidate should open with a structured framework and ask questions across **five dimensions** before touching architecture:

#### **A. Scale & Volume (Non-Functional)**
- "What is the peak transaction throughput (TPS) and expected growth over 2 years?"
- "What is the daily data volume in GB/TB across all sources?"
- "How many concurrent users will hit dashboards and analytics tools?"
- "What is the cardinality of the data (e.g., unique customers, unique merchants)?"

**Why this matters**: 100 TPS vs. 10,000 TPS completely changes the ingestion, streaming, and storage technology choices. Fraud detection at 5,000 TPS requires Flink/Kafka Streams + a low-latency feature store; at 100 TPS, you could get away with simpler architectures.

#### **B. SLAs & Latency Requirements (Non-Functional)**
- "You mentioned sub-200ms fraud detection. What is the p50 vs. p99 latency requirement, and what is the availability target (e.g., 99.9%, 99.99%)?"
- "For the regulatory report, what is the RTO if the pipeline fails at 6 AM? Is there a grace period or business penalty for being 5 minutes late?"
- "How fresh do operational dashboards need to be — real-time, 5-minute lag, or hourly?"
- "What is the tolerance for false positives/negatives in fraud detection?"

**Why this matters**: 99.99% availability requires multi-region active-active setups. A hard 8 AM deadline with no grace period requires checkpointing, idempotent retries, and potentially a warm standby pipeline.

#### **C. Data Sources & Integration (Functional)**
- "Which microservices need to be ingested — just Payments, or also Lending, Accounts, KYC, and third-party sources (credit bureaus, device fingerprinting)?"
- "Is there existing CDC from PostgreSQL, or do we need to build it?"
- "What is the current Kafka event coverage — are all critical business events present, or only a subset?"
- "Are there batch files from partners (e.g., settlement files from payment networks)?"

**Why this matters**: If Kafka only emits payment completion events, you miss loan applications, account openings, and user profile updates — all critical for fraud and analytics. Third-party sources may require SFTP/API polling, not just streaming.

#### **D. Security, Compliance & Governance (Non-Functional)**
- "What regulatory framework applies — APRA CPS 234, CPS 230, GDPR, PCI-DSS?"
- "Are there data residency requirements (must stay in Australia)?"
- "How is PII / sensitive data classified, and what are the encryption requirements at rest and in transit?"
- "Do we need column-level masking or row-level security for different teams?"
- "What is the retention policy per data type, and are there legal hold requirements?"

**Why this matters**: APRA CPS 230 requires operational resilience testing. PCI-DSS affects how cardholder data flows through the platform. Data residency rules out some global cloud services or cross-region replication. These constraints heavily influence tool selection.

#### **E. Team, Budget & Operational Constraints (Non-Functional)**
- "What is the team size and expertise — do they have Kafka/Flink experience, or is managed service preferred?"
- "What is the budget posture — optimize for cost or time-to-market?"
- "Is there existing tooling we must integrate with (e.g., Airflow, specific BI tools)?"
- "Who is on-call for data platform incidents today?"

**Why this matters**: A team of 3 data engineers cannot operate a self-managed Kubernetes + Kafka + Flink stack 24/7 without burnout. This pushes choices toward managed services (Confluent, Snowflake, Fivetran) despite higher cost.

#### **F. Consumer Requirements (Functional)**
- "For customer analytics, is the workload primarily ad-hoc SQL, scheduled dashboards, or ML model training?"
- "What tools do the growth team currently use (Looker, Tableau, Python notebooks)?"
- "For operational dashboards, who are the users — executives needing high-level KPIs, or support agents needing row-level transaction details?"

**Why this matters**: "Dedicated gold tables?" is a premature solution. You need to understand the access patterns first. Ad-hoc analysts need a warehouse; ML engineers need a feature store; support agents may need a low-latency operational database.

---

## 🔍 Interviewer Feedback & What to Notice

### ⚠️ Critical Gaps in the Candidate's Answer

| Gap | Impact in Interview | What Interviewers Notice |
|-----|--------------------|----------------------|
| **No scale questions asked** | Candidate may propose a Snowflake-only architecture that collapses at 5,000 TPS streaming ingest, or massively over-engineer a Kubernetes+Flink cluster for 100 TPS. | Lack of capacity planning instinct. Junior-level thinking. |
| **No SLA/SLO questions** | Candidate cannot design for availability or latency guarantees. "Sub-200ms" is mentioned but not broken down into p50/p99. | Doesn't understand production-grade reliability engineering. |
| **No compliance/security questions** | Candidate may propose storing raw PII in S3 without encryption, or suggest US-based managed services violating data residency. | Dangerous for fintech. Shows lack of domain awareness. Could be a reject signal. |
| **"Dedicated gold tables?" is a solution, not a requirement** | Candidate is pattern-matching ("I heard data mesh has gold tables") instead of understanding the consumer's actual need. | Signals rote memorization over first-principles thinking. |
| **No source inventory** | Candidate doesn't know what they're ingesting, so their architecture may miss critical pipelines (e.g., lending events for holistic fraud). | Incomplete scope understanding. |

### ✅ What the Candidate Did Well

- **Asked about fraud detection integration pattern** — this is the most critical architectural fork in the entire design. API-based fraud scoring demands an online feature store and real-time stream processing; batch-based would be a completely different architecture. This shows awareness of serving-layer requirements.
- **Asked about reporting window** — necessary for defining the batch ETL slice and scheduling logic.

---

## 📋 Stakeholder Answers (Provided by Interviewer)

| Question | Answer |
|----------|--------|
| **Fraud detection model** | **API call from Payments service**. The `fraud-scoring-service` must return `APPROVE / REVIEW / DECLINE` within **150ms p99**. Features must include transaction history and user behavior. |
| **Reporting window** | **T-1 00:00 to T-1 23:59 AEST**. Report must land on regulator SFTP by **08:00 AEST daily**. No grace period. Late submission = regulatory scrutiny. |
| **Customer analytics** | Growth team uses **Looker + Python notebooks**. Pre-computed segments updated daily. Ad-hoc cohort analysis. Churn model retrained weekly. |
| **Payment volume** | **~5,000 TPS peak** (~15M transactions/day) |
| **Kafka events today** | Only payment completion events. No CDC. No lending events. |
| **Data retention** | **7 years** transactions (regulatory). 2 years analytics. |
| **Compliance** | **APRA CPS 234 / CPS 230 equivalent**. PII encrypted. Data must not leave Australia. Full audit trail required. |
| **Team size** | 3 data engineers, 2 ML engineers. No dedicated SRE. |
| **Budget posture** | Managed services preferred to reduce ops burden, but sensitive to Snowflake compute costs. |

---

## 🎯 Key Takeaways for the Candidate

### Before Moving to Architecture, the Candidate Should Internalize:

1. **This is a high-throughput, regulated fintech** — not a generic "data pipeline" problem. Every tool choice must be defendable under APRA scrutiny.
2. **Streaming is mandatory, not optional** — 5,000 TPS + real-time fraud + operational dashboards means batch-only is non-viable.
3. **Team constraints force managed services** — 3 engineers cannot self-manage Kafka, Flink, and a data warehouse with 99.99% uptime.
4. **The biggest gap is CDC and source coverage** — Current Kafka only covers payment completions. The candidate must propose CDC for PostgreSQL and new event instrumentation for lending/accounts.
5. **Fraud detection is the hardest technical constraint** — 150ms p99 latency forces a dedicated low-latency serving path (feature store + online API) separate from the analytical warehouse path.

### Red Flags the Interviewer Will Watch For in the Architecture Round:

- ❌ Proposing batch-only ingestion for fraud detection.
- ❌ Suggesting raw PII lands in S3 without encryption or tokenization.
- ❌ Designing for self-managed Kafka/Flink with a 3-person team.
- ❌ Ignoring the 8 AM hard deadline (e.g., no retry logic, no warm standby).
- ❌ Conflating the online fraud serving path with the batch analytics warehouse.
- ❌ Forgetting data lineage / audit logging (APRA requirement).

### Green Flags the Interviewer Wants to See:

- ✅ Clear separation of **hot path** (fraud scoring, <150ms) and **cold path** (analytics, reporting, ML).
- ✅ Managed services with justification (Confluent Cloud, Snowflake, AWS Managed Flink).
- ✅ CDC from PostgreSQL using Debezium or AWS DMS.
- ✅ Zone-based storage (Bronze/Silver/Gold or Raw/Processed/Curated).
- ✅ Feature store (Feast / Tecton / Redis) for online fraud features.
- ✅ Idempotent, checkpointed pipelines with SLAs and alerting.
- ✅ Column-level encryption / tokenization for PII.
- ✅ Data lineage and audit logging built in from day one.

---

## ⏭️ Next Round: High-Level Architecture

**Interviewer prompt (pending candidate response):**

> *"Draw the high-level architecture. I want to see: data sources and how you ingest them; ingestion layer (batch, streaming, CDC) with specific tools and justification; storage layer (raw, processed, serving) with formats and rationale; processing layer (how fraud features, regulatory reports, and analytics models are produced); serving layer (how fraud scores are served in 150ms, how reports are delivered, how dashboards are consumed); and governance/ops (quality, lineage, compliance). You have ~10 minutes. I'll interrupt with hard questions."*

**Candidate status**: Ready to present architecture.

---

## Round 2: High-Level Architecture Presentation & Grilling

### 🔴 Question 2 — Interviewer Prompt

> *"Draw the high-level architecture. I want to see: data sources and how you ingest them; ingestion layer (batch, streaming, CDC) with specific tools and justification; storage layer (raw, processed, serving) with formats and rationale; processing layer (how fraud features, regulatory reports, and analytics models are produced); serving layer (how fraud scores are served in 150ms, how reports are delivered, how dashboards are consumed); and governance/ops (quality, lineage, compliance). You have ~10 minutes. I'll interrupt with hard questions."*

---

### 🟡 Candidate Answer (Actual)

The candidate presented the following architecture verbally:

1. **Ingestion**: Kafka topic (Payments) → Spark Structured Streaming / Flink. Should setup CDC for historical data and auditing/reconciliation.
2. **Processing**: Feed streaming data into **a batch** and call Fraud Detection API. Store streaming data for offline store.
3. **Storage**: Data lake (S3) with lifecycle policies. Raw transaction data partitioned by date (because reporting is daily).
4. **Serving**: Store fraud detection results to **lookup tables**. Dashboards and reports consume from those tables, served by data warehouse compute.
5. **Governance/Ops**: Quality tests integrated at each stage. Lineage tool to track source to destination (dbt transformations into exposures with docs). Compliance via security gates when pushing to S3/warehouse, or data contract scans.

---

### 🔥 Interviewer Grilling — 8 Critical Issues Raised

#### Issue #1: Conflated Batch with Real-Time Fraud Detection

**Interviewer**: *"You said 'feed the streaming data into a batch and call Fraud detection API.' Fraud scoring is a synchronous API call during transaction authorization — 150ms p99. You cannot batch an authorization decision. Where is your online feature store?"*

**Candidate Gap**: No hot path separation. Proposed batch processing for a synchronous sub-200ms API requirement.

**Recommended Fix**: 
- Separate **Hot Path** (real-time) from **Cold Path** (batch/analytics).
- Hot path: Kafka → Flink → **Online Feature Store (Redis/DynamoDB)** → Fraud Scoring API.
- Features are pre-computed by streaming aggregations and served in <10ms.

---

#### Issue #2: No Hot Path vs. Cold Path Separation

**Interviewer**: *"Your diagram has one pipeline doing everything. In fintech, the fraud API and the BI dashboard cannot read from the same store. One needs milliseconds, the other needs seconds."*

**Candidate Gap**: Single unified pipeline proposed. No awareness that different consumers have incompatible latency requirements.

**Recommended Fix**:
- **Hot Path**: Kafka → Flink → Feature Store → Fraud API (sub-150ms).
- **Cold Path**: Kafka/S3 → Spark/dbt → Snowflake → BI / ML / Reports (minutes-hours).
- Both share the Kafka event log as source of truth.

---

#### Issue #3: "Lookup Tables" Is Ambiguous and Wrong

**Interviewer**: *"You said 'store fraud detection result to lookup tables' and that dashboards/reports also consume from those tables. A lookup table in a warehouse has seconds of latency. A fraud API needs milliseconds. Are these the same table?"*

**Candidate Gap**: Conflated online serving with analytical serving. "Lookup tables" could mean anything (Redis? Snowflake? CSV?).

**Recommended Fix**:
- **Online serving**: Redis HASH or DynamoDB items for fraud feature lookups.
- **Analytical serving**: Snowflake tables for BI, dashboards, and regulatory reports.
- **Fraud results audit trail**: Written to Kafka → S3 → Snowflake for offline analysis, but **NOT** read by the online API.

---

#### Issue #4: CDC Misunderstood

**Interviewer**: *"You said CDC is for 'historical data for auditing and recon.' CDC captures ongoing changes, not bulk history. How do you do initial backfill? And which tables? And with what tool?"*

**Candidate Gap**: Mischaracterized CDC as a historical loading tool. Did not name specific technology or tables.

**Recommended Fix**:
- **Tool**: AWS DMS (managed) or Debezium via Confluent Cloud.
- **Process**: DMS does initial **full table export** to S3 (Bronze historical), then switches to CDC mode for ongoing changes.
- **Tables**: All tables in Payments, Lending, and Accounts microservices.
- **Lag monitoring**: Alert if replication lag > 60 seconds.

---

#### Issue #5: S3 Partitioning by Date Only Is Insufficient

**Interviewer**: *"Date partitioning is good for daily reports. But a risk analyst investigating a specific customer would scan entire days. What format? What about schema changes?"*

**Candidate Gap**: Only mentioned date partitioning. No mention of format (Parquet? CSV?), compression, bucketing, or schema evolution.

**Recommended Fix**:
- **Format**: **Parquet + Delta Lake** (Bronze) for ACID, time travel, and schema evolution.
- **Partitioning**: `dt=YYYY-MM-DD` for time-based access.
- **Bucketing**: **Bucket by `customer_id`** in Silver layer for fast point lookups (fraud investigation).
- **Schema evolution**: Confluent Schema Registry + Delta `mergeSchema`. Backward-compatible changes only.

---

#### Issue #6: Regulatory Report Pipeline Undefined

**Interviewer**: *"You mentioned the reporting window but not the pipeline. When does it start? What if it fails at 6 AM? How is it validated? Delivered?"*

**Candidate Gap**: No end-to-end regulatory report pipeline described. No failure recovery, no validation, no delivery mechanism.

**Recommended Fix**:
- **Schedule**: Airflow DAG starts at **02:00 AEST daily**.
- **Validation layer**: Row count match, sum reconciliation, schema validation, null checks.
- **Delivery**: PGP-encrypted file → SFTP to regulator by **07:30 AEST**.
- **Failure recovery**: Warm standby pipeline in alternate AZ. Idempotent DAG (overwrites on retry). P0 alert if not delivered by 07:45.

---

#### Issue #7: Governance Is Vague / Compliance Is Hand-Wavy

**Interviewer**: *"You said 'compliance through security gate or data contract scan.' This is not an architecture. APRA requires encryption, audit trails, lineage, and DR testing. Be specific."*

**Candidate Gap**: Governance described as abstract concepts rather than concrete controls.

**Recommended Fix**:
- **Encryption**: SSE-KMS (AWS KMS AU region) for S3. TLS 1.3 for Kafka. Snowflake tri-secret secure.
- **PII**: Tokenization in Silver layer. Column-level masking in Snowflake. Support sees last-4 only.
- **Audit**: CloudTrail for S3 access. Snowflake `ACCOUNT_USAGE` for queries. Immutable logs for 7 years.
- **Lineage**: DataHub / OpenLineage with dbt integration. Column-level lineage for regulatory audits.
- **DR**: Quarterly failover drills. RTO < 4 hours for critical pipelines.

---

#### Issue #8: Team Size / Operational Reality Ignored

**Interviewer**: *"You proposed Spark/Flink, S3, warehouse, feature store, fraud API, dbt, lineage, monitoring. That's 8–10 components. You have 3 engineers, no SRE. Which are self-hosted vs. managed?"*

**Candidate Gap**: Did not address who operates this infrastructure. Proposed a complex stack without operational constraints.

**Recommended Fix**:
- **Roster of managed services**:
  - Kafka: Confluent Cloud (AU)
  - Flink: Confluent Cloud Flink or AWS Managed Flink
  - CDC: AWS DMS
  - Orchestration: Astronomer (managed Airflow) or AWS Step Functions
  - Warehouse: Snowflake (AU region)
  - Feature Store Online: Redis Cloud or DynamoDB
  - BI: Looker Cloud
- **What the team operates**: dbt code, Airflow DAGs, Snowflake RBAC, Flink SQL, monitoring dashboards.
- **Nothing self-hosted on K8s** — team cannot support it.

---

### 📊 Updated Scorecard After Round 2

| Dimension | Candidate Rating | Notes |
|-----------|-----------------|-------|
| **Requirements Gathering** | ⚠️ Partial | Good fraud + reporting questions; missed scale, SLAs, compliance, sources. |
| **System Thinking** | 🔴 **Weak** | Did not separate hot/cold paths. Conflated batch and real-time. Single pipeline for everything. |
| **Trade-off Analysis** | 🔴 **Weak** | No discussion of managed vs. self-hosted. No latency/throughput trade-offs discussed. |
| **Operational Rigor** | 🔴 **Weak** | Regulatory pipeline undefined. No failure recovery. No concrete compliance controls. |

---

## 🎯 Summary of What the Candidate Must Memorize

### The 8 Fixes (Interview Talking Points)

| # | Fix | One-Sentence Summary |
|---|-----|--------------------|
| 1 | **Hot/Cold Path** | Fraud scoring needs a separate real-time pipeline with an online feature store; analytics uses the warehouse batch pipeline. |
| 2 | **Online Feature Store** | Redis/DynamoDB serves pre-computed features to the fraud API in <10ms; warehouse serves BI in seconds. |
| 3 | **Separate Serving Layers** | Online fraud API reads from feature store; dashboards read from Snowflake; never share the same physical table. |
| 4 | **Managed CDC** | AWS DMS does initial full load + ongoing CDC from Postgres; not "for historical data" but for real-time change capture. |
| 5 | **Delta Lake + Bucketing** | Bronze = Parquet + Delta Lake. Partition by date, bucket by customer_id for fast lookups. Schema Registry for evolution. |
| 6 | **Regulatory Pipeline End-to-End** | 02:00 start → validation → PGP encrypt → SFTP by 07:30 → warm standby for 8:00 SLA. |
| 7 | **Concrete Compliance** | SSE-KMS, tokenized PII, column masking, DataHub lineage, CloudTrail audit, quarterly DR drills. |
| 8 | **Managed Service-First** | 3 engineers + no SRE = Confluent Cloud, Snowflake, DMS, Redis Cloud. Nothing self-hosted on K8s. |

---

## 📋 Reference: Full Recommended Architecture

See companion file: **`interview-recommended-fixes.md`** for:
- Complete architecture diagrams (Mermaid)
- Technology choices with justifications
- Zone definitions (Bronze/Silver/Gold)
- Monitoring and alerting tiers
- Compliance controls mapped to APRA requirements

---

**Interview Status**: Round 2 complete. Candidate asked to redraw architecture with fixes. ⏸️ PAUSED for candidate study.

---

## Round 3: Deep-Dive & Trade-offs — HOT PATH GRILLING

### 🔴 Question 3 — Interviewer Prompt

> *"You've now proposed a hot path with Flink → Redis → Fraud API, and a cold path with Kafka → S3 → Snowflake. Let's deep-dive on the hot path. I have three hard questions — take them one at a time."*
>
> **Part A — Technology Trade-off**: *"Why did you choose Redis over DynamoDB for the online feature store? What's the specific latency, cost, and operational trade-off at 5,000 TPS? And under what scenario would you switch to DynamoDB?"*
>
> **Part B — Failure Scenario**: *"Redis has a 99.99% SLA. That means ~4 minutes of downtime per month. During those 4 minutes, peak Black Friday traffic hits 8,000 TPS. What happens to fraud scoring? Do you fail-open, fail-closed, or something else? Walk me through the circuit breaker behavior, the customer impact, and the business justification."*
>
> **Part C — Consistency & Source of Truth**: *"The same transaction feature exists in three places: Redis (hot path), Snowflake (cold path), and the original PostgreSQL source. A regulator asks: 'This transaction was approved but turned out to be fraud. What was the `user_velocity_score` at the moment of approval, and why?' If Redis, Snowflake, and the model training dataset all show slightly different values for the same feature at the same timestamp, which one is the source of truth, and why?"*
>
> *"You have 8 minutes total for all three parts. Go."*

---

**Candidate status**: Round 3 in progress. 🎤 LIVE
