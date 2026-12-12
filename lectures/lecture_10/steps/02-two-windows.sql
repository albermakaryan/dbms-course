-- ============================================================
-- Lecture 10 — Part 1.3, habit 2: one report = one moment
-- Open TWO psql windows on lecture10:  A (the analyst)  and  B (a colleague who sells).
-- Type each line in the window it is marked for, in this order.
-- Do not run this file with \i: it is a script for two windows.
-- Outputs: PostgreSQL 14 (the same on 16 and 18).
-- ============================================================

-- ---- 1.3 A report that doesn't add up ----
-- A (analyst) runs a report in two queries. Between them, B saves an online sale.
/* A */ SELECT sum(orderTotal) AS completed_revenue FROM orders WHERE status = 'completed';
--       157078.41
/* B */ BEGIN;
/* B */ INSERT INTO orders VALUES (1601, 3, NULL, '2024-12-31', '20:00', 'online', 'card', 'completed', NULL, NULL, 1100.00);
/* B */ INSERT INTO order_items VALUES (1601, 7, 1, 1100.00, 0, 1100.00);
/* B */ COMMIT;
/* A */ SELECT channel, sum(orderTotal) AS revenue FROM orders WHERE status = 'completed' GROUP BY channel ORDER BY channel;
--   channel  |  revenue
--  in_store  | 100222.48
--  online    |  57955.93
-- 100,222.48 + 57,955.93 = 158,178.41, but the total line said 157,078.41.
-- Each query sees the data committed when IT started (Read Committed, the default).

-- The fix: run the whole report in one REPEATABLE READ transaction.
/* A */ BEGIN ISOLATION LEVEL REPEATABLE READ;
/* A */ SELECT sum(orderTotal) AS completed_revenue FROM orders WHERE status = 'completed';
--       158178.41
/* B */ BEGIN;
/* B */ INSERT INTO orders VALUES (1602, 3, NULL, '2024-12-31', '20:00', 'online', 'card', 'completed', NULL, NULL, 1100.00);
/* B */ INSERT INTO order_items VALUES (1602, 7, 1, 1100.00, 0, 1100.00);
/* B */ COMMIT;
/* A */ SELECT channel, sum(orderTotal) AS revenue FROM orders WHERE status = 'completed' GROUP BY channel ORDER BY channel;
--   channel  |  revenue
--  in_store  | 100222.48
--  online    |  57955.93       <- the parts add up to the total: 158,178.41
/* A */ COMMIT;

-- Clean up: back to the lecture's data
/* A */ DELETE FROM order_items WHERE orderID IN (1601, 1602);
/* A */ DELETE FROM orders WHERE orderID IN (1601, 1602);
/* A */ SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue FROM orders;
--  orders | completed_revenue
--     600 |         157078.41
