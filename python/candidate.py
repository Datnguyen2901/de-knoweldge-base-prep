"""
Python / Pandas Interview — Candidate Template
Fill in your solution below.
"""
import pandas as pd

# 1. Read CSV
# TODO: add parse_dates for order_date
df = pd.read_csv('sales.csv')

# 2. Compute revenue
# TODO
df['revenue'] = ...

# 3. Filter Q1 2024 (Jan 1 - Mar 31)
# TODO: use boolean indexing with parentheses
q1_mask = ...
df_q1 = ...

# 4. Aggregate and sort
# TODO: groupby product, sum revenue, sort descending
result = ...

print(result)

# BONUS: Memory handling for large files
# TODO: describe your strategy
