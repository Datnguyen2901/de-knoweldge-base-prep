"""
PySpark Interview — Setup
Creates a SparkSession and a sample transactions DataFrame.
"""
from pyspark.sql import SparkSession
from pyspark.sql import Row

spark = SparkSession.builder \
    .appName("DE-Interview") \
    .master("local[*]") \
    .getOrCreate()

# Sample data
data = [
    Row(transaction_id=1, user_id=101, amount=150.00, transaction_date='2024-05-20', status='completed', product='Widget-A'),
    Row(transaction_id=2, user_id=102, amount=200.50, transaction_date='2024-05-21', status='completed', product='Widget-B'),
    Row(transaction_id=3, user_id=101, amount=75.25,  transaction_date='2024-05-22', status='completed', product='Widget-A'),
    Row(transaction_id=4, user_id=103, amount=300.00, transaction_date='2024-05-15', status='pending',  product='Gadget-X'),
    Row(transaction_id=5, user_id=101, amount=50.00,  transaction_date='2024-05-10', status='failed',   product='Widget-A'),
    Row(transaction_id=6, user_id=104, amount=500.00, transaction_date='2024-05-18', status='completed', product='Gadget-X'),
    Row(transaction_id=7, user_id=102, amount=120.00, transaction_date='2024-05-19', status='completed', product='Widget-B'),
    Row(transaction_id=8, user_id=105, amount=90.00,  transaction_date='2024-05-05', status='completed', product='Gadget-Y'),
    Row(transaction_id=9, user_id=101, amount=250.00, transaction_date='2024-04-30', status='completed', product='Widget-A'),
    Row(transaction_id=10, user_id=106, amount=80.00,  transaction_date='2024-05-01', status='completed', product='Gadget-Y'),
    Row(transaction_id=11, user_id=107, amount=1000.00, transaction_date='2024-05-25', status='completed', product='Widget-B'),
    Row(transaction_id=12, user_id=101, amount=100.00, transaction_date='2024-05-25', status='completed', product='Widget-A'),
    Row(transaction_id=13, user_id=108, amount=45.00,  transaction_date='2024-05-03', status='completed', product='Gadget-X'),
    Row(transaction_id=14, user_id=102, amount=60.00,  transaction_date='2024-04-15', status='completed', product='Widget-B'),
    Row(transaction_id=15, user_id=103, amount=200.00, transaction_date='2024-05-22', status='completed', product='Gadget-Y'),
    Row(transaction_id=16, user_id=101, amount=175.00, transaction_date='2024-02-10', status='completed', product='Widget-A'),
    Row(transaction_id=17, user_id=102, amount=220.00, transaction_date='2024-03-15', status='completed', product='Widget-B'),
    Row(transaction_id=18, user_id=104, amount=80.00,  transaction_date='2024-01-20', status='completed', product='Gadget-X'),
    Row(transaction_id=19, user_id=105, amount=300.00, transaction_date='2024-03-30', status='completed', product='Gadget-Y'),
    Row(transaction_id=20, user_id=106, amount=150.00, transaction_date='2024-01-05', status='pending',  product='Widget-A'),
]

transactions = spark.createDataFrame(data)
transactions.createOrReplaceTempView("transactions")

print("Schema:")
transactions.printSchema()

print("\nSample data:")
transactions.show(5)
