# Lab: transactions and views

You are the data analyst of **Chinook**, an online music store. You will correct data safely with transactions, define shared numbers with views, and keep a stored report up to date with a materialized view.

**Rules**
- Work in your `chinook` database. Do the tasks in order: later results depend on earlier changes.
- Change only the copies in the schema `lab`. Run the setup again at any time to start over.
- **Revenue** means `unit_price * quantity`.
- A **session** is one connection to the database. Tasks 4 and 5 need two sessions open at the same time: yours (**A**) and a colleague's (**B**). Find out how to open two separate connections in the tool you use. Check it: `SELECT pg_backend_pid();` must return a different number in each session. If you can't open two sessions, skip tasks 4 and 5; they are optional.
- Some steps fail on purpose. When a step says **Record**, write down the result or the message.

## Setup

```sql
DROP SCHEMA IF EXISTS lab CASCADE;
CREATE SCHEMA lab;

-- 1. the structure: LIKE copies columns, types and keys, but no rows
CREATE TABLE lab.invoice      (LIKE public.invoice      INCLUDING ALL);
CREATE TABLE lab.invoice_line (LIKE public.invoice_line INCLUDING ALL);

-- 2. the data: copy every row
INSERT INTO lab.invoice      SELECT * FROM public.invoice;
INSERT INTO lab.invoice_line SELECT * FROM public.invoice_line;

-- 3. the rules: lines belong to an invoice; refunds must be positive
ALTER TABLE lab.invoice_line ADD FOREIGN KEY (invoice_id) REFERENCES lab.invoice;
CREATE TABLE lab.refund (invoice_id INT PRIMARY KEY, amount NUMERIC(10,2) NOT NULL CHECK (amount > 0));

-- check
SELECT (SELECT count(*) FROM lab.invoice) AS invoices,        -- 412
       (SELECT count(*) FROM lab.invoice_line) AS lines;      -- 2240
```

## Part 1. Transactions

**1. Measure a deletion without deleting.** Before a clean-up job runs, you are asked how the database would delete the lines of one invoice, and how long it takes. Measure it on invoice 5, but nothing may actually be deleted.
1. Start a transaction.
2. Run `EXPLAIN ANALYZE` on the deletion of all lines of invoice 5. **Record**:
   - the execution time;
   - how many rows the scan found;
   - whether the database used an index.
3. Count the lines of invoice 5. **Record** the count.
4. Roll the transaction back, and count again. **Record** the count.
5. In one sentence: why did step 3 give that count, and why did you need the transaction?

**2. A price correction.** Invoice 98 was billed too low: the `unit_price` of each of its lines must be 10% higher.
1. Start a transaction and make the change.
2. Before committing, check the changed lines. **Record** how many lines changed and their new `unit_price`.
3. Commit.

**3. A cancellation: all or nothing.** The customer of invoice 1 cancelled. A cancellation is three changes, made in one transaction, in this order:
1. delete the lines of invoice 1;
2. delete invoice 1;
3. insert the refund into `lab.refund`: invoice `1`, amount `1.98`.

First a clerk makes a typo:
- Run the transaction with amount `0` instead. The refund is rejected. **Record** the error.
- Still in the same transaction, run any `SELECT`. **Record** the message.
- Roll back. Check that invoice 1 and its lines still exist. **Record** the number of lines.

Then run the transaction again with amount `1.98`, and commit.

**4. Two sessions change the same rows.**
1. **A:** start a transaction and delete the lines of invoice 2. Do not commit or roll back yet.
2. **B:** count the lines of invoice 2. **Record** the count.
3. **B:** run `UPDATE lab.invoice_line SET quantity = 2 WHERE invoice_id = 2;`. **Record** what happens in B.
4. **A:** roll back. **Record** what happens in B now, and the message B gets.
5. In one sentence each, explain the results of steps 2 and 3.

