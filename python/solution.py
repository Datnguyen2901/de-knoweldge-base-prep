"""
Python / Pandas Interview — Reference Solution
"""
import pandas as pd

# 1. Read CSV with date parsing
df = pd.read_csv('sales.csv', parse_dates=['order_date'])

# 2. Compute revenue (vectorized)
df['revenue'] = df['quantity'] * df['price']

# 3. Filter Q1 2024 using boolean indexing with parentheses
q1_mask = (
    (df['order_date'] >= '2024-01-01') &
    (df['order_date'] <= '2024-03-31')
)
df_q1 = df.loc[q1_mask]

# 4. Aggregate and sort
result = (
    df_q1
    .groupby('product', as_index=False)
    .agg(total_revenue=('revenue', 'sum'))
    .sort_values('total_revenue', ascending=False)
    .reset_index(drop=True)
)

print("=== Q1 2024 Revenue by Product ===")
print(result)

# ============================================================
# BONUS: Memory handling for files too large to fit in RAM
# ============================================================

"""
Strategy 1: Chunked processing (pure pandas)
- Use pd.read_csv(..., chunksize=100_000)
- Filter, compute revenue, groupby inside each chunk
- Maintain a running dict/DataFrame of partial sums
- After loop: combine partials and do final sort

Strategy 2: Use PySpark / Dask (recommended for >> RAM)
- PySpark: spark.read.csv(...).withColumn('revenue', col('quantity')*col('price'))
         .filter(...).groupBy('product').agg(sum('revenue'))
- Dask: drop-in replacement for pandas with dask.dataframe

Strategy 3: Polars (streaming)
- pl.scan_csv('sales.csv').filter(...).group_by(...).agg(...).collect(streaming=True)

Strategy 4: DuckDB (SQL-on-files without loading)
- duckdb.query("SELECT product, SUM(quantity*price) FROM 'sales.csv' WHERE ... GROUP BY product")
"""
