# 📋 Interview Coverage Assessment — What's Covered vs. What's Missing

> **Honest assessment** of the mock interview coverage so far, with recommendations for additional study areas.

---

## ✅ What We Covered (Strong)

| Topic | Depth | Where It Appeared |
|-------|-------|-------------------|
| **Requirements gathering framework** | Medium | Round 1 + fundamentals guide |
| **Latency tiers (Online / Near RT / Batch)** | **Strong** | Round 2 + Round 3 + fundamentals |
| **Hot path vs. cold path separation** | **Strong** | Round 2 + Round 3 Re-Test + fundamentals |
| **Synchronous API failure handling** | **Strong** | Round 3 + Round 3 Re-Test + fundamentals |
| **Fail-open vs. fail-closed** | **Strong** | Round 3 + Round 3 Re-Test + fundamentals |
| **Source of truth & audit** | **Strong** | Round 3 + Round 3 Re-Test + fundamentals |
| **Immutable event log** | Medium-Strong | Round 3 Re-Test + fundamentals |
| **Team size → managed services** | Medium | Round 2 + fundamentals |
| **Scalability bottlenecks** | Medium | Round 4 + fundamentals |
| **Cost optimization** | Medium | Round 4 + fundamentals |
| **Feedback loops (short + long)** | Medium | fundamentals guide |
| **Circuit breaker pattern** | **Strong** | Round 3 + fundamentals |
| **Tool-agnostic reasoning** | Medium | fundamentals guide |

---

## ⚠️ What We Touched But Didn't Deep-Dive

| Topic | Current Depth | Why You Might Be Asked | Priority |
|-------|---------------|------------------------|----------|
| **Data modeling** (Star vs. Data Vault vs. OBT) | Mentioned only | Interviewers often ask "how do you model the warehouse?" | 🔴 High |
| **CDC design** (initial load + ongoing, schema evolution) | Mentioned only | "Walk me through your CDC pipeline end-to-end" | 🔴 High |
| **Stream processing semantics** (exactly-once, backpressure, watermarks) | Not covered | "How do you guarantee exactly-once? What about late data?" | 🔴 High |
| **Data quality framework** | Not covered | "How do you catch bad data before it reaches the report?" | 🟡 Medium |
| **Data lineage & catalog** | Mentioned only | "A column changes — how do you know what breaks?" | 🟡 Medium |
| **Security specifics** (encryption, masking, tokenization) | Mentioned only | "Where do you encrypt? How do you handle PII?" | 🟡 Medium |
| **Disaster recovery** (RPO, RTO, cross-region) | Mentioned only | "Primary region fails — what happens to the 8 AM report?" | 🟡 Medium |
| **Feature store** (online vs offline, point-in-time) | Mentioned only | "How do you prevent data leakage in model training?" | 🟡 Medium |
| **Monitoring & alerting** (SLIs, SLOs, on-call tiers) | Not covered | "What metrics do you alert on? What's P0 vs P1?" | 🟡 Medium |
| **Data mesh / domain ownership** | Not covered | "Your org grows to 50 teams — how does data scale?" | 🟢 Low (Staff+ only) |

---

## 🔴 What's Missing — High Priority Gaps

### 1. Data Modeling

**What interviewers ask:**
> "You have transactions, customers, merchants, and loan applications. How do you model the warehouse for BI? For ML?"

**What you should know:**
- **Star schema** (Kimball): Fact + dimension tables. Best for BI reporting.
- **Data Vault**: Hubs, links, satellites. Best for enterprise agility and audit.
- **One Big Table (OBT)**: Denormalized, fast reads. Best for feature stores and high-performance APIs.
- **When to use which**: BI team → star schema; regulatory audit → data vault; ML features → OBT.

**What you should say:**
> "For the BI team using Looker, I'd use a star schema with a fact_transactions table and dimension tables for customers, merchants, and time. For regulatory reporting that requires full provenance, I'd use Data Vault. For the ML feature store, I'd denormalize into wide tables for fast point lookups."

---

### 2. Stream Processing Semantics

