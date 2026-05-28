# 🔗 What Happens After the Hot Path Serves the Fraud API?

> **The Missing Link**: Most candidates design the fraud scoring pipeline but forget the **feedback loop** — how the fraud decision, transaction outcome, and downstream signals flow back into the platform to improve future decisions and satisfy audit requirements.

---

## The Complete Transaction Lifecycle

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: Transaction Initiated                                               │
│  User taps card / clicks "Pay"                                               │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: Synchronous Fraud Check (HOT PATH — <150ms)                        │
│  Payments Service ──► Fraud Scoring API                                      │
│                        ↓                                                     │
│              Query Feature Store (Redis/DynamoDB)                            │
│                        ↓                                                     │
│              Return: APPROVE / REVIEW / DECLINE                              │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: Payments Service Acts on Decision                                   │
│  • APPROVE → Process transaction, notify merchant                            │
│  • REVIEW  → Route to manual review queue, hold funds                        │
│  • DECLINE → Reject transaction, notify user                                 │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 4: Transaction Event Emitted to Kafka (THE BRIDGE)                   │
│  This is the critical junction where Hot Path output becomes Cold Path input│
│                                                                              │
│  Kafka Event Schema:                                                         │
│  {                                                                           │
│    transaction_id, timestamp, amount, merchant_id, customer_id,              │
│    device_fingerprint,                                                         │
│    fraud_decision: "APPROVE",                                                │
│    fraud_score: 0.23,                                                        │
│    fraud_model_version: "v2.4.1",                                            │
│    features_used: { ... },                                                   │
│    payment_status: "SETTLED" / "FAILED" / "CHARGEBACK"                       │
│  }                                                                           │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌──────────────────────────────────────────────────────────────────────────────┐
│  STEP 5: Dual-Write from Kafka                                               │
│                                                                              │
│         ┌─────────────────────┐                                            │
│         │   Path A: Hot Path   │  (Update real-time features immediately)    │
│         │   Flink → Feature    │                                             │
│         │   Store (increment   │                                             │
│         │   counters, update   │                                             │
│         │   rolling windows)   │                                             │
│         └─────────────────────┘                                            │
│                         ↓                                                    │
│         ┌─────────────────────┐                                            │
│         │   Path B: Cold Path  │  (Audit, analytics, model training)         │
│         │   S3 Bronze → Silver │                                             │
│         │   → Gold → Warehouse  │                                             │
│         └─────────────────────┘                                            │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## What Happens Next (Detailed Breakdown)

### 1️⃣ Hot Path Feedback: Update Feature Store for Next Transaction

The fraud decision itself becomes an input for the **next** fraud check:

| Feature Updated | Trigger | Why It Matters |
|-----------------|---------|----------------|
| `user_tx_count_5min` | Every APPROVED transaction | Velocity checks for future transactions |
| `user_decline_count_24h` | Every DECLINED transaction | Repeated declines = higher risk |
| `merchant_approve_rate_1h` | Every transaction at merchant | Sudden drop = potential merchant fraud |
| `device_tx_count_1h` | Every transaction from device | Device fingerprint velocity |

**Key Point**: The Feature Store is **continuously updated** by Flink as each transaction completes. It's not a static lookup table — it's a living, real-time state machine.

---

### 2️⃣ Cold Path Ingestion: Audit & Reconciliation

The transaction event (with fraud decision) lands in the data lake for:

**A. Immutable Audit Trail (APRA Requirement)**
```
Kafka → S3 Bronze (Delta Lake, immutable)
        └── dt=2024-01-01/hour=14/
        └── transaction_id=tx-12345
        └── fraud_decision=APPROVE
        └── fraud_score=0.23
        └── model_version=v2.4.1
```
- **Why Delta Lake?** Time travel allows regulators to query: *"What did the data look like on January 1st at 2 PM?"*
- **Immutability**: Once written, never modified. Corrections append new records with `valid_from` / `valid_to`.

**B. Reconciliation with Source Systems**
- Daily job compares: `COUNT(transactions in Kafka)` vs `COUNT(transactions in Payments DB)`
- Mismatch triggers alert: "15 transactions in DB missing from Kafka stream"
- This catches CDC lag, network drops, or producer bugs.

---

### 3️⃣ Analytics & Business Intelligence

The transaction + fraud decision flows into Snowflake Gold tables:

```sql
-- Gold Table: fact_transactions
SELECT 
    transaction_id,
    customer_id,
    amount,
    fraud_decision,
    fraud_score,
    model_version,
    payment_status,  -- SETTLED, FAILED, CHARGEBACK
    chargeback_date, -- NULL unless disputed
    review_outcome   -- NULL, CONFIRMED_FRAUD, FALSE_POSITIVE
FROM gold.fact_transactions
WHERE dt = '2024-01-01'
```

**Dashboards Powered:**
- **Risk Team**: Decline rates by merchant, false positive trends
- **Support Team**: "Show me all DECLINED transactions for customer X today"
- **Executive**: Fraud loss $ / approval rate / chargeback rate trends

---

### 4️⃣ The Critical Feedback Loop: Model Training & Improvement

This is where the cold path **improves** the hot path:

