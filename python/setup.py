"""
Python / Pandas Interview — Data Generator
Run this to create sales.csv for the coding exercise.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)

n = 10000
products = ['Widget-A', 'Widget-B', 'Gadget-X', 'Gadget-Y', 'Thingamajig']

# Generate dates spanning 2023-2024
start = datetime(2023, 1, 1)
dates = [start + timedelta(days=int(x)) for x in np.random.randint(0, 730, size=n)]

df = pd.DataFrame({
    'order_id': range(1, n + 1),
    'product': np.random.choice(products, size=n),
    'quantity': np.random.randint(1, 20, size=n),
    'price': np.round(np.random.uniform(10.0, 500.0, size=n), 2),
    'order_date': [d.strftime('%Y-%m-%d') for d in dates]
})

df.to_csv('sales.csv', index=False)
print(f"Generated sales.csv with {n} rows")
