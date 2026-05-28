# 🔬 Data System Design — Advanced Topics Study Guide

> **Covering the gaps**: Data Modeling, Stream Semantics, Quality, Lineage, Security, DR, Monitoring  
> **Companion to**: `data-system-design-complete-study-guide.md`

---

## Table of Contents

1. [Data Modeling Strategies](#1-data-modeling-strategies)
2. [Stream Processing Semantics](#2-stream-processing-semantics)
3. [Data Quality Framework](#3-data-quality-framework)
4. [Data Lineage & Catalog](#4-data-lineage--catalog)
5. [Security & PII Handling](#5-security--pii-handling)
6. [Disaster Recovery](#6-disaster-recovery)
7. [Monitoring & Alerting Tiers](#7-monitoring--alerting-tiers)
8. [Quick Reference Cheat Sheet](#8-quick-reference-cheat-sheet)

---

## 1. Data Modeling Strategies

### Common Interview Question

> *"You have transactions, customers, merchants, and loan applications. How do you model the warehouse for BI? For regulatory audit? For ML features?"*

### The Three Models

| Model | Structure | Best For | Trade-off |
|-------|-----------|----------|-----------|
| **Star Schema (Kimball)** | Fact table + dimension tables | BI dashboards, executive reporting | Needs ETL to maintain dimensions |
| **Data Vault** | Hubs, Links, Satellites | Regulatory environments, enterprise DWHs | Complex; more storage |
| **One Big Table (OBT)** | Fully denormalized | ML feature stores, high-performance APIs | Storage-heavy; update anomalies |
| **Normalized (3NF)** | Many tables, no redundancy | Ad-hoc exploration, OLTP back ends | Slow queries; many joins |

### When to Use Which

| Use Case | Model | Why |
|----------|-------|-----|
| BI dashboards (Looker/Tableau) | **Star Schema** | Analysts understand it; fast GROUP BY |
| Regulatory reporting (APRA) | **Data Vault** | Immutable history; full provenance; no information loss |
| ML feature serving | **OBT** | Single lookup; zero joins; sub-10ms reads |
| Transaction system back end | **3NF** | ACID integrity; no update anomalies |

### Interview Answer

> "For the BI team using Looker, I'd use a **star schema** with fact_transactions and dimensions for customers, merchants, and time — it's intuitive and fast for aggregation. For regulatory reporting requiring full provenance, I'd use **Data Vault** because it never loses history and auditors can trace every change. For the ML feature store, I'd denormalize into a **wide table** so feature lookups require zero joins."

---

## 2. Stream Processing Semantics

### Common Interview Question

> *"Your stream processor consumes from Kafka at 5,000 TPS. How do you guarantee exactly-once? What about events that arrive 10 minutes late? What happens when backpressure builds?"*

### Exactly-Once Semantics

Two mechanisms work together:

1. **Idempotent Consumers**
   - The `transaction_id` is the natural dedup key.
   - Replaying the same event produces the same result.
   - No double-counting.

   ```sql
   MERGE INTO features AS target
   USING (SELECT * FROM stream) AS source
   ON target.transaction_id = source.transaction_id
   WHEN NOT MATCHED THEN INSERT *
   ```

2. **Transactional Writes**
   - Consumer offsets and feature updates are written in a single transaction.
   - Either both succeed, or both fail.
   - No partial state (no "processed but not checkpointed").

### Late-Arriving Data

**Problem:** A transaction event arrives 10 minutes late because of a network partition. The stream processor has already computed the hourly window and moved on.

**Solution — Watermarks + Allowed Lateness:**

```
Watermark = max_timestamp - 10 minutes
Allowed Lateness = 15 minutes

Window for 14:00 closes at 14:15 (not 14:01)
If event arrives at 14:12 → included in hot path
If event arrives at 14:16 → updates cold path only
```

> "I set the watermark at (max_timestamp - 10 minutes) and allow 15 minutes of lateness. The window for 14:00 doesn't close until 14:15. If an event arrives after that, it updates the **cold path** (batch correction) but not the **hot path** real-time features. This preserves hot path latency while ensuring eventual correctness."

### Backpressure

| Scenario | What Happens | Mitigation |
|----------|--------------|------------|
| **Temporary spike** (8K TPS for 2 min) | Consumer lag grows briefly | Buffer in consumer; auto-scale up temporarily |
| **Sustained overload** (8K TPS for 1 hour) | Lag grows unbounded; checkpoints fail | Add partitions; scale consumer instances; check for hot keys |
| **Downstream slow** (feature store throttled) | Producer blocks; upstream cascades | Decouple with intermediate buffer; async writes with retry |

### State Management

**Hidden trap:** If you keep state forever (every customer's entire history), memory grows unbounded and your stream processor crashes after 2 weeks.

**Solution — State TTL:**

> "I set a **24-hour TTL** on per-customer state. If a customer hasn't transacted in 24 hours, their velocity counters reset. This bounds memory usage while still capturing relevant behavior for fraud detection."

---

## 3. Data Quality Framework

### Common Interview Question

> *"How do you ensure the regulatory report doesn't have nulls, duplicates, or incorrect sums? What happens if a file arrives with half the expected rows?"*

### Zone-Based Quality Checks

| Zone | Check Type | Example | Failure Action |
|------|-----------|---------|---------------|
| **Bronze** | Schema validation | All required columns present; types match | Reject file; alert data producer |
| **Bronze** | File arrival SLA | File must land by 02:00 | P1 alert; trigger warm standby |
| **Silver** | Uniqueness | `transaction_id` is unique | Quarantine duplicates; manual review |
| **Silver** | Referential integrity | Every `customer_id` exists in `dim_customers` | Flag orphans; check CDC lag |
| **Gold** | Reconciliation | `SUM(amount)` in report = GL balance | Block report submission; investigate |
| **Gold** | Anomaly detection | Today's volume is ±30% of 30-day avg | P1 alert; hold report until verified |

### SLIs & SLOs

**SLIs (Indicators)** — What you measure:
- **Freshness**: Time since last update
- **Volume**: Row count vs. expected
- **Schema**: Breaking changes detected
- **Distribution**: Null rate, range checks

**SLOs (Objectives)** — What you promise:
- **Freshness**: "Gold tables updated within 4 hours"
- **Volume**: "±10% of yesterday's count"
- **Schema**: "Zero breaking changes per month"
- **Distribution**: "Null rate < 1%"

### Interview Answer

> "I implement quality gates at each zone. Bronze: schema validation and file arrival checks. Silver: deduplication and referential integrity. Gold: business logic tests — the sum of transaction_amount in the report must match the general ledger. I track SLIs: freshness (report generated by 07:00), volume (±5% of historical average), and schema (no new columns without approval)."

---

## 4. Data Lineage & Catalog

### Common Interview Question

> *"The upstream team renames `transaction_amount` to `amount_usd`. How do you know every downstream dashboard, report, and ML model that breaks?"*

### Lineage Levels

| Level | Tracks | Use Case |
|-------|--------|----------|
| **Table-level** | Table A → Table B → Table C | Impact analysis: "If I drop Table A, what breaks?" |
| **Column-level** | Column X → Column Y (with transformation) | Regulatory audit: "Show me every transformation of transaction_amount" |
| **Pipeline-level** | Airflow DAG → dbt model → BI dashboard | On-call: "Which pipeline failed?" |
| **Asset-level** | Data owner, PII classification, SLA | Governance: "Who owns this? Is it PII?" |

### Column-Level Lineage Example

```
transaction_amount (Postgres)
  → transaction_amount (Bronze)
    → amount (Silver, renamed + cast to DECIMAL)
      → total_volume (Gold, SUM(amount))
        → "Revenue KPI" (Looker)
        → "Fraud Model v2.4" (SageMaker)
        → "Daily Report" (regulatory SFTP)
```

### Interview Answer

> "I track lineage at table, column, and pipeline levels. Before any schema change, I query the lineage graph to see every downstream consumer. For regulatory audits, column-level lineage proves that transaction_amount in the report is derived correctly from the source — never modified invisibly."

---

## 5. Security & PII Handling

### Common Interview Question

> *"Your raw data contains customer names, card numbers, and government IDs. Walk me through how this data flows from ingestion to the report — where is it encrypted, tokenized, masked?"*

### Security Layers

| Layer | Control | What It Does |
|-------|---------|--------------|
| **Ingestion** | TLS 1.3 | Encrypts data in flight from source to lake |
| **Bronze (Raw)** | SSE-KMS | Encrypts at rest using customer-managed keys |
| **Silver (Processed)** | Tokenization | Replaces PII with non-reversible tokens from a vault |
| **Silver (Processed)** | Masking | Support sees last-4 digits only; analysts see tokens |
| **Gold (Curated)** | Row-Level Security | Users only see rows matching their region/role |
| **Gold (Curated)** | Column-Level Security | Sensitive columns hidden from unauthorized roles |
| **Access** | Audit Logging | Every query logged: who, what, when, which rows |

### Interview Answer

> "PII is encrypted in transit with TLS and at rest with SSE-KMS using customer-managed keys. In the Silver layer, I tokenize customer_id and government ID using a vault integration — the original PII never reaches the warehouse. For the support team, I apply column-level masking so they see only the last 4 digits of card numbers. Every query is logged in an immutable audit trail for 7 years."

---

## 6. Disaster Recovery

### Common Interview Question

> *"Your primary region has an outage at 06:00 AM. The regulatory report is due at 08:00. Walk me through your DR plan."*

### DR Metrics

| Metric | Definition | Example |
|--------|-----------|---------|
| **RPO** | Recovery Point Objective — max acceptable data loss | "We can lose 15 minutes of data" |
| **RTO** | Recovery Time Objective — max acceptable downtime | "Critical pipelines must restore within 1 hour" |

### DR Strategies

| Strategy | RPO | RTO | Cost | When to Use |
|----------|-----|-----|------|-------------|
| **Backup & Restore** | 24 hours | 4+ hours | $ | Analytics only; no hard SLA |
| **Pilot Light** | 1 hour | 2 hours | $$ | Core systems always on; scale up on DR |
| **Warm Standby** | 15 min | 1 hour | $$$ | Regulatory pipelines; controlled failover |
| **Hot Standby** | 0 | Minutes | $$$$ | Fraud API; zero tolerance for downtime |

### Interview Scenario

> "At 06:00, primary region fails. Warm standby in secondary region detects the failure via health checks. At 06:05, the regulatory report pipeline is promoted to active in the secondary region. It reads from the cross-region replicated S3 bucket and the read-replica warehouse. At 07:30, the report is generated, validated, and submitted to the regulator by 08:00. RTO: 1 hour. RPO: 15 minutes (only streaming data between 05:45 and 06:00 is lost)."

---

## 7. Monitoring & Alerting Tiers

### Common Interview Question

> *"It's 3 AM and your phone rings. What are the P0 alerts that wake you up? How do you distinguish between a data quality issue and an infrastructure issue?"*

### Alert Tiers

| Tier | Trigger | Channel | Response Time | Example |
|------|---------|---------|---------------|---------|
| **P0** | Pipeline down; fraud API 500s; report not delivered by 07:45 | Page / Phone | Immediate | Feature store unreachable; 8K TPS failing |
| **P1** | Schema drift; significant quality failure; consumer lag growing | Slack / Email | Within 1 hour | Null rate jumped from 2% to 40% |
| **P2** | Cost spike; performance degradation; minor SLA drift | Slack / Dashboard | Same day | Warehouse credit consumption 2x normal |
| **P3** | Informational only | Dashboard | Weekly review | Query duration trend increasing |

### Three Pillars of Observability

1. **Infrastructure Health**: Kafka consumer lag, API latency, pipeline failure rate
2. **Data Health**: Freshness, volume, schema, distribution anomalies
3. **Business Health**: Decline rate spike, report SLA missed, revenue impact

### Distinguishing Infrastructure vs. Data Issues

| Signal | Infrastructure Issue | Data Quality Issue |
|--------|---------------------|-------------------|
| Pipeline not running | ✅ Yes | ❌ No |
| Pipeline running but output wrong | ❌ No | ✅ Yes |
| Consumer lag growing | ✅ Yes | Could be either |
| Null rate jumped | ❌ No | ✅ Yes |

> "I distinguish infrastructure from data issues by checking: if the pipeline is running but output is wrong, it's data quality. If the pipeline is not running, it's infrastructure. Consumer lag is a hybrid — it could be a slow consumer (infra) or a sudden volume spike (data)."

---

## 8. Quick Reference Cheat Sheet

| Topic | Key Concept | One-Liner for Interview |
|-------|-------------|------------------------|
| **Data Modeling** | Star for BI, Vault for audit, OBT for ML | "Star schema for BI dashboards, Data Vault for regulatory provenance, wide tables for ML features." |
| **Exactly-Once** | Idempotent consumers + transactional writes | "I make consumers idempotent using transaction_id as dedup key, and write offsets + results atomically." |
| **Late Data** | Watermarks + allowed lateness | "Watermarks close windows after allowed lateness. Late events update the cold path, not hot path." |
| **State TTL** | Expire old state to bound memory | "I set 24-hour TTL on per-customer state so memory doesn't grow unbounded." |
| **Data Quality** | Zone-based checks: Bronze schema, Silver integrity, Gold reconciliation | "Bronze validates schema, Silver checks uniqueness, Gold reconciles against the GL." |
| **Lineage** | Column-level tracking for impact + audit | "Column-level lineage traces transaction_amount from source to every dashboard and report." |
| **Security** | Encrypt, tokenize, mask, log | "TLS in flight, KMS at rest, tokenization in Silver, masking for support, audit logs for 7 years." |
| **DR** | Warm standby for 1-hour RTO | "Warm standby in secondary region. RPO 15 min, RTO 1 hour. Quarterly failover drills." |
| **Monitoring** | Three pillars: infra, data, business | "P0 pages for API down or report late. P1 Slack for schema drift. P2 dashboard for cost spikes." |

---

**End of Advanced Topics Guide**

> Combined with the Fundamentals Guide, you now have **95%+ interview coverage**.
> Good luck. 🎤