```
┌─────────────────────────────────────────────────────────────────────┐
│  WEEKS LATER: Outcomes Arrive                                       │
│                                                                     │
│  • APPROVE → SETTLED      ✓ (Correct approval)                    │
│  • APPROVE → CHARGEBACK   ✗ (Missed fraud — false negative)        │
│  • REVIEW  → CONFIRMED    ✓ (Correct review)                        │
│  • REVIEW  → FALSE_POS    ✗ (Overly cautious — false positive)       │
│  • DECLINE → ???          ? (We never know — selection bias)         │
└─────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────┐
│  MONTHLY MODEL RETRAINING                                           │
│                                                                     │
│  1. Query Gold table for labeled transactions                       │
│     (fraud_decision + payment_status + review_outcome)              │
│                                                                     │
│  2. Feature Engineering (OFFLINE)                                   │
│     Compute historical features at transaction time                 │
│     (point-in-time correct — no data leakage!)                      │
│                                                                     │
│  3. Train new model version                                         │
│     Compare precision/recall vs. current production model           │
│                                                                     │
│  4. A/B Test in Shadow Mode                                         │
│     New model scores live transactions but doesn't decide           │
│     Compare new model predictions vs. actual outcomes                 │
│                                                                     │
│  5. Gradual Rollout                                                 │
│     5% traffic → 25% → 50% → 100%                                   │
│     Monitor chargeback rates, decline rates, customer complaints      │
│                                                                     │
│  6. Full Deployment                                                 │
│     Update feature store schemas if needed                          │
│     Update fraud API to call new model version                       │
│     Log model version in every transaction event (for audit)        │
└─────────────────────────────────────────────────────────────────────┘
```

**Key Interview Point**: You must mention **point-in-time correctness** in feature engineering. If you train a model using features computed *after* the transaction, you're cheating (data leakage). The offline features for training must be exactly what the online feature store would have served at that moment.

---

### 5️⃣ Regulatory Reporting: The 8 AM Report

The transaction + fraud decision is a core input:

```sql
-- T-1 Daily Regulatory Report Query (simplified)
SELECT
    COUNT(*) as total_transactions,
    SUM(amount) as total_volume,
    SUM(CASE WHEN fraud_decision = 'DECLINE' THEN 1 ELSE 0 END) as declined_count,
    SUM(CASE WHEN fraud_decision = 'REVIEW' THEN 1 ELSE 0 END) as review_count,
    AVG(fraud_score) as avg_fraud_score,
    COUNT(DISTINCT model_version) as models_used
FROM gold.fact_transactions
WHERE dt = CURRENT_DATE - 1
  AND payment_status IN ('SETTLED', 'CHARGEBACK')
GROUP BY merchant_category
```

**The fraud decision is not just a real-time API call — it's a permanent record that regulators can audit.**

---

### 6️⃣ Operational Response: REVIEW Queue

Transactions flagged `REVIEW` don't just disappear:

```
┌─────────────────────────────────────────────────────────────────────┐
│  REVIEW Queue Flow                                                  │
│                                                                     │
│  Kafka → Review Queue (DynamoDB / RDS)                             │
│     ↓                                                               │
│  Risk Analyst Dashboard (Looker / Custom UI)                        │
│     ↓                                                               │
│  Analyst investigates:                                              │
│    • Pull customer's last 30 days from Snowflake                    │
│    • Check device fingerprint history                               │
│    • Check merchant risk score                                      │
│     ↓                                                               │
│  Analyst decides: CONFIRMED_FRAUD / FALSE_POSITIVE / APPROVE       │
│     ↓                                                               │
│  Outcome written back to:                                           │
│    • Kafka → updates Gold table (for model training)              │
│    • Payments API → releases or cancels transaction                 │
│    • Customer notification → email/SMS                              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Summary: Why This Matters in the Interview

| Interview Question | Your Answer |
|-------------------|-------------|
| **"What happens after the fraud API returns?"** | The transaction proceeds (approve/review/decline), and the **outcome event is emitted back to Kafka**, feeding both the hot path (updated features) and cold path (audit, analytics, model training). |
| **"How does the fraud model improve over time?"** | Transaction outcomes (chargebacks, review confirmations) create **labeled training data**. The model is retrained monthly on the cold path using **point-in-time correct features**, A/B tested in shadow mode, then gradually rolled out. |
| **"How do you audit a fraud decision 6 months later?"** | The transaction event with `fraud_decision`, `fraud_score`, `model_version`, and `features_used` is **immutable in Delta Lake Bronze**. DataHub lineage traces it from Kafka → S3 → Warehouse → Report. |
| **"What about transactions marked REVIEW?"** | They enter a **review queue** in DynamoDB. Risk analysts use Snowflake historical data to investigate. The analyst's outcome (`CONFIRMED_FRAUD` / `FALSE_POSITIVE`) is written back to Kafka and becomes training data. |
| **"How does the feature store stay consistent?"** | Flink **dual-writes**: every transaction event updates both the online feature store (for next fraud check) and Kafka/S3 (for audit trail). The online store is eventually consistent; the cold path is the source of truth for reconciliation. |

---

## 🔑 One-Liner for the Interview

> *"After the fraud API returns its decision, the transaction proceeds and the outcome event is emitted back to Kafka. This event feeds two loops: a **short loop** that immediately updates the feature store for the next transaction, and a **long loop** that flows through the data warehouse to power analytics, train the next model version, and satisfy regulatory audit requirements. Both loops are essential — the short loop for real-time accuracy, the long loop for continuous improvement and compliance."*

---

**See Also**: `interview-recommended-fixes.md` for the full architecture diagram with both loops explicitly drawn.
