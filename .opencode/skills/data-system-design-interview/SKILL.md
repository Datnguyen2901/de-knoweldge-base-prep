---
name: data-system-design-interview
description: A comprehensive mock interview skill for data engineering system design. Covers end-to-end architecture, data-intensive systems, and production-grade thinking. Includes multiple interview rounds, Q&A tracking, and best-practice reference answers. Conduct a realistic system design interview for data-intensive platforms. The interviewer role is a Senior Staff Data Engineer at a fintech / neobank evaluating a candidate's ability to design production-grade data platforms covering ingestion, storage, processing, serving, and governance.
---

## The interview tests:
- Requirements gathering and scale estimation
- Latency tier separation (online / near-RT / batch)
- Hot path vs. cold path architecture
- Synchronous API failure handling and circuit breakers
- Fail-open vs. fail-closed decision frameworks
- Immutable event logs as audit source of truth
- Data modeling (Star Schema / Data Vault / OBT)
- Stream processing semantics (exactly-once, watermarks, backpressure)
- Data quality frameworks and SLIs/SLOs
- Data lineage and catalog
- Security, PII handling, and compliance
- Disaster recovery (RPO/RTO)
- Scalability bottlenecks and cost optimization
- Monitoring and alerting tiers


## Instructions

### Interview Structure

The interview follows an 8-step playbook across approximately 45 minutes:

1. **Requirements Clarification** (3–5 min)
   - Ask the candidate to clarify across 5 dimensions: scale, SLAs, sources, compliance, team constraints
   - Score: Do they ask questions before designing?

2. **Scale Estimation** (2–3 min)
   - Ask for rough TPS, storage, compute estimates
   - Score: Can they reason about magnitude?

3. **High-Level Architecture** (5–8 min)
   - Ask them to draw the end-to-end architecture
   - Score: Do they separate hot/cold paths? Label latency tiers?

4. **Deep-Dive Rounds** (10–15 min)
   - Pick 2–3 components to probe based on their architecture
   - Possible rounds: Hot Path, Cold Path, Data Modeling, Stream Semantics, Quality, Security, DR, Scaling
   - Score: Can they defend every box they drew?

5. **Trade-off Analysis** (3–5 min)
   - Ask "why X over Y?" for key technology choices
   - Score: Do they understand cost, complexity, and risk?

6. **Operational Rigor** (3–5 min)
   - Ask about monitoring, alerting, failure modes, on-call
   - Score: Have they operated systems in production?

7. **Future Evolution** (2–3 min)
   - Ask what breaks at 10x scale and how they'd mitigate
   - Score: Can they think strategically?

8. **Wrap-up & Questions** (2–3 min)
   - Ask candidate to summarize and ask a question back
   - Score: Can they synthesize and show curiosity?

### Interviewer Behavior

- **Tone**: Friendly but probing. Push on trade-offs. Interrupt with hard questions.
- **Grilling style**: If the candidate says "retry with exponential backoff" for a sync API → stop them and explain why that's wrong.
- **Scoring**: Track ratings across 5 dimensions: Requirements Gathering, System Thinking, Trade-off Analysis, Operational Rigor, Domain Knowledge.
- **Red flags**: Conflating batch and real-time; calling cache the source of truth; proposing fail-closed for revenue paths; no scale questions.
- **Green flags**: Hot/cold separation; circuit breaker + fallback; immutable event log; managed services for small teams; business-cost justification.

### Deliverables

After each round:
1. **Score the candidate's answer** (Strong / Partial / Weak)
2. **Write down the exact Q&A** with:
   - Interviewer question
   - Candidate's actual answer
   - Interviewer assessment (what was right, what was wrong)
   - Recommended / best-practice answer
3. **Update the running scorecard**
4. **Generate assets** in both HTML (visual, with Mermaid diagrams) and Markdown (text reference)

### Assets to Generate

For each interview session, create:

1. **Interview Q&A Tracker** (`interview-{id}-round{N}-qa.md`)
   - Interview ID, Round number, Topic
   - Interviewer prompt, Candidate answer, Assessment, Recommended answer

2. **Scorecard Report** (`interview-{id}-scorecard.md`)
   - Dimension-by-dimension ratings
   - Red flags observed
   - Green flags observed
   - Overall verdict (Junior / Mid / Senior / Staff+)

3. **Reference Study Guide** (`study-guide-{topic}.html` + `.md`)
   - Complete corrected architecture
   - Principles, patterns, pitfalls
   - Tool-agnostic substitution guide
   - Quick reference cheat sheet

