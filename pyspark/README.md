# PySpark Coding Interview — Environment Setup

## Prerequisites
- Python 3.8+
- Java 8 or 11 (required by Spark)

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
python setup.py        # creates a Spark session + sample DataFrame
python candidate.py    # your solution
python solution.py     # reference solution
```

## Files

| File | Purpose |
|------|---------|
| `setup.py` | Creates a SparkSession and a sample `transactions` DataFrame |
| `candidate.py` | Your implementation (rename/edit) |
| `solution.py` | Reference answer with best practices |
| `README.md` | This file |

## Schema

```
transactions: DataFrame
  transaction_id: Integer
  user_id: Integer
  amount: Double
  transaction_date: String (YYYY-MM-DD)
  status: String
  product: String
```

## Questions

### Q1 — Aggregation
Compute total and average `completed` transaction amount per user.
Return: `user_id`, `total_amount`, `avg_amount`

### Q2 — Date Handling + Filter + Aggregate
Convert `transaction_date` from String to Date. Filter Q1 2024. Sum amount per product.
Return: `product`, `q1_total`

### Q3 — Conceptual
Difference between `groupBy().agg()` and `pivot()`?

## Evaluation Criteria
- Correct PySpark API usage (DataFrame API, not SQL strings)
- Type conversions (`to_date`, `col` expressions)
- Performance awareness (avoid collect() on large data, use explain())
- Understanding of lazy evaluation and transformations vs actions
