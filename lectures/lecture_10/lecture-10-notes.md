# Lecture 10 — Numbers you can trust: transactions and views: Class Notes

*Scope: inside the shop's database: transactions as an analyst meets them (all or nothing, the safety net, one moment per report, the transaction Python opens for you, ACID) and views (one definition of a number, and who may read it). Engine internals are left out on purpose. Every Demo number below comes from a real run: PostgreSQL 18 (also on 14, identical).*

**One sentence to carry through the lecture:**

> **A number is only as good as the way it got there.**

**The story:** make the shop's numbers trustworthy where they live: change data safely (Part 1), and define every number once (Part 2). Lecture 11 then takes the data out of the database.

---

## Part 0 — Setup

- **PostgreSQL:** `./setup.sh` (or `psql postgres` → `\i steps/00-setup.sql` from `lecture_10/`) drops and recreates **`lecture10`**: the shop of Lectures 4–6, same CSVs (600 orders, 965 lines, completed revenue **157,078.41**). The connection string is `LECTURE10_DSN` (default `postgresql://postgres:postgres@localhost:5432/lecture10`).
- **The notebook** `lecture-10-notebook.py` runs `setup.sh` at its start, then runs every demo as plain SQL cells, one statement per cell. Each cell's first line says where it runs: **PostgreSQL (analyst)**, your psql window; **PostgreSQL (colleague)**, someone else's window, for the moments when another person changes data at the same time (1.3). Cells that change data add `RETURNING`, so they show the changed rows where psql prints `UPDATE 37`. The statements that fail on purpose (1.1, 2.4, 2.7) are Python cells: `show_error(connection, SQL)` runs the SQL and shows the error in a red box, so the notebook runs to the end. 1.4's script is Python on purpose. The description above each cell says what it does; the answer comes after the demo.
- **Step files:** `steps/01–03` are psql (02, the 1.3 report, is a script for two windows, not for `\i`).

---

## Part 1 — Safe changes: transactions

### 1.1 One sale = one transaction

A sale = insert the order, insert its line, take one off the stock: three writes that must be saved all or none. Every statement is a transaction on its own ("each individual statement has an implicit BEGIN and (if successful) COMMIT wrapped around it"[^tx]), so the three must be made **one**:

```sql
BEGIN;
INSERT INTO orders ...;  INSERT INTO order_items ...;
UPDATE products SET stockQuantity = stockQuantity - 1 WHERE productID = 1;   -- ERROR: check constraint
ROLLBACK;
```

**Demo (`01`):** customer 3 buys a ThinkPad X1 Carbon, which has stock 0. The `UPDATE` fails the `CHECK (stockQuantity >= 0)`; the `DETAIL` row shows stock -1 as the 7th value (the notebook opens `CREATE TABLE products` next to the error). After an error, PostgreSQL refuses every statement until `ROLLBACK`. After `ROLLBACK`: still 600 orders and **157,078.41**. "The essential point of a transaction is that it bundles multiple steps into a single, all-or-nothing operation."[^tx] (Notebook diagram *One sale, three writes*.)

### 1.2 Habit: BEGIN → change → check → decide

Task: Audio prices +10%. **Demo:** `UPDATE products SET price = price * 1.10;`. psql answers **`UPDATE 37`**, but there are 4 Audio products: the `WHERE` is missing (the ThinkPad is now 1,375.00). `ROLLBACK`, and it never happened. With `WHERE category = 'Audio'` it is `UPDATE 4`: check the four prices, then `COMMIT`.

> **Habit:** before any `UPDATE` or `DELETE` on real data, type `BEGIN`. Read the row count. Look at the result. Then `COMMIT` or `ROLLBACK`. (Notebook diagram *BEGIN → change → check → decide*.)

### 1.3 A report of several queries

