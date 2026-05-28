# 🏗️ Data System Design — Fundamental Architecture Patterns

> **Tool-agnostic, domain-agnostic principles for production-grade data platforms**

---

## Table of Contents
1. [Principle 1: Latency Tiers Determine Architecture](#principle-1-latency-tiers-determine-architecture)
2. [Principle 2: Synchronous APIs Cannot Retry](#principle-2-synchronous-apis-cannot-retry)
3. [Principle 3: Fail-Open vs. Fail-Closed](#principle-3-fail-open-vs-fail-closed)
4. [Principle 4: Event Log = Audit Source of Truth](#principle-4-event-log--audit-source-of-truth)
5. [Principle 5: Team Size Determines Operational Model](#principle-5-team-size-determines-operational-model)
6. [Core Architecture Pattern](#core-architecture-pattern)
7. [The Feedback Loop](#the-feedback-loop)
8. [Failure Handling Patterns](#failure-handling-patterns)
9. [Governance & Compliance](#governance--compliance)
10. [Interview Delivery Checklist](#interview-delivery-checklist)

---

## Principle 1: Latency Tiers Determine Architecture

Every data workload falls into one of three latency tiers. **Mixing them in the same pipeline is the #1 architectural mistake.**

### The Three Tiers

| Tier | Latency | Typical Use | Storage Pattern | Compute Pattern |
|------|---------|-------------|---------------|-----------------|
| **Online** | < 100ms | Real-time scoring, authorization, feature serving | In-memory KV, local cache | Stateless API, stream processor |
| **Near Real-Time** | Seconds to minutes | Ops dashboards, alerting, inventory sync | Fast query engine, materialized view | Stream processing, incremental ETL |
| **Batch** | Minutes to hours | Reporting, ML training, deep analytics | Data warehouse, columnar lake | Scheduled DAGs, distributed SQL |

### Why This Matters

The online tier and batch tier have **incompatible requirements**:
- **Online**: Needs sub-100ms reads, eventual consistency acceptable, must never block the user.
- **Batch**: Needs full table scans, strong consistency for reconciliation, can run overnight.

If you try to serve an online API from a batch warehouse, the user waits 3 seconds. If you try to run a regulatory report from an online cache, the data is incomplete.

### Interview Phrase

> "I separate the architecture into latency tiers. The scoring API is online — it needs sub-100ms feature serving. The regulatory report is batch — it can run overnight. These are separate pipelines because their latency, availability, and consistency requirements are incompatible."

---

## Principle 2: Synchronous APIs Cannot Retry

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

## Principle 3: Fail-Open vs. Fail-Closed

The correct default failure behavior depends on **business cost**, not technical purity.

### Decision Framework

| Scenario | Default | Why |
|----------|---------|-----|
| **Revenue-critical path** (payments, checkout, orders) | **FAIL-OPEN** | Declining all transactions costs more in lost revenue than accepting controlled risk. Flag for post-hoc review instead. |
| **Safety-critical path** (medical, aviation, physical control) | **FAIL-CLOSED** | Risk of physical harm outweighs availability. Stop everything until verified safe. |
| **Internal analytics** (dashboards, reports) | Either | No direct user or safety impact. Choose based on SLA and cost. |

### Business Justification Framework

> "During a 4-minute outage at peak traffic, failing closed would decline millions of transactions — lost revenue and customer trust. Instead, we fail-open to REVIEW mode: approve but flag for post-transaction review. The chargeback cost is lower than the revenue loss."

### ⚠️ Common Mistake

**Wrong:** *"We fail closed to be safe."*

**Why wrong:** "Safe" for whom? For the engineer's conscience, yes. For the business losing millions in revenue, no. Payments architecture must weigh **revenue preservation** against **fraud risk** explicitly.

---

## Principle 4: Event Log = Audit Source of Truth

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
  "decision": "APPROVE",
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

## Principle 5: Team Size Determines Operational Model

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

## Core Architecture Pattern

The universal pattern for any system with both real-time and analytical requirements.

### High-Level Flow

```
┌──────────────────────────────────────────────────────────────┐
│  Data Sources                                                │
│  ├── Transactional Database (CDC)                           │
│  ├── Event Stream (Kafka / Kinesis / PubSub)               │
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
│  (Online Serving)          │    │  (Analytics / Audit)         │
│                            │    │                              │
│  Stream Processor          │    │  Raw Storage (Immutable)     │
│       ↓                    │    │       ↓                      │
│  Online Store              │    │  Processed (Cleaned)        │
│  (In-Memory / KV)          │    │       ↓                      │
│       ↓                    │    │  Curated (Business-Ready)   │
│  Decision API              │    │                              │
│  (< 100ms response)        │    │                              │
└────────────────────────────┘    └──────────────────────────────┘
         ↓                                         ↓
┌──────────────────────────────────────────────────────────────┐
│  Serving Layer                                               │
│  ├── BI / Dashboards (from Curated layer)                    │
│  ├── ML Training (from Curated + Raw layers)               │
│  ├── Regulatory Reports (from Curated layer)                 │
│  └── Operational Dashboards (from Near Real-Time layer)    │
└──────────────────────────────────────────────────────────────┘
```

### Zone Definitions

| Zone | Characteristics | Immutable? | Audience |
|------|-----------------|------------|----------|
| **Raw / Bronze** | Exactly as received. Schema-on-read. Partitioned by ingestion time. | ✅ Yes | Data engineers, auditors |
| **Processed / Silver** | Deduplicated, validated, standardized. Schema enforced. PII tokenized. | ✅ Yes (append-only corrections) | Data engineers, analysts |
| **Curated / Gold** | Aggregated, modeled, optimized for query. Business logic applied. | ❌ No (refreshed periodically) | Analysts, ML engineers, regulators |

---

## The Feedback Loop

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

- **Short loop**: The decision updates real-time state for the next decision. A declined transaction changes the user's risk profile for their next attempt in 5 minutes.
- **Long loop**: The decision outcome flows through the warehouse to train the next model version and satisfy audit requirements. Chargebacks that arrive weeks later become labeled training data.

### Critical: Point-in-Time Correctness

When retraining a model on historical data, the features used for training must match exactly what the online system would have seen at that moment. Using "future" data to predict the past is **data leakage** and invalidates the model.

> "For model retraining, I compute features using only data available at transaction time — no future information — to prevent data leakage."

---

## Failure Handling Patterns

### Circuit Breaker + Fallback States

| State | Trigger | Behavior | Business Impact |
|-------|---------|----------|----------------|
| **Closed** | Normal operation | Full model with feature store | Optimal accuracy |
| **Open** | 3 failures in 30s | Skip feature store, use fallback rules | Reduced accuracy, preserved availability |
| **Half-Open** | After cooldown period | Test 1 request, if success → close | Gradual recovery |

### Fallback Hierarchy

```
Level 1: Full Model + Feature Store (normal)
    ↓ (feature store timeout)
Level 2: Simplified Heuristic
         (amount + merchant category + geography only)
    ↓ (heuristic unavailable)
Level 3: Safe Default
         (REVIEW mode — approve but flag for post-hoc review)
```

### The Business Case for Fallback

> "During an outage, the business prefers a controlled increase in review volume over a complete stop in transaction processing. The cost of manual review is lower than the cost of declined revenue and customer churn."

---

## Governance & Compliance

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

## Interview Delivery Checklist

### Opening (First 30 Seconds)

Before drawing any boxes, say:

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

### Common Pitfalls to Avoid

| ❌ Never Say | ✅ Say Instead |
|-------------|---------------|
| "We'll retry with exponential backoff" (for synchronous APIs) | "Circuit breaker with fallback rules. The user is waiting — one shot only." |
| "The cache is the source of truth" (for audit) | "The immutable event log with features_used snapshot is the audit record. The cache is a serving replica." |
| "We'll fail closed on all errors" (for revenue paths) | "We fail open to REVIEW mode during outages. The revenue loss from declining everything exceeds the fraud risk." |
| "We'll use managed services because they're better" | "Given our team size and SRE constraints, managed services trade cost for operational reliability." |
| "We need gold tables" (without context) | "The growth team needs pre-computed segments for Looker, so I'd build a curated layer optimized for their query patterns." |

---

## Tool-Agnostic Substitution Guide

If you don't know a specific tool, substitute with one you know and **justify**:

| If You Know | But Not | Say This |
|-------------|---------|----------|
| Memcached | Redis | "An in-memory key-value store with sub-millisecond reads for high-throughput serving." |
| Cassandra | DynamoDB | "A distributed key-value store with tunable consistency and wide-column support." |
| Spark Streaming | Flink | "A stream processing engine with checkpoint-based exactly-once semantics and stateful aggregations." |
| Airflow | Dagster/Prefect | "A workflow orchestrator with DAG dependency management, retry policies, and backfill support." |
| PostgreSQL | Snowflake/BigQuery | "A columnar analytical database with separation of storage and compute for elastic scaling." |

### The Formula

> "For [requirement], I need a [tool category] with [property]. I'd evaluate [tool I know] against criteria: [latency], [scale], [ops burden], [compliance]. It fits because [reason]."

---

**End of Guide**

> Tool-agnostic. Domain-agnostic. Principle-first.
> Good luck in your interview. 🎤
