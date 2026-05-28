# 🎤 System Design Interview — Step-by-Step Playbook

> Complete flow from "Hello" to "Any questions for me?" — with exact phrases, time allocation, and what the interviewer is testing at each phase.

---

## Before You Start: Mental Prep

**Golden Rule:** Never jump into the solution. The first 3 minutes of questions earn you more points than 10 minutes of architecture drawing.

### Principles
- Ask clarifying questions first
- Estimate scale before drawing boxes
- Think out loud — silence is your enemy
- It's okay to say "I don't know, but..."
- Draw as you speak — don't pre-draw in silence

---

## Step 1: Clarify Requirements (3–5 minutes)

**Goal:** Prove you can scope a problem before solving it. Separate functional from non-functional.

**What to say:**
> "Before I propose a solution, I want to clarify requirements across five dimensions: scale, SLAs, data sources, compliance, and team constraints. This ensures I don't over-engineer or under-engineer the solution."

### Functional Requirements
- What business metrics are needed?
- Who are the consumers? (BI, ML, ops, regulators)
- What are the data sources? (DB, events, APIs, files)
- What outputs? (Dashboards, reports, model features, APIs)

### Non-Functional Requirements
- Peak TPS / daily volume / growth projection?
- Latency budget? (API p99, report deadline)
- Availability target? (99.9%, 99.99%)
- Retention? (7 years regulatory, 2 years analytics)
- Compliance? (APRA, GDPR, PCI, data residency)
- Team size? (3 engineers + 0 SRE = managed services)

**⚠️ Common Trap:** Asking "Do we need gold tables?" is a solution, not a requirement. Better: "What tools does the growth team use, and what's their query pattern?"

---

## Step 2: Estimate Scale (2–3 minutes)

**Goal:** Show you can reason about capacity. Numbers demonstrate senior thinking.

**What to say:**
> "Let me estimate scale. At 5,000 TPS peak, that's roughly 15 million transactions per day. If each event is 1KB, we're looking at 15GB per day, or about 5TB per year. Growth to 50,000 TPS means 10x in 2 years. That affects every component choice I make."

### Scale Dimensions

| Dimension | How to Estimate | Example |
|-----------|-----------------|---------|
| Throughput | TPS × transaction size | 5K TPS × 1KB = 5MB/s raw ingest |
| Storage | Daily GB × retention × replicas | 15GB/day × 365 × 2 = ~11TB/year |
| Compute | Queries/hour × complexity | 100 analysts × 20 queries/day = 2K queries/day |
| Network | Ingress + egress | 5MB/s in + 50MB/s out (BI) = 55MB/s |

**Key Point:** You don't need exact numbers. You need **proportional reasoning** — showing that 10x growth breaks the first component at ~10K TPS.

---

## Step 3: Draw High-Level Architecture (5–8 minutes)

**Goal:** Separate the system into latency tiers. Draw the boxes, name the tools, justify each choice.

**What to say:**
> "I separate the architecture into two paths that share the event stream as a source of truth. The hot path serves real-time fraud scoring in sub-100ms. The cold path powers analytics, reporting, and model training. They diverge immediately after ingestion because their latency, consistency, and availability requirements are incompatible."

### Architecture Diagram (Mental Model)

```
📥 Sources (PostgreSQL, Kafka, APIs)
    ↓
🔄 Ingestion (CDC + Stream + Batch)
    ↓
    ┌─────────────────────┐    ┌──────────────────────────────┐
    │   🔥 HOT PATH       │    │   ❄️ COLD PATH             │
    │   < 100ms           │    │   Minutes–Hours            │
    │                     │    │                              │
    │  Stream Processor   │    │  Raw (Bronze) → Processed   │
    │       ↓             │    │  (Silver) → Curated (Gold)  │
    │  In-Memory KV       │    │       ↓                      │
    │       ↓             │    │  Data Warehouse             │
    │  Decision API       │    │       ↓                      │
    │                     │    │  BI / ML / Reports          │
    └─────────────────────┘    └──────────────────────────────┘
```

### What to Label on Your Diagram
- [ ] Each box has a **latency budget** (<10ms, <100ms, minutes)
- [ ] Each arrow has a **data format** (Avro, Parquet, JSON)
- [ ] Hot path and cold path are **visually separated** (different colors or sides)
- [ ] The **event log** is marked as the source of truth
- [ ] Governance (quality, lineage, security) is shown as a **cross-cutting layer**