The analyst runs a total, then revenue per channel; in between, a colleague commits an online sale of 1,100.00. **Demo:** the total says **157,078.41**; the channels say 100,222.48 + 57,955.93 = **158,178.41**. "Read Committed is the default isolation level in PostgreSQL", and a query there "sees only data committed before the query began".[^iso]

> **Habit:** run the report as one transaction, `BEGIN ISOLATION LEVEL REPEATABLE READ; … COMMIT;`: it "only sees data committed before the transaction began",[^iso] so the parts add up to the total. (`02` shows it in two psql windows; notebook diagram *A report that doesn't add up*.)

### 1.4 Python opens a transaction for you

psql commits each statement unless you type `BEGIN`. psycopg does the opposite: "by default, any database operation will start a new transaction".[^psycopg] **Demo (notebook; 10 Flip 6 speakers arrive, 3 in stock):** a default connection adds 10 and is closed without `commit()`: still **3**, the restock is lost with no error ("If the connection is closed with a transaction open, no COMMIT command is sent"[^psycopg]). Inside `with psycopg.connect(...) as conn:` psycopg "will commit the connection at the end of the block"[^psycopg]: **13**. (The stock is put back to 3.)

- An open transaction holds the rows it changed ("locks are held by the session"[^psycopg]): others' queries wait. "My query hangs" usually means someone's notebook or SQL client left a transaction open.
- SQLAlchemy (which pandas' `to_sql` uses[^tosql]) works the same way: "The transaction is not committed automatically".[^sqlalchemy] DBeaver: "Production connections use Manual commit".[^dbeaver]

> **Habit:** in Python, write changes inside a `with` block (or call `commit()`), and close connections you no longer need. (Notebook diagram *Python opens a transaction for you*.)

### 1.5 ACID: the four promises of a transaction

ACID is "a set of properties of database transactions intended to guarantee data validity despite errors, power failures, and other mishaps"; "In 1983, Andreas Reuter and Theo Härder coined the acronym ACID".[^acid] The classic definitions:

- **Atomicity** "guarantees that each transaction is treated as a single "unit", which either succeeds completely or fails completely."
- **Consistency** "ensures that a transaction can only bring the database from one consistent state to another, preserving database invariants" (any data written must be valid by all defined rules: constraints, cascades, triggers).
- **Isolation** "ensures that concurrent execution of transactions leaves the database in the same state that would have been obtained if the transactions were executed sequentially."
- **Durability** "guarantees that once a transaction has been committed, it will remain committed even in the case of a system failure (e.g., power outage or crash)."

In plain words, with where Part 1 showed each (notebook diagram *Four promises of a transaction*):

| | the promise | seen in |
|---|---|---|
| **A**tomicity | "either succeeds completely or fails completely"[^acid] | 1.1, 1.2: `ROLLBACK` undid everything since `BEGIN` |
| **C**onsistency | the declared rules (constraints) still hold[^acid] | 1.1: the `CHECK` on stock |
| **I**solation | concurrent transactions behave as if "executed sequentially"[^acid] | 1.3: the problem (each query its own moment); `REPEATABLE READ` is the fix |
| **D**urability | "once a transaction has been committed, it will remain committed"[^acid], thanks to a write-ahead log[^wal] | not demoed |

---

## Part 2 — Views: one definition of a number

### 2.1 Three analysts, three "revenue 2024"

**Demo (`03`):** every order **177,770.91** (includes returned and cancelled); completed **157,078.41**; completed but joined to `employees` to get the salesperson **100,222.48**, because the `INNER JOIN` drops every online order (Lecture 4). Three queries, no errors, three numbers in three slide decks (notebook diagram *Three queries, three “revenues”*).

### 2.2 `CREATE VIEW`: write the definition once

```sql
CREATE VIEW sales AS
SELECT o.orderID, o.orderDate, date_trunc('month', o.orderDate)::date AS month,
       o.channel, c.city, c.firstName || ' ' || c.lastName AS customer, o.orderTotal
FROM orders o JOIN customers c USING (customerID)
WHERE o.status = 'completed';
```

Everyone asks the view like a table. **Demo:** 529 orders, 157,078.41; per city Yerevan 88,219.08, Gyumri 46,999.14, Abovyan 12,272.54, Vanadzor 9,587.65. "CREATE VIEW defines a view of a query. The view is not physically materialized."[^createview] A view stores the query, not the rows (`pg_get_viewdef('sales')` prints the stored `SELECT`), so every read runs the query on the current data: a new sale is in `sales` at once (2.6 shows it next to a materialized view).

### 2.3 Views on views: raw → clean → report

`monthly_revenue` is a `GROUP BY month` over `sales`. **Demo:** December 74 orders / 27,875.83, November 66 / 15,381.65, October 37 / 10,956.11. The chain **orders (raw) → sales (clean) → monthly_revenue (report)** comes back in Lecture 11, as the warehouse's layers and in dbt (notebook diagram *A view stores the query, not the rows*).

### 2.4 Read the error: a view protects what it depends on

**Demo:** `DROP VIEW sales` → `cannot drop view sales because other objects depend on it` / `view monthly_revenue depends on view sales`. `ALTER TABLE orders DROP COLUMN channel` → `view sales depends on column channel of table orders`. Nobody breaks your report by accident. To see in advance who depends on what, ask the catalog: `information_schema.view_table_usage` lists the views built on `sales` (`monthly_revenue`; the notebook shows this one), and `view_column_usage` lists the columns of `orders` that `sales` uses (6, `channel` among them).[^viewusage] The hint says `DROP ... CASCADE`: it drops the object **and everything that depends on it**.[^dropview] **Demo (inside `BEGIN … ROLLBACK`):** `DROP VIEW sales CASCADE;` → `NOTICE:  drop cascades to view monthly_revenue`; `information_schema.views` then lists no views at all; after `ROLLBACK` both are back. `ALTER TABLE orders DROP COLUMN channel CASCADE` would drop both views too (`drop cascades to 2 other objects`). So `CASCADE` is never the quick fix: read the `DETAIL` first.

### 2.5 Trap: `SELECT *` in a view is frozen

**Demo:** `CREATE VIEW product_list AS SELECT * FROM products`, then add a column `warrantyMonths`: the table has it, the view doesn't. "Though * was used to create the view, columns added later to the table will not be part of the view."[^createview] Name the columns in a view. (The demo runs in `BEGIN … ROLLBACK`; in PostgreSQL even `CREATE` and `ALTER` roll back.)

### 2.6 Materialized view: fast, but a snapshot

A materialized view runs the query once and keeps the result: it "persist[s] the results in a table-like form", so "the data is not always current".[^matview] **Demo, on disk:** `pg_relation_size` gives `sales` and `monthly_revenue` **0 bytes** (a view stores only its query: "not physically materialized"[^createview]), the materialized view **8,192 bytes** (its 12 rows, one 8 kB page, Lecture 7), the `orders` table 65,536. **Demo, freshness:** after a new December sale, the view says **28,975.83** and the materialized view still **27,875.83**, with no warning. `REFRESH MATERIALIZED VIEW` "completely replaces the contents of a materialized view"[^refresh]: both say 28,975.83. (The notebook runs it all inside `BEGIN … ROLLBACK`: the materialized view and the sale disappear again.)

> Every stored result (a materialized view, an extract, a dashboard's cache, a warehouse) has the same question: **as of when?**

### 2.7 Analysts get views, not tables

**Demo:** `CREATE ROLE course_analyst; GRANT SELECT ON sales, monthly_revenue TO course_analyst; SET ROLE course_analyst;` (after `SET ROLE`, "permissions checking … is carried out as though the named role were the one that had logged in originally"[^setrole]). `sales` → 529; `orders` → `permission denied for table orders` (the notebook also asks `has_table_privilege`: `sales` true, `orders` false[^privilege]). The view still works because "access to the underlying base relations referenced in the view is determined by the permissions of the view owner".[^createview] This is how companies hand out data: agreed views, read-only (notebook diagram *Analysts get views, not tables*). (The notebook runs it inside `BEGIN … ROLLBACK`: `permission denied` aborts the transaction, as in Part 1, and `ROLLBACK` removes the role and ends `SET ROLE`. Roles belong to the whole server, so don't leave test roles behind.)

---

## Part 3 — The one idea to leave the room with

(Notebook diagram *What protects the number*.)

| where | what protects the number |
|---|---|
| changing data | a transaction: all or nothing; check before `COMMIT` |
| a report of several queries | one `REPEATABLE READ` transaction |
| defining a number | a view, written once; views on views: raw → clean → report |
| a stored result (materialized view) | know **as of when** it was refreshed |

> **A number is only as good as the way it got there. Change data in transactions, define numbers once in views, and ask of every stored result: as of when?**

**Next, Lecture 11:** the data leaves the shop's database: why analysis runs on a copy (OLTP vs OLAP), a warehouse, a lake and a lakehouse, the cloud, and data tests. It starts from the question this lecture ends with: *as of when?*

---

## Open questions / TODO

- **Not covered:** isolation levels other than Read Committed / Repeatable Read, the lost update (`SELECT … FOR UPDATE`), deadlocks, savepoints, `SECURITY` options on views.
- **Moved to Lecture 11 (2026-12-12):** the data platform parts (OLTP vs OLAP, warehouse, lake and lakehouse, cloud, modern data stack and data tests) were Parts 3–8 of this lecture until they were taught separately.

---

[^tx]: PostgreSQL documentation, 3.4 Transactions: "The essential point of a transaction is that it bundles multiple steps into a single, all-or-nothing operation."; "The updates made so far by an open transaction are invisible to other transactions until the transaction completes"; "PostgreSQL actually treats every SQL statement as being executed within a transaction."; "each individual statement has an implicit BEGIN and (if successful) COMMIT wrapped around it"; "once a transaction is completed and acknowledged by the database system, it has indeed been permanently recorded and won't be lost even if a crash ensues shortly thereafter". https://www.postgresql.org/docs/current/tutorial-transactions.html
[^iso]: PostgreSQL documentation, 13.2 Transaction Isolation: "Read Committed is the default isolation level in PostgreSQL."; a query "sees only data committed before the query began"; "The Repeatable Read isolation level only sees data committed before the transaction began"; "any concurrent execution of a set of Serializable transactions is guaranteed to produce the same effect as running them one at a time in some order"; "In PostgreSQL, you can request any of the four standard transaction isolation levels, but internally only three distinct isolation levels are implemented, i.e., PostgreSQL's Read Uncommitted mode behaves like Read Committed." https://www.postgresql.org/docs/current/transaction-iso.html
[^psycopg]: psycopg 3 documentation, Transactions management: "by default, any database operation will start a new transaction"; "changes made by any cursor of the connection will not be visible until Connection.commit() is called"; "If the connection is closed with a transaction open, no COMMIT command is sent to the server"; "if you use the connection context, Psycopg will commit the connection at the end of the block (or roll it back if the block is exited with an exception)"; "the session will remain idle in transaction" ("locks are held by the session, tables bloat"). https://www.psycopg.org/psycopg3/docs/basic/transactions.html
[^tosql]: pandas documentation, DataFrame.to_sql, parameter con: "ADBC connection, sqlalchemy.engine.(Engine or Connection) or sqlite3.Connection"; "If passing a sqlalchemy.engine.Connection which is already in a transaction, the transaction will not be committed." https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_sql.html
[^sqlalchemy]: SQLAlchemy 2.0 tutorial, Working with Transactions and the DBAPI: "when the connection is released, a ROLLBACK is emitted to end the transaction. The transaction is not committed automatically"; engine.begin() encloses everything "inside of a transaction with either a COMMIT at the end if the block was successful, or a ROLLBACK if an exception was raised." https://docs.sqlalchemy.org/en/20/tutorial/dbapi_transactions.html
[^dbeaver]: DBeaver documentation, Auto and Manual Commit Modes: "In Manual commit mode, data-changing statements remain in an open transaction."; "In Auto-commit mode, each statement is committed immediately after execution."; "Production connections use Manual commit; Development and Test connections use Auto-commit." https://dbeaver.com/docs/dbeaver/Auto-and-Manual-Commit-Modes/
[^acid]: Wikipedia, ACID (page as of 24 October 2026): "In computer science, ACID (atomicity, consistency, isolation, durability) is a set of properties of database transactions intended to guarantee data validity despite errors, power failures, and other mishaps."; "In 1983, Andreas Reuter and Theo Härder coined the acronym ACID"; "Atomicity guarantees that each transaction is treated as a single "unit", which either succeeds completely or fails completely."; "Consistency ensures that a transaction can only bring the database from one consistent state to another, preserving database invariants" (any data written must be valid according to all defined rules, including constraints, cascades and triggers); "Isolation ensures that concurrent execution of transactions leaves the database in the same state that would have been obtained if the transactions were executed sequentially."; "Durability guarantees that once a transaction has been committed, it will remain committed even in the case of a system failure (e.g., power outage or crash)." https://en.wikipedia.org/wiki/ACID
[^wal]: PostgreSQL documentation, 28.3 Write-Ahead Logging (WAL): "Write-Ahead Logging (WAL) is a standard method for ensuring data integrity."; "WAL's central concept is that changes to data files (where tables and indexes reside) must be written only after those changes have been logged, that is, after WAL records describing the changes have been flushed to permanent storage." https://www.postgresql.org/docs/current/wal-intro.html
[^createview]: PostgreSQL documentation, CREATE VIEW: "CREATE VIEW defines a view of a query. The view is not physically materialized."; "Though * was used to create the view, columns added later to the table will not be part of the view."; "By default, access to the underlying base relations referenced in the view is determined by the permissions of the view owner." https://www.postgresql.org/docs/current/sql-createview.html
[^viewusage]: PostgreSQL documentation, 35.65 view_table_usage: "The view view_table_usage identifies all tables that are used in the query expression of a view (the SELECT statement that defines the view)"; 35.63 view_column_usage: "The view view_column_usage identifies all columns that are used in the query expression of a view (the SELECT statement that defines the view)"; "A column is only included if the table that contains the column is owned by a currently enabled role." https://www.postgresql.org/docs/current/infoschema-view-table-usage.html, https://www.postgresql.org/docs/current/infoschema-view-column-usage.html
[^dropview]: PostgreSQL documentation, DROP VIEW: CASCADE "Automatically drop objects that depend on the view (such as other views), and in turn all objects that depend on those objects"; RESTRICT "Refuse to drop the view if any objects depend on it. This is the default." https://www.postgresql.org/docs/current/sql-dropview.html
[^matview]: PostgreSQL documentation, 39.3 Materialized Views: "Materialized views in PostgreSQL use the rule system like views do, but persist the results in a table-like form."; "the data is not always current". https://www.postgresql.org/docs/current/rules-materializedviews.html
[^setrole]: PostgreSQL documentation, SET ROLE: "This command sets the current user identifier of the current SQL session to be role_name."; "After SET ROLE, permissions checking for SQL commands is carried out as though the named role were the one that had logged in originally." https://www.postgresql.org/docs/current/sql-set-role.html
[^privilege]: PostgreSQL documentation, 9.28.2 Access Privilege Inquiry Functions, has_table_privilege: "Does user have privilege for table?"; "the user argument can be omitted entirely, in which case the current_user is assumed." https://www.postgresql.org/docs/current/functions-info.html
