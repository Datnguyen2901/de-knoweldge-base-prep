# Python / Pandas Coding Interview — Environment Setup

## Prerequisites
- Python 3.8+

## Virtual Environment Setup (Recommended)

```bash
# From the repo root
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt   # installs pandas, pyspark
```

## Quick Start

```bash
# Make sure the venv is activated
python setup.py        # generates sales.csv
python candidate.py    # your solution
python solution.py     # reference solution
```

## Files

| File | Purpose |
|------|---------|
| `setup.py` | Generates `sales.csv` with sample data |
| `candidate.py` | Your implementation (rename/edit) |
| `solution.py` | Reference answer with best practices |
| `README.md` | This file |

## Problem Statement

Using the generated `sales.csv`:

1. Read the CSV into a pandas DataFrame
2. Compute `revenue = quantity * price`
3. Find **total revenue per product** for **Q1 2024** (Jan–Mar)
4. Return a DataFrame sorted by total revenue descending

**Bonus:** How would you handle a file too large to fit in memory?

## Evaluation Criteria
- Correctness (right columns, right filter, right aggregation)
- Pandas idioms (vectorized operations, not loops)
- Type safety (date parsing, numeric types)
- Memory awareness (chunking, alternatives like Polars/Dask/PySpark)
