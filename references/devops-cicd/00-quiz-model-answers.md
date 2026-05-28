# Phase 1 Quiz — DevOps/CI/CD Senior-Level Model Answers

## Q1: GitHub Actions — workflow, job, step, matrix

**Senior answer:**

| Level | Scope | Shares | Runners |
|---|---|---|---|
| **Workflow** | Entire CI/CD process (`.yml` file) | Trigger config, env vars, concurrency | N/A — defines trigger |
| **Job** | Logical unit of work | `needs`, `if`, `environment` | Each job gets its own runner |
| **Step** | A single command or action | Bash or `uses: actions/checkout@v4` | Runs sequentially within a job |

**Matrix strategy**:

```yaml
jobs:
  test:
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]
        os: [ubuntu-latest, macos-latest]
      fail-fast: false    # don't cancel other matrix jobs on failure
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
```

Matrix creates **N × M independent job runs**, each with its own runner. Use `fail-fast` wisely — turn it off when you want to see all failures, not just the first.

## Q2: Monorepo — selective testing for shared library changes

**Senior answer:**

**Option A — `paths` filter on workflow trigger** (simple):

```yaml
on:
  pull_request:
    paths:
      - 'shared-lib/**'
      - 'service-a/**'
```

But this runs the whole workflow — you can't gate individual jobs.

**Option B — `dorny/paths-filter` action** (recommended):

```yaml
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      shared: ${{ steps.filter.outputs.shared }}
      service-a: ${{ steps.filter.outputs.service-a }}
    steps:
      - uses: dorny/paths-filter@v3
        id: filter
        with:
          filters: |
            shared: 'shared-lib/**'
            service-a: 'service-a/**'

  test-shared:
    needs: changes
    if: ${{ needs.changes.outputs.shared == 'true' }}
    runs-on: ubuntu-latest
    steps:
      - run: cd shared-lib && poetry run pytest

  test-service-a:
    needs: changes
    if: ${{ needs.changes.outputs.service-a == 'true' }}
    runs-on: ubuntu-latest
    steps:
      - run: cd service-a && poetry run pytest
```

This way, a change to `shared-lib/` only triggers `test-shared`, not `test-service-a`.

## Q3: Blue-Green — data pipeline vs web service

**Senior answer:**

| Aspect | Web Service | Data Pipeline |
|---|---|---|
| Cutover mechanism | Load balancer switches target group | Metadata pointer switch (table/view name, catalog schemag |
| Rollback | Flip LB back to Blue target group | Point metadata back to Blue table |
| State | Stateless (new version serves requests) | Stateful — Green must be fully caught up before cutover |
| Traffic | Gradual (canary) or instant | Atomic (one ALTER VIEW or metadata update) |
| Old version | Keep running for rollback window | Keep for time-travel queries, decommission after TTL |

**Web service Blue-Green:**
```
Blue (v1) ──┐
             ├── ALB ── Users
Green (v2) ──┘     → Switch target group → Green serves all traffic
```

**Data pipeline Blue-Green:**
```
Bronze → Silver → Blue (v1 table) ──┐
                                      ├── Downstream consumers (via view)
Bronze → Silver → Green (v2 table) ──┘
                                     → ALTER VIEW gold.orders TO gold.orders_v2
```

## Q4: Terraform — resource manually deleted, reconcile state

**Senior answer:**

When a resource is deleted outside Terraform, `terraform plan` shows:

```
  # aws_sqs_queue.my_queue will be created
  + resource "aws_sqs_queue" "my_queue" { ... }
```

Terraform sees the resource in config but **not in state**, so it plans to create it.

**Two reconciliation strategies:**

| Scenario | Solution |
|---|---|
| Resource still exists in AWS (shouldn't have been deleted) | `terraform import aws_sqs_queue.my_queue <arn>` — brings it back into state, no changes |
| Resource is truly gone (intentionally deleted) | `terraform state rm aws_sqs_queue.my_queue` — removes from state, then `terraform apply` recreates |

Never edit state files manually — always use `terraform state` commands or `terraform import`.

## Q5: SAST finds hardcoded secret — remediation process

**Senior answer:**

**Step 1 — Rotate the secret NOW**
```bash
aws secretsmanager rotate-secret --secret-id my-api-key
```
Don't set a future rotation policy — rotate immediately. The leaked secret is compromised.

**Step 2 — Audit git history**
```bash
git log --all --oneline --diff-filter=M -- <file>
git grep "AKIA" $(git rev-list --all)   # search for leaked keys
```

**Step 3 — Purge from git history** (before push; if pushed, coordinate with team)
```bash
# Install BFG Repo-Cleaner
bfg --replace-text secrets.txt
git reflog expire --expire=now --all && git gc --prune=now --aggressive
git push --force
```

**Step 4 — Prevent recurrence**
- Pre-commit hook: `.gitleaks.toml`
```toml
title = "Gitleaks config"
[[rules]]
id = "aws-access-token"
regex = '''(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}'''
```
- Pre-receive hook on GitHub/GitLab to block secrets at push time
- SAST in CI (`github/codeql-action`, `gitleaks-action`, `trufflehog`)

**Step 5 — Postmortem**
- Why was the secret in code? Env var template? Config committed?
- Add `*.secret` to `.gitignore`, enforce `.env` not committed