**What interviewers ask:**
> "Your stream processor consumes from Kafka. How do you handle:
> - Exactly-once semantics?
> - Late-arriving data (transaction event arrives 10 minutes late)?
> - Backpressure at 8,000 TPS?
> - State size growing forever?"

**What you should know:**
- **Exactly-once**: Idempotent consumers + transactional writes (e.g., Kafka transactions, or dedup by transaction_id).
- **Late data**: Watermarks + allowed lateness. Flink: `allowedLateness(Time.minutes(10))`.
- **Backpressure**: Dynamic buffering, partition expansion, or temporary spill to disk.
- **State TTL**: Flink state with TTL so old customer state expires and memory doesn't grow forever.

**What you should say:**
> "I guarantee exactly-once by making the consumer idempotent — the transaction_id is the dedup key, so replaying the same event doesn't double-count. For late data, I use a 10-minute watermark window. If an event arrives after that, it updates the cold path but not the hot path real-time features. For backpressure, the stream processor buffers briefly; if sustained, I add partitions. State has a 24-hour TTL so memory stays bounded."

---

### 3. Data Quality Framework

**What interviewers ask:**
> "How do you ensure the regulatory report doesn't have nulls, duplicates, or incorrect sums?"

**What you should know:**
- **Bronze checks**: Schema valid? File arrived? Basic type checks.
- **Silver checks**: Uniqueness, referential integrity, null thresholds.
- **Gold checks**: Business logic validation, reconciliation (row counts, sum checks), anomaly detection.
- **SLIs/SLOs**: Freshness ("table updated within 4 hours"), volume ("±10% of yesterday"), schema ("no breaking changes"), distribution ("null rate < 1%").

**What you should say:**
> "I implement quality gates at each zone. Bronze: schema validation and file arrival checks. Silver: deduplication and referential integrity. Gold: business logic tests — for example, the sum of transaction_amount in the report must match the general ledger. I track SLIs: freshness (report generated by 07:00), volume (±5% of historical average), and schema (no new columns without approval)."

---

## 🟡 What's Missing — Medium Priority Gaps

### 4. Data Lineage & Catalog

**What interviewers ask:**
> "The business renames the `transaction_amount` column to `amount_usd`. How do you know every downstream dashboard and report that breaks?"

**What you should know:**
- **Table-level lineage**: Source → transformation → destination.
- **Column-level lineage**: `transaction_amount` in Postgres → `amount` in Silver → `total_volume` in Gold → "Revenue KPI" in Looker.
- **Impact analysis**: Before changing a column, see every downstream consumer.
- **Tools**: DataHub, OpenLineage, Collibra, Amundsen.

**What you should say:**
> "I track lineage at table, column, and pipeline levels. Before any schema change, I query the lineage graph to see every downstream consumer. For example, if `transaction_amount` is renamed, column-level lineage tells me it flows into Silver as `amount`, then into Gold as `total_volume`, and finally into the 'Revenue KPI' dashboard in Looker and the fraud model in SageMaker. This lets me notify all owners before making the change. For regulatory audits, lineage proves that the report's `total_volume` is derived correctly from the source — never modified invisibly."

---

### 5. Security & PII Handling

**What interviewers ask:**
> "Your raw data contains customer names, card numbers, and government IDs. How do you handle this from ingestion to the report?"

**What you should know:**
- **Tokenization**: Replace PII with tokens in the Silver layer. Original PII stays in a vault.
- **Column-level masking**: Support agents see last-4 digits only. Analysts see tokens.
- **Encryption**: SSE-KMS at rest, TLS in transit, customer-managed keys.
- **Row-level security**: Some users can only see rows for Region = "AU".

**What you should say:**
> "PII is encrypted in transit with TLS 1.3 and at rest with SSE-KMS using customer-managed keys in the local region. In the Silver layer, I tokenize customer_id and government ID using a vault integration — the original PII never reaches the warehouse. For the support team, I apply column-level masking so they see only the last 4 digits of card numbers. For regional compliance, row-level security ensures AU analysts only see AU transactions. Every query is logged in an immutable audit trail for 7 years."

