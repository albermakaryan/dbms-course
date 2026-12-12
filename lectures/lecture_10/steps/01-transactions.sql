-- ============================================================
-- Lecture 10 — Part 1: Safe changes (1.1 and habit 1)
-- psql, connected to lecture10:   psql lecture10
-- Outputs below are from PostgreSQL 14 (the same on 16 and 18).
-- ============================================================

-- ---- 1.1 Why: a sale only half saved ----
-- Customer 3 buys a ThinkPad X1 Carbon (product 1) in the shop. One sale is three writes:
--   1. the order header, 2. the order line, 3. one laptop less in stock.
-- As one transaction: all three are saved, or none.
BEGIN;
INSERT INTO orders VALUES (1601, 3, 1, '2024-12-31', '18:00', 'in_store', 'card', 'completed', NULL, NULL, 1250.00);
-- INSERT 0 1
INSERT INTO order_items VALUES (1601, 1, 1, 1250.00, 0, 1250.00);
-- INSERT 0 1
UPDATE products SET stockQuantity = stockQuantity - 1 WHERE productID = 1;
-- ERROR:  new row for relation "products" violates check constraint "products_stockquantity_check"
-- DETAIL:  Failing row contains (1, ThinkPad X1 Carbon, Laptops, Lenovo, 1250.00, 980.00, -1, t).
-- (the stock is 0; the 7th value, -1, is stockQuantity: see CREATE TABLE products in 00-setup.sql)
-- After an error, PostgreSQL refuses everything until the transaction ends:
SELECT count(*) FROM orders;
-- ERROR:  current transaction is aborted, commands ignored until end of transaction block
ROLLBACK;

-- Nothing of the half sale is left:
SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
FROM orders;
--  orders | completed_revenue
--     600 |         157078.41

-- ---- 1.2 Habit 1: BEGIN -> change -> check -> decide ----
-- Task: raise Audio prices by 10%.
BEGIN;
UPDATE products SET price = price * 1.10;          -- the WHERE is missing
-- UPDATE 37         <- read this number: there are only 4 Audio products
SELECT productName, price FROM products WHERE productID = 1;
--     productname     |  price
--  ThinkPad X1 Carbon | 1375.00      <- a laptop got the Audio price rise
ROLLBACK;                                          -- as if it never happened

BEGIN;
UPDATE products SET price = price * 1.10 WHERE category = 'Audio';
-- UPDATE 4
SELECT productName, price FROM products WHERE category = 'Audio' ORDER BY productID;
--   productname  | price
--  WH-1000XM5    | 328.90
--  AirPods Pro   | 273.90
--  Soundcore Q30 |  86.90
--  Flip 6        | 141.90
ROLLBACK;   -- in real life: COMMIT. Here we roll back so the lecture's numbers stay the same.

-- Check that the prices are back:
SELECT productName, price FROM products WHERE category = 'Audio' ORDER BY productID;
--   productname  | price
--  WH-1000XM5    | 299.00
--  AirPods Pro   | 249.00
--  Soundcore Q30 |  79.00
--  Flip 6        | 129.00