**⚠️ Don't:** Draw one unified pipeline. Don't put the fraud API reading from the warehouse.

---

## Step 4: Deep-Dive — Component by Component (10–15 minutes)

**Goal:** The interviewer will pick 2–3 areas to probe. Be ready to defend every box you drew.

### 🔥 If They Ask About the Hot Path

| Question | Your Answer |
|----------|-------------|
| Why in-memory KV? | Sub-millisecond reads. API budget is 150ms. Database is 5–10ms, eating too much budget. |
| Exactly-once? | Idempotent consumers (transaction_id as dedup key) + transactional writes |
| Failure handling? | Circuit breaker + fallback. No retries for sync APIs. |
| Fail-open vs. closed? | Revenue paths fail-open to REVIEW mode. |
| State growth? | 24-hour TTL on per-customer state so memory doesn't grow unbounded. |

### ❄️ If They Ask About the Cold Path

| Question | Your Answer |
|----------|-------------|
| Storage format? | Parquet + Delta Lake for ACID + time travel |
| Partitioning? | By date for time scans, by customer_id for point lookups |
| S3 limit? | 3,500 PUT/s per prefix → sub-partition by hour |
| CDC? | Initial full load + ongoing changes via managed service |
| Schema evolution? | Confluent Schema Registry + backward-compatible changes |

### 📊 If They Ask About Data Modeling

| Use Case | Model | Why |
|----------|-------|-----|
| BI dashboards | Star Schema | Analysts understand it; fast GROUP BY |
| Regulatory audit | Data Vault | Immutable history; full provenance |
| ML features | One Big Table | Single lookup; zero joins; sub-10ms reads |

### 🛡️ If They Ask About Governance

| Concern | Implementation |
|---------|---------------|
| Data Quality | Bronze schema checks, Silver dedup, Gold reconciliation |
| Lineage | Column-level tracing from source to dashboard |
| Security | TLS in flight, KMS at rest, tokenization in Silver, masking for support |
| Audit | Immutable event log with features_used snapshot |

**⚠️ Interviewer Strategy:** They will drill the component that is most critical to the business (fraud API) or the one you seemed least confident about. Expect follow-ups: "What if that fails?" "How do you know it's working?" "What does this cost at 10x scale?"

---

## Step 5: Discuss Trade-offs & Alternatives (3–5 minutes)

**Goal:** Show you can reason about cost, complexity, and risk. Every choice has a downside.

**What to say:**
> "I chose an in-memory KV for the feature store because our API budget is 150ms and we need sub-10ms feature reads. The trade-off is that it's ephemeral — if it restarts, features are recomputed from the event stream. An alternative would be a persistent KV like DynamoDB, which offers durability but 5–10ms latency, eating more of our budget. Given our team has 3 engineers and no SRE, I also bias toward managed services over self-hosted."

### Trade-off Table

| Your Choice | Trade-off | Alternative | When to Switch |
|-------------|-----------|-------------|----------------|
| In-memory KV | Ephemeral; loses state on restart | DynamoDB / Cassandra | If payloads grow beyond RAM or durability required |
| Managed Kafka | Higher cost than self-hosted | Self-managed on K8s | If team grows to 10+ with dedicated SRE |
| Delta Lake on S3 | Complexity vs. raw Parquet | Apache Iceberg / Hudi | If ecosystem prefers Iceberg |
| Snowflake | Cost at high scale | BigQuery / Redshift | If already on GCP or need Spectrum |

**Key phrase:** "The right choice depends on constraints. My choice is optimized for [latency/team size/cost], but if [constraint changes], I'd switch to [alternative]."

---

## Step 6: Operational Rigor (3–5 minutes)

**Goal:** Prove this isn't a toy system. Discuss monitoring, DR, on-call, and failure modes.

### Monitoring Tiers

| Tier | Trigger | Channel | Response |
|------|---------|---------|----------|
| **P0** | Feature store down, API 500s, report not delivered | Page / Phone | Immediate |
| **P1** | Schema drift, null rate spike, consumer lag | Slack / Email | Within 1 hour |
| **P2** | Cost spike, query trend | Dashboard | Same day |

### Disaster Recovery

