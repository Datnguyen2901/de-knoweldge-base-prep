# 🎤 Round 3 Re-Test — Q&A Tracker (In Progress)

> **Interviewer Role**: Senior Staff Data Engineer at fintech / neobank  
> **Round**: 3 Re-Test — Principles-Focused Deep-Dive  
> **Time Elapsed**: ~38 minutes  
> **Focus**: Latency tiers, failure handling, source of truth

---

## 📊 Scorecard Update

| Dimension | Previous Rating | Current Rating | Trend |
|-----------|----------------|---------------|-------|
| Requirements Gathering | ⚠️ Partial | ⚠️ Partial | — |
| System Thinking | ⚠️ Improving | 🟢 **Strong** | ✅ Upward |
| Trade-off Analysis | 🔴 Weak | 🟢 **Strong** | ✅ Upward |
| Operational Rigor | 🔴 Weak | ⏳ Under Test | — |
| Domain Knowledge | 🔴 Weak | ⏳ Under Test | — |

---

## Part A: Latency Tiers & Trade-offs

### 🔴 Interviewer Question

> *"Explain why real-time scoring API and daily regulatory report cannot be served by the same storage layer. What properties does each tier need, and what happens if you violate this separation?"*

---

### 🟢 Candidate Answer (Re-Test)

**The candidate identified four separations:**

1. **Latency**: API needs millisecond response; report can run overnight.
2. **Consistency**: API needs strongly consistent data immediately; report can use eventually consistent data consolidated after a day.
3. **Availability**: API must stay up even if warehouse is down to fulfill customer requests; report can be regenerated next day.
4. **Violation consequences**: 
   - Serving API from warehouse → slows down API (not transaction-friendly).
   - Running report from cache → aggregation and record counting slows down.

---

### ✅ Interviewer Assessment: PART A — STRONG

| What Was Tested | Candidate Response | Rating |
|-----------------|-------------------|--------|
| Latency separation | ✅ Clear distinction (ms vs overnight) | Pass |
| Consistency models | ✅ API needs strong consistency; report tolerates eventual | Pass |
| Availability independence | ✅ API stays up even if warehouse down | Pass |
| Violation consequences | ✅ Warehouse too slow for API; cache can't handle aggregations | Pass |

**Improvement from Round 3**: The candidate no longer proposes "one pipeline" or conflates serving layers. They explicitly reason about **why** the tiers are incompatible using first principles (latency, consistency, availability).

---

### 🟢 Recommended Additions (To Strengthen Further)

| Point | Why It Elevates the Answer |
|-------|---------------------------|
| **"The API is revenue-critical; the report is compliance-critical."** | Shows business awareness beyond technical properties. |
| **"The API cannot tolerate batch ETL delays; the report cannot tolerate cache eviction or TTL expiration."** | Specifically calls out operational risks of mixing tiers. |
| **"If the API reads from the warehouse, every lookup becomes a full table scan or index search — 100ms+ even on a fast warehouse. At 5,000 TPS, that saturates the warehouse and breaks the BI team."** | Quantifies the impact on other consumers. |

---

## Part B: Failure Handling & Business Cost

### 🔴 Interviewer Question

> *"The low-latency serving layer for your real-time API becomes unreachable during peak traffic. The user is waiting at checkout. Walk me through your failure handling strategy. Do you retry? Queue? Fallback? And how do you decide whether to fail-open or fail-closed — what's the framework?"*

---

### 🟡 Candidate Answer (Re-Test)

**The candidate stated:**

1. Retries/queues won't work for sync APIs as time is critical — customers are waiting, no tolerance.
2. Instead, circuit breaker opens and falls over to a contingent way.
3. Fallback should mark those transactions at peak traffic as **approved but need review later**.
4. To decide fail-open vs fail-closed: it's a **business decision** on whether revenue loss is acceptable.
   - If revenue loss is acceptable → fail-closed for a short time.
   - If revenue-critical → fail-closed for usual working but with fallback plan and continuous issue resolving.

---

### ⚠️ Interviewer Assessment: PART B — GOOD WITH CONFUSION

| What Was Tested | Candidate Response | Rating |
|-----------------|-------------------|--------|
| No retries/queues for sync | ✅ Correctly identified | Pass |
| Circuit breaker + fallback | ✅ Mentioned | Pass |
| Fallback behavior | ✅ "Approved but need review later" — correct fail-open to REVIEW | Pass |
| Fail-open vs fail-closed framework | ⚠️ **Confused** — said "fail-closed" for revenue-critical, but the correct answer is **fail-open** for revenue-critical | Needs correction |

---

### ⚠️ Critical Confusion to Fix

**What the candidate said:**
> *"If it is revenue critical then fail-closed for usual working but with fallback plan"*

**This is backwards.**

| Scenario | Correct Default | Why |
|----------|----------------|-----|
| Revenue-critical (payments) | **FAIL-OPEN** to REVIEW | Declining everything costs more than accepting controlled risk |
| Safety-critical (medical) | **FAIL-CLOSED** | Risk of harm outweighs revenue |