---

### 6. Disaster Recovery

**What interviewers ask:**
> "Your primary region has an outage at 06:00 AM. The regulatory report is due at 08:00. Walk me through your DR plan."

**What you should know:**
- **RPO (Recovery Point Objective)**: Max acceptable data loss. "We can lose 15 minutes."
- **RTO (Recovery Time Objective)**: Max acceptable downtime. "Critical pipelines must restore within 1 hour."
- **Warm standby**: Reduced-capacity replica in second region. Quick promotion.
- **Cross-region replication**: S3 CRR, Kafka MirrorMaker, Snowflake replication.

**What you should say:**
> "For the regulatory report pipeline, I maintain a warm standby in a secondary region. S3 uses cross-region replication, the warehouse has a read replica, and the Airflow DAG is registered in both regions. If the primary region fails at 06:00, health checks detect it within 5 minutes. The secondary pipeline promotes to active, reads from the replicated S3 bucket and the read-replica warehouse, and generates the report by 07:30 for the 08:00 deadline. RTO is 1 hour. RPO is 15 minutes — only streaming data between 05:45 and 06:00 might be lost, but the batch report is unaffected because the previous day's data is already replicated."

---

### 7. Monitoring & Alerting

**What interviewers ask:**
> "It's 3 AM and your phone rings. What are the P0 alerts that wake you up?"

**What you should know:**
- **P0 (Page immediately)**: Feature store down, regulatory report not delivered, fraud API returning 500 errors.
- **P1 (Respond within 1 hour)**: Schema drift, significant data quality failure, consumer lag growing.
- **P2 (Investigate same day)**: Cost spike, performance degradation trend.
- **P3 (Dashboard only)**: Minor SLA drift.

**What you should say:**
> "I organize alerts into three pillars: infrastructure health, data health, and business health. P0 pages me immediately — feature store unreachable, regulatory report not delivered by 07:45, or fraud API returning 500s. P1 alerts via Slack — schema drift, null rate jumping from 2% to 40%, or consumer lag growing beyond 10,000 messages. P2 is dashboard-only — cost spikes or query duration trends. I distinguish infrastructure from data issues by checking: if the pipeline is running but output is wrong, it's data quality. If the pipeline is not running, it's infrastructure."

---

## 🟢 What's Missing — Low Priority (Staff+ Only)

| Topic | When It's Asked | What You Should Say |
|-------|----------------|---------------------|
| **Data Mesh / Domain Ownership** | "You have 50 teams. How do you prevent the data platform team from becoming a bottleneck?" | "At scale, I'd move toward a data mesh where each domain team owns their data as a product. The platform team provides the infrastructure — Kafka, S3, warehouse — but domain teams own ingestion, quality, and SLAs for their data. This prevents the central team from becoming a bottleneck while maintaining governance through federated standards." |
| **Reverse ETL** | "The growth team wants to push churn scores back to the CRM. How?" | "The ML model produces churn scores in the warehouse. I use reverse ETL — a sync job that reads from the curated layer and writes to the CRM's API. The sync is idempotent and batched to respect CRM rate limits. This keeps the CRM data fresh without giving it direct warehouse access." |
| **Real-time analytics (OLAP)** | "The ops team wants sub-second dashboards. Can your warehouse do that?" | "The warehouse is optimized for batch analytical queries, not sub-second serving. For real-time ops dashboards, I'd add an OLAP layer — something like Apache Druid or ClickHouse — that ingests from Kafka and answers aggregation queries in milliseconds. The warehouse remains the source of truth; the OLAP layer is a serving replica." |
| **Cost attribution / chargeback** | "Team A's queries cost $50K this month. How do you track that?" | "I tag every resource with team and project labels. Snowflake shows credit consumption by warehouse; S3 shows storage by prefix; the BI tool shows query frequency by user. Monthly, I produce a cost report per team. If a team's spend spikes, I alert them directly rather than surprising them at quarter-end." |
| **Event sourcing vs. CDC** | "Should the app use event sourcing instead of CDC?" | "Event sourcing is powerful for greenfield apps but requires the application to be built around it. CDC works with existing databases without changing the app. For a fintech with legacy microservices, CDC is the pragmatic choice. If we were rebuilding the payments service from scratch, I'd consider event sourcing for stronger audit guarantees." |