| Metric | Definition | Example |
|--------|-----------|---------|
| **RPO** | Recovery Point Objective — max data loss | "We can lose 15 minutes." |
| **RTO** | Recovery Time Objective — max downtime | "Critical pipelines must restore within 1 hour." |

- **Warm standby** in secondary region
- **Cross-region replication**: S3 CRR, warehouse read replica
- **Quarterly drills**: Test failover, verify report generation

### Failure Modes

| Failure | Detection | Mitigation | User Impact |
|---------|-----------|------------|-------------|
| Feature store timeout | Circuit breaker opens | Fallback heuristic → REVIEW mode | Reduced accuracy, revenue preserved |
| Stream processor lag | Consumer lag metric | Scale partitions / add consumers | Features stale; review volume rises |
| S3 throttled | PUT error rate | Sub-partition by hour / add salt | ETL delay; freshness SLA at risk |
| Report validation fails | Recon mismatch | Block submission; P1 alert | Report delayed; regulator notified |

**What to say:**
> "This isn't a proof-of-concept. I design for production from day one: immutable audit trails, quarterly DR drills, P0 alerts with runbooks, and cost monitoring per team."

---

## Step 7: Future Evolution (2–3 minutes)

**Goal:** Show strategic thinking. What happens at 10x scale? What would you add next?

### Scaling to 10x
- Feature store shards by customer_id hash (breaks at ~10K TPS)
- S3 sub-partitions by hour (3,500 PUT/s limit per prefix)
- Materialized views in warehouse for BI query speed
- Reserved compute instances for predictable ETL

### What's Next
- Real-time ML inference (online model updates)
- Feature store with embedding storage for deep learning
- Data mesh as team count grows to 50+
- Real-time analytics OLAP layer (Druid/ClickHouse)

**What to say:**
> "At 10x scale, the first bottleneck is the feature store at around 10K TPS, so I'd shard by customer_id hash. The second is S3 write throughput per prefix, so I'd add hour-level sub-partitioning. Longer term, if the org grows to 50 teams, I'd evaluate a data mesh to prevent the central platform team from becoming a bottleneck."

---

## Step 8: Wrap-Up & Questions (2–3 minutes)

**Goal:** Summarize confidently. Ask a thoughtful question back.

**What to say:**
> "To summarize: I designed a dual-path architecture. The hot path serves fraud scoring in sub-100ms using an in-memory feature store with circuit breaker fallback. The cold path powers analytics and regulatory reporting through a zone-based data lake and warehouse. The immutable event log is the audit source of truth. I bias toward managed services given the team size, and I've designed for 10x growth with sharding and tiering. What would you challenge or add?"

### ✅ Good Questions to Ask Back
- "What's the most painful data quality issue your team faces today?"
- "How does the current platform handle the 8 AM regulatory deadline? Is there a history of near-misses?"
- "What does the growth trajectory look like? Should I design for 10x in 2 years or 5 years?"
- "Are there specific tools the team is already committed to that I should integrate with?"

### ❌ Don't Ask
- "Did I pass?" or "How did I do?" — signals insecurity
- About vacation policy or salary yet

---

## ⏱️ 45-Minute Interview Timeline

| Phase | Time | Your Goal | Interviewer Is Testing |
|-------|------|-----------|----------------------|
| Requirements | 0:00–0:05 | Clarify scope, show structured thinking | Do you ask questions or blindly design? |
| Scale Estimation | 0:05–0:08 | Calculate rough capacity | Can you reason about magnitude? |
| High-Level Arch | 0:08–0:15 | Draw hot/cold separation | Do you understand latency tiers? |
| Deep-Dive | 0:15–0:30 | Defend 2–3 components in detail | Do you know how it works under the hood? |
| Trade-offs | 0:30–0:35 | Show cost/risk awareness | Can you justify your choices? |
| Operations | 0:35–0:40 | Discuss monitoring, DR, failure modes | Have you operated systems in production? |
| Future / Wrap-up | 0:40–0:45 | Show strategic thinking | Can you think beyond the immediate problem? |

---

## 🎯 The One-Liner Summary

> "I designed a dual-path architecture with a hot path for sub-100ms serving and a cold path for batch analytics. The immutable event log is the audit source of truth. I fail revenue-critical paths open to REVIEW mode because the cost of lost transactions exceeds the fraud risk."

---

**End of Playbook**

> Practice this flow 3 times out loud. Time yourself. The structure is your safety net. 🎤