The candidate's logic got inverted: they said "if revenue-critical, fail-closed" but then described a fallback plan which IS fail-open behavior. They are mixing terminology.

**The correct framework:**
- Revenue-critical path → fail-open (preserve transactions, flag for review)
- The fallback IS the fail-open behavior, not a separate thing

---

### 🟢 Recommended Answer (To Memorize)

> *"For a synchronous API, retries and queues are not viable — the user is waiting. I use a circuit breaker: if the feature store is unreachable after 50ms, the circuit opens. The API falls back to a simplified heuristic using only the request payload. If even that fails, we fail-open to REVIEW mode — the transaction is approved but flagged for post-transaction review. The framework is: revenue-critical paths fail-open because the cost of lost transactions exceeds the cost of manual review. Safety-critical paths fail-closed."*

---

## Part C: Source of Truth & Audit

### 🔴 Interviewer Question

> *"A transaction was approved by the real-time API. Two weeks later, a chargeback proves it was fraud. A regulator asks: 'What data did the scoring system use at the moment of approval?' The same feature exists in three places: the real-time serving cache, the analytical warehouse, and the transaction event log. Which do you present to the regulator, and why do the other two not qualify?"*

---

### 🟢 Candidate Answer (Re-Test)

**The candidate stated:**

The qualified data to present is the **immutable transaction event log** as it is the source of truth. The feature in cache and warehouse is not valid for inspection because the data could be stale, not up-to-date, or even transformed on the way into them.

---

### ✅ Interviewer Assessment: PART C — STRONG

| What Was Tested | Candidate Response | Rating |
|-----------------|-------------------|--------|
| Identified correct source of truth | ✅ Immutable transaction event log | Pass |
| Why cache disqualifies | ✅ Could be stale, not up-to-date | Pass |
| Why warehouse disqualifies | ✅ Could have been transformed | Pass |
| Immutability principle | ✅ Implicitly understood (immutable log) | Pass |

---

### 🟢 Recommended Additions (To Elevate)

| Point | Why It Strengthens the Answer |
|-------|------------------------------|
| **"The event log captures a snapshot of `features_used` at decision time"** | Shows you understand point-in-time correctness. |
| **"The cache is eventually consistent and ephemeral — it can restart empty or lag behind"** | Demonstrates understanding of consistency models. |
| **"The warehouse is a replica with ETL transformations — it may not reflect the exact feature values served to the model"** | Shows awareness of data lineage. |
| **"I would show the regulator the event log plus the lineage graph proving it was never modified"** | End-to-end audit confidence. |

---

## 📊 Final Scorecard After Round 3 Re-Test

| Dimension | Round 3 Rating | Re-Test Rating | Improvement |
|-----------|----------------|---------------|-------------|
| **System Thinking** | ⚠️ Improving | 🟢 **Strong** | ✅ Hot/cold separation clearly understood |
| **Trade-off Analysis** | 🔴 Weak | 🟢 **Strong** | ✅ Latency/consistency/availability trade-offs articulated |
| **Operational Rigor** | 🔴 Weak | 🟢 **Strong*** | ✅ Circuit breaker + fallback understood; minor terminology confusion on fail-open vs fail-closed |
| **Domain Knowledge** | 🔴 Weak | 🟢 **Strong** | ✅ Event log as audit source of truth; cache/warehouse correctly disqualified |

---

### 🎯 Overall Assessment

**The candidate demonstrated significant improvement from Round 3.** They have internalized:

1. ✅ Latency tiers must be separated by requirement
2. ✅ Synchronous APIs use circuit breaker + fallback (not retry/queue)
3. ✅ Revenue-critical paths fail-open to REVIEW
4. ✅ Immutable event log is the audit source of truth

**One remaining gap**: Minor terminology confusion between "fail-open" and "fail-closed" in Part B, though the described behavior (approve with review flag) was correct.

---

## ⏭️ Ready for Round 4: Scalability & Cost

**Interviewer prompt (pending):**

> *"Your platform processes 5,000 TPS today. The business projects 50,000 TPS in 2 years. Walk me through what breaks first as you scale, and what your mitigation strategy is. Then: what's your cloud bill today versus at 10x scale, and where do you optimize?"*

**Interview Status**: Round 3 Re-Test complete. Candidate cleared principles-focused deep-dive. Proceeding to Round 4. 🎤

---

## Round 4: Scalability & Cost

### 🔴 Question 4 — Interviewer Prompt

> *"Your platform processes 5,000 TPS today. The business projects 50,000 TPS in 2 years. Walk me through what breaks first as you scale, and what your mitigation strategy is. Then: what's your cloud bill today versus at 10x scale, and where do you optimize?"*
>
> *"You have 7 minutes. Be specific — name components, name scaling limits, and show me you understand cost structures."*

---

**Candidate status**: Round 4 in progress. 🎤 LIVE