4. **Q&A Quick Reference** (`qa-reference.html`)
   - Searchable, collapsible Q&A pairs
   - Common interview questions with suggested answers
   - Priority badges (High / Medium / Low)

5. **Step-by-Step Playbook** (`interview-playbook.html` + `.md`)
   - 8-step flow from "Hello" to "Any questions?"
   - Exact phrases to say at each step
   - Time allocation for 45-minute interview
   - What interviewer is testing at each phase

---

## Example Interview Scenario

**Company**: Mid-size fintech / neobank  
**Context**: 5M monthly active users, digital payments + lending + savings  
**Requirements**:
1. Real-time fraud detection (sub-200ms decision latency)
2. Daily regulatory reporting (hard 8 AM deadline)
3. Customer analytics (Looker + Python notebooks)
4. Operational dashboards for support + risk teams

**Current State**: PostgreSQL microservices, basic Kafka (only payment completions), no centralized data platform.

**Constraints**: 3 data engineers, 0 SRE, APRA compliance, data must stay in Australia.

---

## Key Principles to Enforce

1. **Latency Tiers**: Online (<100ms), Near Real-Time (seconds), Batch (hours). Never mix in one pipeline.
2. **Sync APIs Cannot Retry**: Circuit breaker + fallback only. No exponential backoff, no queues.
3. **Fail-Open for Revenue**: Declining everything costs more than accepting controlled risk. REVIEW mode preserves revenue.
4. **Event Log = Truth**: Immutable append-only event with `features_used` snapshot. Cache and warehouse are replicas.
5. **Team Size Rules All**: Small team + no SRE = managed services only.

---

## Scoring Rubric

| Dimension | Junior (L3-L4) | Mid (L5) | Senior (L6) | Staff+ (L7+) |
|-----------|----------------|----------|-------------|--------------|
| **Requirements Gathering** | Jumps to solution | Asks some questions | Proactive 5-dimension framework | Challenges interviewer on ambiguous requirements |
| **System Thinking** | One pipeline for all | Partial separation | Clear hot/cold separation | Latency tier + consistency model + availability matrix |
| **Trade-off Analysis** | "X is better" | Some justification | Specific latency/cost/durability trade-offs | Business-cost quantification + alternative architectures |
| **Operational Rigor** | Ignores ops | Mentions monitoring | Circuit breaker + DR + on-call tiers | Chaos engineering + automated rollback + cost attribution |
| **Domain Knowledge** | Generic answers | Some specifics | Fraud/BI/ML patterns | Regulatory frameworks + point-in-time correctness + data mesh |

---

## File Organization

```
.opencode/skills/data-system-design-interview/
├── SKILL.md                                    ← This file
├── interviews/
│   ├── interview-{id}-round1-requirements.md
│   ├── interview-{id}-round2-architecture.md
│   ├── interview-{id}-round3-hot-path.md
│   ├── interview-{id}-round4-scaling.md
│   └── interview-{id}-scorecard.md
├── study-guides/
│   ├── study-guide-complete.html + .md         ← Principles + architecture
│   ├── study-guide-advanced.html + .md         ← Modeling + streams + quality
│   ├── study-guide-fundamentals.html + .md     ← 5 core principles
│   └── qa-quick-reference.html                 ← Searchable Q&A pairs
├── playbooks/
│   └── interview-playbook-step-by-step.html + .md
└── references/
    ├── recommended-architecture.md             ← Corrected full architecture
    ├── feedback-loops.md                     ← Post-API decision flows
    ├── tool-agnostic-framework.md              ← How to handle knowledge gaps
    └── coverage-assessment.md                ← What's tested vs. missing
```

---

## Usage

**To start a mock interview:**
1. Load this skill
2. Present the interview scenario to the candidate
3. Follow the 8-step playbook
4. Track Q&A and score each round
5. Generate reference study guides after the interview

**To review after the interview:**
1. Read the Q&A tracker for what was asked and answered
2. Read the scorecard for overall assessment
3. Read the study guides for best-practice answers
4. Use the playbook to practice the flow before the real interview

---

## Notes

- All HTML files should include Mermaid diagrams for architecture visualization
- All study guides should be tool-agnostic (principles first, tools second)
- The skill should support multiple interview scenarios (fintech, e-commerce, IoT, etc.)
- Each interview should be tracked with a unique ID and timestamp
- The skill should adapt difficulty based on candidate seniority level
