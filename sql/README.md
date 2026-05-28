# SQL Coding Interview — Environment Setup

## Prerequisites
- SQLite, PostgreSQL, MySQL, or any SQL engine
- Optional: Docker for isolated PostgreSQL (`docker run -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres`)

## Virtual Environment Setup (Optional — for Python-based SQL runners)

If you want to run SQL via Python (e.g., `sqlite3` module or `sqlalchemy`):

```bash
# From the repo root
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt
```

## Schema

```sql
CREATE TABLE transactions (
    transaction_id INT PRIMARY KEY,
    user_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    transaction_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('completed', 'failed', 'pending'))
);
```

## Sample Data

```sql
INSERT INTO transactions VALUES
(1, 101, 150.00, '2024-05-20', 'completed'),
(2, 102, 200.50, '2024-05-21', 'completed'),
(3, 101,  75.25, '2024-05-22', 'completed'),
(4, 103, 300.00, '2024-05-15', 'pending'),
(5, 101,  50.00, '2024-05-10', 'failed'),
(6, 104, 500.00, '2024-05-18', 'completed'),
(7, 102, 120.00, '2024-05-19', 'completed'),
(8, 105,  90.00, '2024-05-05', 'completed'),
(9, 101, 250.00, '2024-04-30', 'completed'),
(10, 106, 80.00, '2024-05-01', 'completed'),
(11, 107, 1000.00, '2024-05-25', 'completed'),
(12, 101, 100.00, '2024-05-25', 'completed'),
(13, 108, 45.00, '2024-05-03', 'completed'),
(14, 102, 60.00, '2024-04-15', 'completed'),
(15, 103, 200.00, '2024-05-22', 'completed');
```

## Quick Start (SQLite)

```bash
sqlite3 interview.db < setup.sql
sqlite3 interview.db
```

## Questions

### Q1 — Top 3 Users by Revenue (Last 30 Days)
Find the top 3 users by total `completed` transaction amount in the last 30 days.
Return: `user_id`, `total_amount`

### Q2 — Most Recent Completed Transaction Per User
For each user, return their most recent `completed` transaction.
Return: `user_id`, `transaction_id`, `amount`, `transaction_date`

## Solutions
See `solutions.sql` for reference answers.

## Evaluation Criteria
- Correctness (does it produce the right output?)
- Readability (naming, formatting, comments)
- Performance awareness (indexes, filtering before aggregation)
- Edge cases (ties, NULLs, empty results)