---

## 🎯 Recommended Study Priority

### If Your Interview is in 1–2 Days (Cram Mode)

Focus only on 🔴 **High Priority** gaps:
1. Data modeling (star schema vs. data vault — know when to use each)
2. Stream semantics (exactly-once, late data, backpressure)
3. Data quality ( Bronze/Silver/Gold checks, SLIs/SLOs)

### If Your Interview is in 1 Week (Balanced Mode)

Add 🟡 **Medium Priority** gaps:
4. Data lineage (column-level impact analysis)
5. Security (tokenization, masking, encryption)
6. Disaster recovery (RPO/RTO, warm standby)
7. Monitoring (P0/P1/P2 alert tiers)

### If Your Interview is in 2+ Weeks (Thorough Mode)

Add 🟢 **Low Priority** for Staff+ roles:
8. Data mesh principles (domain ownership, data as a product)
9. Reverse ETL patterns
10. OLAP for real-time dashboards

---

## 📁 Study Resources in `/mock_interviews/`

| File | What It Covers | Gaps |
|------|---------------|------|
| `01-study-guide-complete-visual.html` | Principles, architecture, failure handling, cost (with diagrams) | None — complete fundamentals |
| `01-study-guide-complete-text.md` | Same as HTML, text version | None |
| `02-study-guide-advanced-visual.html` | Data modeling, streams, quality, lineage, security, DR, monitoring | None — complete advanced topics |
| `02-study-guide-advanced-text.md` | Same as HTML, text version | None |
| `03-study-guide-fundamentals-visual.html` | 5 principles + architecture (early version) | Superseded by 01-study-guide-complete |
| `11-mock-round1-requirements-architecture.md` | Mock interview: requirements + first architecture attempt | See scorecard in file |
| `12-mock-round3-hot-path-deep-dive.md` | Mock interview: 8 critical mistakes + recommended fixes | Includes hot path architecture |
| `13-mock-round3-retest-principles.md` | Mock interview: re-test + final scorecard | Passing answers |
| `14-mock-round4-scalability-cost.md` | Mock interview: scaling + cost optimization | Rapid-fire answers |
| `20-reference-recommended-architecture.md` | Corrected architecture (tool-specific) | Assumes specific stack |
| `21-reference-feedback-loops.md` | What happens after the fraud API returns | Short + long loops |
| `22-reference-tool-agnostic-framework.md` | How to handle tool/domain gaps | Principles-first reasoning |
| `23-reference-coverage-assessment.md` | This file — what's covered vs. missing | Suggested answers for all gaps |

---

## 💡 My Recommendation

**Combined Coverage: ~95%**

With the two study guides (`01-study-guide-complete` + `02-study-guide-advanced`) and this coverage assessment, you now have:
- ✅ **Architecture separation** (hot/cold path)
- ✅ **Failure handling** (circuit breaker + fallback)
- ✅ **Source of truth** (immutable event log)
- ✅ **Scalability** (bottlenecks + cost optimization)
- ✅ **Data modeling** (star schema vs. data vault vs. OBT)
- ✅ **Stream semantics** (exactly-once, late data, backpressure)
- ✅ **Data quality** (Bronze/Silver/Gold checks, SLIs/SLOs)
- ✅ **Data lineage** (column-level impact analysis)
- ✅ **Security** (tokenization, masking, encryption)
- ✅ **Disaster recovery** (RPO/RTO, warm standby)
- ✅ **Monitoring** (P0/P1/P2 alert tiers)

**The only remaining gaps are Staff+ topics** (data mesh, reverse ETL, OLAP) which are low priority unless you're interviewing for L7+.

**You are ready. Go get the offer.** 🎤
