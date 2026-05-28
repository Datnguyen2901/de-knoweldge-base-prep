# 🏗️ Data System Design — Complete Interview Study Guide

> **Tool-agnostic, domain-agnostic principles for production-grade data platforms**  
> Consolidated from mock interview sessions, recommended fixes, and architectural patterns.

---

## Table of Contents

1. [The 5 Non-Negotiable Principles](#1-the-5-non-negotiable-principles)
2. [Latency Tiers Determine Architecture](#2-latency-tiers-determine-architecture)
3. [Synchronous APIs Cannot Retry](#3-synchronous-apis-cannot-retry)
4. [Fail-Open vs. Fail-Closed](#4-fail-open-vs-fail-closed)
5. [Event Log = Audit Source of Truth](#5-event-log--audit-source-of-truth)
6. [Team Size Determines Operational Model](#6-team-size-determines-operational-model)
7. [Core Architecture Pattern](#7-core-architecture-pattern)
8. [Storage Zone Definitions](#8-storage-zone-definitions)
9. [The Feedback Loop](#9-the-feedback-loop)
10. [Failure Handling Patterns](#10-failure-handling-patterns)
11. [Governance & Compliance](#11-governance--compliance)
12. [Scalability & Bottlenecks](#12-scalability--bottlenecks)
13. [Cost Optimization at Scale](#13-cost-optimization-at-scale)
14. [Common Pitfalls to Avoid](#14-common-pitfalls-to-avoid)
15. [Interview Delivery Checklist](#15-interview-delivery-checklist)
16. [Tool-Agnostic Substitution Guide](#16-tool-agnostic-substitution-guide)
17. [Mock Interview Lessons](#17-mock-interview-lessons)

---

## 1. The 5 Non-Negotiable Principles

| # | Principle | One-Sentence Summary |
|---|-----------|---------------------|
| 1 | **Latency Tiers** | Online (<100ms), Near Real-Time (seconds), Batch (hours). Never mix them in one pipeline. |
| 2 | **Sync APIs Don't Retry** | If a user is waiting, you get one shot. Use circuit breaker + fallback. |
| 3 | **Fail-Open vs. Closed** | Revenue paths fail-open (REVIEW mode). Safety paths fail-closed. Decision is business cost. |
| 4 | **Event Log = Truth** | The immutable transaction event with `features_used` snapshot is the audit source of truth. |
| 5 | **Team Size Rules All** | 3 engineers + no SRE = managed services only. A system you cannot operate will fail. |

---

## 2. Latency Tiers Determine Architecture

Every data workload falls into one of three latency tiers. **Mixing them in the same pipeline is the #1 architectural mistake.**

### The Three Tiers

| Tier | Latency | Storage | Compute | Consistency |
|------|---------|---------|---------|-------------|
| **Online** | < 100ms | In-memory KV, local cache | Stateless API, stream processor | Eventual (acceptable) |
| **Near Real-Time** | Seconds–Minutes | Fast query engine, materialized view | Stream processing, incremental ETL | Eventual to strong |
| **Batch** | Minutes–Hours | Data warehouse, columnar lake | Scheduled DAGs, distributed SQL | Strong (for reconciliation) |

### Why This Matters

The online tier and batch tier have **incompatible requirements**:
- **Online**: Needs sub-100ms reads, eventual consistency acceptable, must never block the user.
- **Batch**: Needs full table scans, strong consistency for reconciliation, can run overnight.

If you try to serve an online API from a batch warehouse, the user waits 3 seconds. If you try to run a regulatory report from an online cache, the data is incomplete.

### Interview Phrase

> "I separate the architecture into latency tiers. The scoring API is online — it needs sub-100ms feature serving. The regulatory report is batch — it can run overnight. These are separate pipelines because their latency, availability, and consistency requirements are incompatible."

---

## 3. Synchronous APIs Cannot Retry

If a user is waiting for a response, you get **one shot**. Retries with backoff are for background jobs, not user-facing APIs.

### The Rule

| Pattern | Works For | Does NOT Work For |
|---------|-----------|-------------------|
| Retry with exponential backoff | Async background jobs, email sending, file processing | User-facing API calls (scoring, authorization, checkout) |
| Circuit breaker + fallback | Any API with a user waiting | — |
| Queue + DLQ | ETL pipelines, event processing | Synchronous authorization decisions |

### The Right Pattern: Circuit Breaker + Fallback

```
User → API → Circuit Breaker → Feature Store (50ms timeout)
                                    ↓ (timeout)
                              Fallback Rules
                                    ↓
                              Safe Default Decision
```

**Circuit breaker settings:**
- **Closed**: Normal operation, full model with feature store.
- **Open**: After 3 failures in 30 seconds. Skip feature store, use fallback heuristic.
- **Half-Open**: After cooldown, test 1 request. If success → close.

### Interview Phrase

> "The scoring API is synchronous — the user is waiting. If the feature store times out after 50ms, the circuit breaker opens and we fall back to a simplified heuristic using only the request payload. No queues, no retries."

### ⚠️ Common Mistake

**Wrong:** *"We'll retry 3 times with exponential backoff and put the request in a dead-letter queue."*

**Why wrong:** The user is standing at checkout. They will abandon after 3 seconds. A fraud authorization decision cannot be "processed later from a queue." It must be made now.

---

## 4. Fail-Open vs. Fail-Closed

The correct default failure behavior depends on **business cost**, not technical purity.

### Decision Framework

| Scenario | Default | Why |
|----------|---------|-----|
| **Revenue-critical path** (payments, checkout, orders) | **FAIL-OPEN** | Declining all transactions costs more in lost revenue than accepting controlled risk. Flag for post-hoc review instead. |
| **Safety-critical path** (medical, aviation, physical control) | **FAIL-CLOSED** | Risk of physical harm outweighs availability. Stop everything until verified safe. |
| **Internal analytics** (dashboards, reports) | Either | No direct user or safety impact. Choose based on SLA and cost. |

### Business Justification Framework

> "During a 4-minute outage at peak traffic, failing closed would decline millions of transactions — lost revenue and customer trust. Instead, we fail-open to REVIEW mode: approve but flag for post-transaction review. The chargeback cost is lower than the revenue loss."

### Fallback Hierarchy

```
Level 1: Full Model + Feature Store (normal)
    ↓ (feature store timeout)
Level 2: Simplified Heuristic
         (amount + merchant category + geography only)
    ↓ (heuristic unavailable)
Level 3: Safe Default — REVIEW Mode
         (approve transaction, flag for post-hoc manual review)
```

### ⚠️ Common Mistake

**Wrong:** *"We fail closed to be safe."*

**Why wrong:** "Safe" for whom? For the engineer's conscience, yes. For the business losing millions in revenue, no. Payments architecture must weigh **revenue preservation** against **fraud risk** explicitly.

---

## 5. Event Log = Audit Source of Truth

The same data lives in multiple places with different freshness. For audit, the **immutable event** is the only source of truth.

### Source of Truth Hierarchy

| Tier | Role | Trust Level for Audit |
|------|------|----------------------|
| **Immutable Event Log** | Append-only record of what happened | **Highest** — this is the source of truth |
| **Source Database** | Current state | **High for state**, but may not have derived features |
| **Analytical Warehouse** | Aggregated, transformed data | **Medium** — lags behind, may have transformations |
| **Serving Cache** | Fast read replica | **Lowest** — eventually consistent, can restart empty |

### The Immutable Event

Every transaction event must capture a snapshot of the features used at decision time:

```json
{
  "transaction_id": "tx-abc-123",
  "timestamp": "2024-01-15T14:23:01Z",
  "fraud_decision": "APPROVE",
  "model_version": "v2.4.1",
  "features_used": {
    "user_velocity_score": 4,
    "amount_deviation_pct": 230,
    "device_trust_score": 0.87
  },
  "audit_chain": [
    "postgres-cdc-stream",
    "stream-processor-v3.1",
    "feature-store-lookup",
    "model-inference"
  ]
}
```

### Interview Phrase

> "Neither the cache nor the warehouse is the audit source of truth. The immutable event log — the transaction event with a snapshot of features_used at decision time — is what I'd show a regulator. The cache and warehouse are replicas with their own lag and consistency models."

### ⚠️ Common Mistake

**Wrong:** *"The feature store (cache) has the most up-to-date value, so that's the source of truth for audit."*

**Why wrong:** A cache is **eventually consistent** and **ephemeral**. It can lag, crash, or restart empty. The event log is **append-only, immutable, and lineage-traced**.

---

## 6. Team Size Determines Operational Model

A system you cannot operate is a system that will fail. The team's size and expertise are **non-negotiable constraints**.

### Team Profile vs. Operational Model

| Team Profile | Operational Model | Justification |
|--------------|-------------------|---------------|
| 10+ engineers with SRE | Can consider self-hosted | Custom tuning, cost optimization, deep expertise |
| 3–5 engineers, no SRE | **Managed services only** | Upgrades, monitoring, on-call consume the entire team's capacity |
| Solo data engineer | SaaS-first, serverless | Zero infrastructure management. Code-only operations. |

### Interview Phrase

> "Given a team of three data engineers without dedicated SRE, I bias heavily toward managed services. The operational burden of self-hosting stream processing — upgrades, state management, partition rebalancing, on-call — would consume the entire team's capacity and leave no room for actual data engineering."

---

## 7. Core Architecture Pattern

The universal pattern for any system with both real-time and analytical requirements.

### High-Level Flow

```
┌──────────────────────────────────────────────────────────────┐
│  Data Sources                                                │
│  ├── Transactional Database (CDC)                           │
│  ├── Event Stream (Kafka / Kinesis / PubSub)                │
│  └── External APIs / Files                                   │
└──────────────────────────────────────────────────────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│  Ingestion Layer                                             │
│  ├── CDC / Replication → captures database changes           │
│  ├── Stream Ingest → sub-second event capture                │
│  └── Batch Polling → periodic API/file ingestion             │
└──────────────────────────────────────────────────────────────┘
                              ↓
         ┌────────────────────┴────────────────────┐
         ↓                                         ↓
┌────────────────────────────┐    ┌──────────────────────────────┐
│  🔥 HOT PATH               │    │  ❄️ COLD PATH                │
│  (Online Serving)          │    │  (Analytics / Audit)           │
│                            │    │                                │
│  Stream Processor          │    │  Raw Storage (Immutable)       │
│       ↓                    │    │       ↓                        │
│  Online Store              │    │  Processed (Cleaned)           │
│  (In-Memory / KV)          │    │       ↓                        │
│       ↓                    │    │  Curated (Business-Ready)      │
│  Decision API              │    │                                │
│  (< 100ms response)        │    │                                │
└────────────────────────────┘    └──────────────────────────────┘
         ↓                                         ↓
┌──────────────────────────────────────────────────────────────┐
│  Serving Layer                                               │
│  ├── BI / Dashboards (from Curated layer)                  │
│  ├── ML Training (from Curated + Raw layers)               │
│  ├── Regulatory Reports (from Curated layer)               │
│  └── Operational Dashboards (from Near Real-Time layer)    │
└──────────────────────────────────────────────────────────────┘
```

### Key Rule

The hot path and cold path share the **event stream** as a source of truth but diverge immediately after ingestion. They **never share a serving layer**.

---

## 8. Storage Zone Definitions

| Zone | Characteristics | Immutable? | Audience |
|------|-----------------|------------|----------|
| **Raw / Bronze** | Exactly as received. Schema-on-read. Partitioned by ingestion time. Time travel enabled. | ✅ Yes | Data engineers, auditors |
| **Processed / Silver** | Deduplicated, validated, standardized. Schema enforced. PII tokenized. | ✅ Yes (append-only corrections) | Data engineers, analysts |
| **Curated / Gold** | Aggregated, modeled, optimized for query. Business logic applied. | ❌ No (refreshed periodically) | Analysts, ML engineers, regulators |

### Critical Note

Raw/Bronze is **immutable**. If data is wrong, you don't update it — you append a correction record with `valid_from` / `valid_to` timestamps. This preserves the audit trail that regulators require.

---

## 9. The Feedback Loop

The most overlooked part of data architecture: **what happens after the decision?**

### Dual Loop Architecture

```
Decision Made (APPROVE / REVIEW / DECLINE)
                    ↓
    ┌───────────────┴───────────────┐
    ↓                               ↓
┌──────────────┐          ┌──────────────────────────┐
│ SHORT LOOP   │          │ LONG LOOP                │
│ (Real-Time)  │          │ (Hours / Days / Weeks)   │
│              │          │                          │
│ Update Online│          │ Event → Raw Storage      │
│ Store        │          │ BI Dashboards            │
│ Increment    │          │ Model Retraining         │
│ counters     │          │ Regulatory Audit         │
│              │          │                          │
│ Ready for    │          │ Outcomes arrive:         │
│ next request │          │ SETTLED / CHARGEBACK    │
│              │          │                          │
└──────────────┘          │ Outcomes feed back into  │
                          │ model training           │
                          └──────────────────────────┘
```

### Why This Matters

- **Short loop**: The decision updates real-time state for the next decision. A declined transaction changes the user's risk profile for their **next** transaction 5 minutes later.
- **Long loop**: The decision outcome flows through the warehouse to train the next model version and satisfy audit requirements. Chargebacks that arrive weeks later become labeled training data.

### Critical: Point-in-Time Correctness

When retraining a model on historical data, the features used for training must match exactly what the online system would have seen at that moment. Using "future" data to predict the past is **data leakage** and invalidates the model.

> "For model retraining, I compute features using only data available at transaction time — no future information — to prevent data leakage."

---

## 10. Failure Handling Patterns

### Circuit Breaker + Fallback States

| State | Trigger | Behavior | Business Impact |
|-------|---------|----------|----------------|
| **Closed** | Normal operation | Full model with feature store | Optimal accuracy |
| **Open** | 3 failures in 30s | Skip feature store, use fallback rules | Reduced accuracy, preserved availability |
| **Half-Open** | After cooldown period | Test 1 request, if success → close | Gradual recovery |

### Fallback Hierarchy

```
Level 1: Full Model + Feature Store (normal)
    ↓ (feature store timeout after 50ms)
Level 2: Simplified Heuristic
         (amount + merchant category + geography only)
    ↓ (heuristic unavailable or times out)
Level 3: Safe Default — REVIEW Mode
         (approve transaction, flag for post-hoc manual review)
```

### Failure Scenarios

| Failure | Response | User Sees | Business Impact |
|---------|----------|-----------|----------------|
| Feature store timeout | Circuit breaker OPEN → Fallback rules | Transaction approved instantly | Reduced accuracy, same revenue |
| Fallback rules also fail | Fail-open to REVIEW mode | Transaction approved, flagged | Some fraud risk, revenue preserved |
| Stream processor lag | Alert on consumer lag metric | No direct impact | Features stale; manual review volume rises |
| Raw storage throttled | Backpressure; add sub-partitions | No direct impact | ETL delays; freshness SLA at risk |

---

## 11. Governance & Compliance

### Four Pillars

| Pillar | What It Means | Implementation |
|--------|---------------|----------------|
| **Data Quality** | Data is correct, complete, and timely | Schema validation, null checks, freshness SLAs, anomaly detection |
| **Data Lineage** | Traceability from source to destination | Table-level and column-level lineage, impact analysis, regulatory provenance |
| **Security** | Data is protected at rest and in transit | Encryption (customer-managed keys), PII tokenization/masking, row/column-level access control |
| **Operational Resilience** | System survives failures and meets SLAs | Immutable audit logs, DR drills, RPO/RTO definitions, cross-region failover |

### Compliance by Design

> "Compliance is not a layer you bolt on later. It is built into the architecture from day one: encryption at ingestion, tokenization in the processed layer, lineage tracking at every transformation, and immutable audit logs that regulators can query directly."

---

## 12. Scalability & Bottlenecks

| Component | Scaling Limit | Breaks At | Mitigation |
|-----------|---------------|-----------|------------|
| **In-memory feature store** | ~10K connections/shard; RAM per shard | 10K–15K TPS | Shard by `customer_id` hash; cluster mode |
| **Raw storage (S3 prefix)** | 3,500 PUT/s per prefix | ~10K TPS if single date prefix | Sub-partition by hour or random salt |
| **Stream processor state** | Checkpoint duration grows with state | 15K–20K TPS (checkpoint > 1 min) | Increase checkpoint interval; shard state |
| **Data warehouse** | Concurrent query limit; scan volume | 25K TPS (500GB+ daily) | Materialized views; clustering keys; result caching |
| **Kafka partitions** | ~10K partitions manageable; >20K hard | 25K TPS (if 1 partition = 1K TPS) | Partition by hash; add consumer groups |

### The #1 Hidden Bottleneck

**S3 has a limit of 3,500 PUT operations per second per prefix.** At 5,000 TPS, if all writes go to `dt=2024-01-01/`, you will be throttled. The fix is sub-partitioning: `dt=2024-01-01/hour=14/` or adding a random salt to distribute writes.

---

## 13. Cost Optimization at Scale

| Cost Driver | Scales... | Optimization |
|-------------|-----------|--------------|
| **Storage (S3/Data Lake)** | Linearly with data volume | Tiering, compression (Parquet + Snappy/Zstd) |
| **Warehouse compute** | Super-linearly if unoptimized | Reserved instances, query caching, partition pruning |
| **Stream processing** | Linearly with TPS | Horizontal scaling, state size management |
| **Feature store (memory)** | Linearly with key cardinality | TTL eviction, sharding, embedding compression |

### Top Optimizations

1. **Storage Tiering**: Hot (frequent) → Warm (30 days) → Cold (90 days) → Archive (7 years). Lifecycle policies automate this.
2. **Reserved Compute**: For predictable workloads (daily ETL), reserve at 1.5x peak capacity. On-demand only for ad-hoc queries.
3. **Partition Pruning**: Ensure every query filters on partition keys. One full-table scan can cost more than a month of proper queries.
4. **Query Result Caching**: For static dashboards, cache results with TTL based on update frequency.

---

## 14. Common Pitfalls to Avoid

| In Interview | ❌ Never Say | ✅ Say Instead |
|--------------|-------------|---------------|
| Sync API failure | "Retry with exponential backoff" | "Circuit breaker with fallback rules. The user is waiting — one shot only." |
| Revenue path outage | "Fail closed to be safe" | "Fail open to REVIEW mode. Revenue loss from declining everything exceeds fraud risk." |
| Audit source of truth | "The cache is closest to source" | "The immutable event log with features_used snapshot is the audit record. Cache is a replica." |
| Tool justification | "Managed services are better" | "Given our team size and SRE constraints, managed services trade cost for operational reliability." |
| Requirements gathering | "Do we need gold tables?" | "What tools does the growth team use, and what's their query pattern?" |
| Scaling | "Scale vertically" (first answer) | "Horizontal scaling preferred — no downtime. Vertical requires restart and has ceiling." |

---

## 15. Interview Delivery Checklist

### Opening (First 30 Seconds)

> "Before I propose a solution, I want to clarify requirements across five dimensions:
> 1. Scale and volume
> 2. SLAs and latency requirements
> 3. Data sources and integration patterns
> 4. Security, compliance, and governance constraints
> 5. Team size and operational model
>
> This ensures I don't over-engineer or under-engineer the solution."

### Architecture Presentation Order

- [ ] Draw the hot path and cold path as **two separate diagrams**
- [ ] Label each tier with its **latency budget**
- [ ] Explain **why** they cannot share a serving layer
- [ ] Describe the **feedback loop** from decision → outcome → model improvement
- [ ] Name the **source of truth** for audit (the immutable event log)
- [ ] Describe the **circuit breaker + fallback** for the hot path
- [ ] Justify **managed vs. self-hosted** based on team size
- [ ] Mention **one concrete governance control** (encryption, lineage, or quality checks)
- [ ] Discuss **what breaks first at 10x scale** and how you mitigate
- [ ] Name your **single biggest cost optimization**

### Pro Tip

If you make a mistake mid-interview, say:
> *"Let me reconsider — [corrected reasoning]. My initial answer missed [constraint]. The corrected approach is [new approach]."*

Interviewers respect self-correction more than stubborn wrong answers.

---

## 16. Tool-Agnostic Substitution Guide

If you don't know a specific tool, substitute with one you know and **justify**:

| Requirement | Tool Category | If You Know... | Say This Instead of... |
|-------------|---------------|----------------|------------------------|
| Sub-100ms feature serving | In-memory KV | Memcached | "An in-memory key-value store with sub-millisecond reads" |
| Distributed KV at scale | Distributed KV | Cassandra | "A distributed key-value store with tunable consistency" |
| Stateful stream aggregation | Stream processor | Spark Streaming | "A stream processing engine with checkpoint-based exactly-once semantics" |
| Workflow orchestration | Orchestrator | Airflow | "A DAG-based workflow orchestrator with retry and backfill" |
| Analytical warehouse | Columnar warehouse | Redshift | "A columnar analytical database with separated storage and compute" |

### The Formula

> "For [requirement], I need a [tool category] with [property]. I'd evaluate [tool I know] against criteria: [latency], [scale], [ops burden], [compliance]. It fits because [reason]."

### How to Handle "I Don't Know"

| Situation | What to Say |
|-----------|-------------|
| Don't know the tool | "I haven't used [tool X], but for this requirement I need [property]. I know [tool Y] which offers that. The trade-off between them is [cost/ops/latency]." |
| Don't know the domain | "I haven't worked in [domain], but I understand the architectural pattern: [describe pattern]. The key challenges are [latency/consistency/audit]. I'd partner with domain experts for specifics." |
| Don't know the number | "I'd estimate [X] based on [similar system], but I'd validate with load testing before production. The sensitivity of the design to that number is [low/medium/high]." |
| Realize your answer was wrong | "Let me reconsider. [Correct reasoning]. My initial answer missed [constraint]. The corrected approach is [new approach]." |

---

## 17. Mock Interview Lessons

### Round 3 Mistakes vs. Fixes

| ❌ Round 3 Mistakes | ✅ Round 3 Re-Test Fixes |
|---------------------|--------------------------|
| Conflated batch and real-time into one pipeline | Separated hot path (online) from cold path (batch) |
| Proposed retry + DLQ for synchronous fraud API | Circuit breaker + fallback (no retry) |
| Said "fail-closed" for revenue-critical path | Fail-open to REVIEW for revenue preservation |
| Called cache the "source of truth" for audit | Immutable event log as audit source of truth |
| No specificity on latency numbers or scaling limits | Named specific limits (3,500 PUT/s, ~10K connections, etc.) |

### The 8 Critical Fixes (Memorize These)

| # | Fix | One-Sentence Summary |
|---|-----|--------------------|
| 1 | **Hot/Cold Path** | Separate real-time pipeline with online store from batch analytics pipeline. |
| 2 | **Online Feature Store** | In-memory KV serves pre-computed features in <10ms; warehouse serves BI in seconds. |
| 3 | **Separate Serving Layers** | Online API reads from KV; dashboards read from warehouse; never the same physical table. |
| 4 | **Managed CDC** | Managed CDC does initial full load + ongoing change capture; not just "for historical data." |
| 5 | **Delta Lake + Bucketing** | Partition by date, bucket by entity for fast lookups. Schema registry for evolution. |
| 6 | **Regulatory Pipeline** | 02:00 start → validation → encryption → SFTP by 07:30 → warm standby for hard deadline. |
| 7 | **Concrete Compliance** | Encryption, tokenized PII, column masking, lineage, audit logs, quarterly DR drills. |
| 8 | **Managed Service-First** | Small team + no SRE = managed services. Nothing self-hosted on K8s. |

### The Winning One-Liner

> "I separate the architecture into latency tiers: a hot path for sub-100ms serving with a circuit breaker and fallback, and a cold path for batch analytics and audit. The immutable event log is the source of truth — the cache and warehouse are replicas. I fail revenue-critical paths open to REVIEW mode because the cost of lost transactions exceeds the fraud risk."

---

**End of Study Guide**

> Tool-agnostic. Domain-agnostic. Principle-first.
> Good luck in your interview. 🎤