**5. A report that adds up.** Finance needs two numbers: the total revenue of `lab.invoice_line`, and the revenue per `billing_country` (joining `lab.invoice`). These are two separate queries.
1. **A:** run both queries in one transaction, with the isolation level that guarantees both queries see the same data.
2. **B:** between A's two queries, run `INSERT INTO lab.invoice_line VALUES (100001, 412, 1, 0.99, 1);`.
3. **A:** commit. Then run the total query once more.
4. **Record:**
   - the total from step 1;
   - the sum of the countries from step 1;
   - the isolation level you used;
   - the total from step 3.

## Part 2. Views

**6. One definition of sales.** Create the view `lab.sales`, with one row per row of `lab.invoice_line`. The columns, in this order:
- `invoice_line_id`, `invoice_id`, `invoice_date`;
- `month`: the first day of the invoice's month;
- `billing_country`;
- `genre`: the genre's name, through `public.track` and `public.genre`;
- `revenue`.

Check that the total revenue of `lab.sales` equals the total revenue of `lab.invoice_line`.

**7. Best genres.** Using `lab.sales`, find the 3 genres with the highest revenue. **Record** them, with their revenue.

**8. Monthly revenue.** Create the view `lab.monthly_revenue` from `lab.sales` (not from the tables), with these columns:
- `month`;
- `invoices`: the number of different invoices;
- `revenue`.

**Record** the row for December 2025.

**9. Add a column to a view.** Marketing needs `customer_id` (from `lab.invoice`) in `lab.sales`.
1. Add it as the **last** column, without dropping the view.
2. Now try to make it the **second** column, again without dropping the view. **Record** the error.

**10. Rename a view.**
1. Rename `lab.sales` to `lab.sales_lines`.
2. Query `lab.monthly_revenue`. Does it still work?
3. Show its definition with `SELECT pg_get_viewdef('lab.monthly_revenue');`. **Record** which view it reads from now.
4. Rename `lab.sales_lines` back to `lab.sales`.

**11. Change data through a view.** The US sales team may see only US invoices.
1. Create the view `lab.usa_invoices`: the columns `invoice_id`, `customer_id`, `invoice_date`, `billing_city`, `billing_country`, `total` of `lab.invoice`, in this order, for `billing_country = 'USA'` only.
2. Through the view, set `billing_city` to `'Cambridge'` for invoice 5. **Record** the `billing_city` of invoice 5 in `lab.invoice`.
3. Through the view, insert `(1000, 2, '2025-12-31', 'Berlin', 'Germany', 0.99)`. **Record** whether invoice 1000 is in the view, and whether it is in `lab.invoice`.
4. Recreate the view so that inserting a row the view would not show is rejected. Then insert `(1001, 2, '2025-12-31', 'Berlin', 'Germany', 0.99)` through it. **Record** the error.
5. Try `UPDATE lab.monthly_revenue SET revenue = 0;`. **Record** the error.

**12. Drop views.**
1. Try to drop `lab.sales`. **Record** the error.
2. In a transaction:
   1. drop `lab.sales` together with every view that depends on it;
   2. list the views left in the schema `lab`, and **record** them;
   3. roll back.
3. Drop `lab.usa_invoices`. Then run a drop statement for it again, written so that it gives no error when the view no longer exists.

## Part 3. Materialized views

**13. A stored report.** The dashboard reads `lab.monthly_revenue` and is slow.
1. Create the materialized view `lab.monthly_revenue_mv` as `SELECT * FROM lab.monthly_revenue`.
2. A late sale arrives: `INSERT INTO lab.invoice_line VALUES (100002, 412, 1, 0.99, 1);`
3. **Record** December 2025's revenue in `lab.monthly_revenue` and in `lab.monthly_revenue_mv`.
4. Update the materialized view with the current data. **Record** both numbers again.
5. In one sentence: when would you use a materialized view instead of a view?

**14. Change a materialized view by hand.** Try `UPDATE lab.monthly_revenue_mv SET revenue = 0;`. **Record** the error.

**15. Drop a materialized view.**
1. Try `DROP VIEW lab.monthly_revenue_mv;`. **Record** the error.
2. Try to drop `lab.monthly_revenue`. **Record** the error.
3. Drop `lab.monthly_revenue_mv` correctly.
