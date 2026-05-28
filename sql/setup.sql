-- SQL Interview Setup
-- Run this to create the schema and seed data

DROP TABLE IF EXISTS transactions;

CREATE TABLE transactions (
    transaction_id INT PRIMARY KEY,
    user_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    transaction_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL
);

INSERT INTO transactions (transaction_id, user_id, amount, transaction_date, status) VALUES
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
