# Lecture 11, Part 2 in detail: the data warehouse (ELT)

*A reading companion to Part 2 of `lecture-11-notebook.py` and `steps/01-warehouse.sql`. Every number below comes from a real run (PostgreSQL 18, DuckDB 2.0.1); sources are at the end.*

**In one sentence:** analysis runs on a **copy** of the shop's data, kept in a system built for reading; the copy is built in layers (raw → staging → marts), and it is only as fresh as its last load.

---

## Why a copy at all?

Part 1 showed two kinds of work on data:

| | the shop (OLTP) | the analyst (OLAP) |
|---|---|---|
| what it does | many small writes: one order, one stock update | few huge reads: every order, grouped |
| what it touches | a few whole rows | every row, but only a few columns |
| table design | normalized (Lecture 2) | star schema (Lecture 4) |
| storage that suits it | row storage | column storage (Lecture 8) |

Locks are **not** the reason to separate them: in PostgreSQL "reading never blocks writing and writing never blocks reading",[^mvcc] and a report that must not change under you is one `REPEATABLE READ` transaction (Lecture 10, 1.3). Companies copy the data for other reasons:

1. **Load.** A report that reads every order takes CPU and disk away from the checkout.
2. **Many sources.** Analysis joins the shop with MongoDB (Lecture 9), files and APIs; no single source database holds them all.
3. **History.** The shop overwrites a status or a stock level; a copy can keep what the number used to be.
4. **Shape.** Analysis wants a star schema (Lecture 4) in column storage (Lecture 8).
5. **Access.** Analysts don't get into the production database.

So the data is **copied** into a separate system built for reading: a **data warehouse**, "a system used for reporting and data analysis" and "a core component of business intelligence".[^dw] Snowflake, BigQuery, Redshift and Databricks are well-known cloud warehouses; in this lecture **DuckDB plays the warehouse**, in one file, `files/warehouse.duckdb`.

*Recent:* platforms now sell a PostgreSQL next to the analytics side that keeps the two in step without a pipeline you write ("zero-ETL"). Snowflake Postgres's data mirroring flushes changes "every ~15 seconds" into tables on the Snowflake side: still a copy, made automatically.[^sfpg] Databricks announced Lakebase LTAP in June 2026 ("coming soon"), with both sides "on a single copy of data in the lake".[^ltap] The analyst's questions in this part (which data, **as of when**) stay the same.

## Words for this part

| word | meaning |
|---|---|
| **source** | the system the data comes from (here: the shop's PostgreSQL, `lecture11`) |
| **warehouse** | the separate database for analysis that holds the copy |
| **ETL** | extract, transform, load: clean the data first, then load the result |
| **ELT** | extract, load, transform: load the data as it is, then transform it **inside** the warehouse, with SQL |
| **raw** | the layer that holds the tables exactly as loaded, plus when they were loaded |
| **staging** | one cleaned view per source table: renamed columns, right types; no joins, no business rules |
| **marts** | the joins and business rules ("completed only"), and what dashboards read |
| **`loaded_at`** | the time a row was copied; the copy is "as of" this moment |
| **full / incremental load** | copy everything again / copy only what is new since the last load |
| **upsert / `MERGE`** | update the row if the table already has it, insert it if not; `MERGE` is the SQL statement that does it |
| **change data capture (CDC)** | loading by tracking what changed in the source (inserts, updates, deletes), not only new rows |

## ETL or ELT?

ETL is "a three-phase computing process where data are extracted from an input source, transformed (including cleaning), and loaded into an output data container".[^etl] ELT swaps the last two steps: "an alternative to extract, transform, load (ETL)"[^elt]. The data is loaded as it is and transformed inside the warehouse.

For an analyst, ELT has a big advantage: the transformations are **SQL views you can read**, and the raw data is still there when a definition changes. That is exactly what Lecture 10's Part 2 did inside PostgreSQL (`orders` → `sales` → `monthly_revenue`, Lecture 10's 2.3); Part 2 does it again inside the warehouse. (Notebook diagram *ETL or ELT, then raw → staging → marts*.)

---

## The demo, step by step

The numbers 2.1–2.3 are the notebook's subsections.

Run it in the notebook (Part 2) or in the DuckDB command line from the `lecture_11/` folder: `duckdb`, then `.read steps/01-warehouse.sql`. The whole of Part 2 in one script, including the return in the shop and the three loads (2.3), is `warehouse-demo.sql`: `duckdb`, then `.read warehouse-demo.sql`. You can run it again; it undoes its changes to the shop at the end.

### 2.1 Load: copy the tables as they are

#### Two databases: the source and the warehouse

```sql
INSTALL postgres;
LOAD postgres;
ATTACH 'postgresql://postgres:postgres@localhost:5432/lecture11'
    AS shop (TYPE postgres, READ_ONLY);          -- the shop's live database
ATTACH 'files/warehouse.duckdb' AS warehouse;   -- created if it doesn't exist
```

- `ATTACH` (Lecture 8) makes another database usable from DuckDB as `name.table`: `shop.orders` is the shop's live table, `warehouse.…` is our file.
- **`READ_ONLY`**: the warehouse job only reads the source. A copy job that could write to the shop's database is a risk nobody needs.
- In the step file the connection string comes from `LECTURE11_DSN` if it is set (`getenv`), so it matches `setup.sh`.

#### E + L: copy the tables as they are

```sql
CREATE SCHEMA warehouse.raw;
CREATE TABLE warehouse.raw.orders      AS SELECT *, now() AS loaded_at FROM shop.orders;
CREATE TABLE warehouse.raw.order_items AS SELECT *, now() AS loaded_at FROM shop.order_items;
CREATE TABLE warehouse.raw.products    AS SELECT *, now() AS loaded_at FROM shop.products;
CREATE TABLE warehouse.raw.customers   AS SELECT *, now() AS loaded_at FROM shop.customers;
```

Check what arrived:

```sql
SELECT table_name, estimated_size AS rows
FROM duckdb_tables()
WHERE database_name = 'warehouse' AND schema_name = 'raw'
ORDER BY table_name;
```

| table_name | rows |
|---|---|
| customers | 30 |
| order_items | 965 |
| orders | 600 |
| products | 37 |

What to notice:

- **`SELECT *`, no `WHERE`, no joins.** The raw layer is a faithful copy: returned and cancelled orders included. Deciding what "a sale" is happens later, in one place.
- **`loaded_at`** is added to every row. Without it, nobody can say how old the numbers are.
- The row counts match the source (600 orders, 965 lines): the first check after any load.

### 2.2 Transform: raw → staging → marts

**Staging**: one cleaned view per source table. It renames the columns to one style and picks the ones needed; **no joins, no `WHERE`, no business rules**. dbt's guide: staging models do "Renaming" and "Type casting", "joins are almost always a bad idea here", and they "should have a 1-to-1 relationship to our source tables".[^stg]

```sql
CREATE SCHEMA warehouse.staging;
CREATE VIEW warehouse.staging.stg_orders AS
SELECT orderID AS order_id, customerID AS customer_id, orderDate AS order_date,
       channel, status, orderTotal AS order_total
FROM warehouse.raw.orders;
CREATE VIEW warehouse.staging.stg_order_items AS
SELECT orderID AS order_id, productID AS product_id, quantity, lineTotal AS line_total
FROM warehouse.raw.order_items;
CREATE VIEW warehouse.staging.stg_products AS
SELECT productID AS product_id, productName AS product_name, category
FROM warehouse.raw.products;
CREATE VIEW warehouse.staging.stg_customers AS
SELECT customerID AS customer_id, city
FROM warehouse.raw.customers;
```

**Marts**: the joins and the business rules, and what a dashboard reads. `fct_sales` is a fact table (Lecture 4): one row per sold line. "Completed only", the definition of a sale, is written **once**, here; `revenue_by_category` is built on it. (dbt: marts "represent a specific entity or concept at its unique grain".[^marts])

```sql
CREATE SCHEMA warehouse.marts;
CREATE VIEW warehouse.marts.fct_sales AS
SELECT o.order_id, o.order_date, o.channel, c.city, p.category, p.product_name, i.quantity, i.line_total
FROM warehouse.staging.stg_orders o
JOIN warehouse.staging.stg_order_items i USING (order_id)
JOIN warehouse.staging.stg_products    p USING (product_id)
JOIN warehouse.staging.stg_customers   c USING (customer_id)
WHERE o.status = 'completed';
CREATE VIEW warehouse.marts.revenue_by_category AS
SELECT category, count(DISTINCT order_id) AS orders, sum(line_total) AS revenue
FROM warehouse.marts.fct_sales
GROUP BY category;

SELECT * FROM warehouse.marts.revenue_by_category ORDER BY revenue DESC LIMIT 5;
```

| category | orders | revenue |
|---|---|---|
| Laptops | 46 | 53,412.00 |
| Phones | 38 | 25,991.90 |
| Audio | 70 | 19,038.90 |
| Tablets | 25 | 11,753.30 |
| Monitors | 32 | 11,718.20 |

One order, followed through the layers (notebook diagram *raw → staging → marts, with real rows*): `raw.orders` has order 1001, completed, 211.65 → `staging.stg_orders` has the same row under new names (`order_id`, `order_total`) → `marts.fct_sales` has its line, joined: Audio, Gyumri, 211.65 → `marts.revenue_by_category` adds it into Audio's 19,038.90. The names change, then the shape; the money doesn't.

Why layers?

- **One definition.** "Completed orders only" is written once, in the marts layer (`fct_sales`). Every mart built on it agrees (Lecture 10's lesson, at warehouse scale).
- **Staging stays boring on purpose.** It keeps every row, so a second mart with another rule (returns per month, say) starts from the same clean tables.
- **Traceable.** A strange number in a mart can be followed back to staging, then to raw, then to the source.
- **Cheap to change.** A new definition is a new view over the same raw data; nothing has to be loaded again.

### 2.3 As of when? A copy is as fresh as its last load

#### Check: does the copy add up?

```sql
SELECT (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
       (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
       (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at;
```

Both say **157,078.41**: the copy is complete. **A total you already know is the cheapest test there is**: after every move of data, compare a row count and a sum with the source (Lecture 8's "matching totals"; Part 5 turns it into a data test).

#### The problem: the shop changes, the copy doesn't

The warehouse is a copy **as of `loaded_at`**. In the notebook a colleague records a return in the shop: order 1542, a laptop, 1,870.00 (`warehouse-demo.sql` does the same through a second, writable `ATTACH`):

```sql
UPDATE orders SET status = 'returned' WHERE orderID = 1542;      -- in the shop (PostgreSQL)
```

#### Update 1: new rows only (incremental load)

The next load is **incremental**: it copies only the orders whose id the warehouse doesn't have yet. Fast, and common:

```sql
INSERT INTO warehouse.raw.orders
SELECT *, now() FROM shop.orders WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.orders);
INSERT INTO warehouse.raw.order_items
SELECT *, now() FROM shop.order_items WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.order_items);
```

#### Update 2: full load (copy everything again)

A **full reload** of the orders, in one transaction so no one ever reads an empty table:

```sql
BEGIN;
DELETE FROM warehouse.raw.orders;
INSERT INTO warehouse.raw.orders SELECT *, now() FROM shop.orders;
COMMIT;
```

#### Update 3: changed rows only (`MERGE`)

The full load copied 600 orders to fix one. To copy only what changed, the shop must record **when** a row changed, in a column `updated_at`. (A real shop has it from the start and sets it on every change; the demo adds it and removes it afterwards.) Then the return turns out to be a mistake:

```sql
ALTER TABLE orders ADD COLUMN updated_at TIMESTAMPTZ;            -- in the shop (PostgreSQL)
UPDATE orders SET status = 'completed', updated_at = now() WHERE orderID = 1542;
```

and the warehouse loads with **`MERGE`**, an upsert (INSERT + UPDATE):[^merge]

```sql
MERGE INTO warehouse.raw.orders AS w
USING (SELECT * EXCLUDE (updated_at), now() AS loaded_at
       FROM shop.orders
       WHERE updated_at > (SELECT max(loaded_at) FROM warehouse.raw.orders)) AS s   -- changed since the last load
ON w.orderID = s.orderID
WHEN MATCHED     THEN UPDATE      -- we have this order: overwrite it
WHEN NOT MATCHED THEN INSERT      -- a new order: add it
RETURNING merge_action, orderID, status, orderTotal, loaded_at;
```

It returns one row: `UPDATE`, order 1542. (`now()` becomes the row's new `loaded_at`; `EXCLUDE` leaves `updated_at` out, because the raw table doesn't have it. `CALL postgres_clear_cache()` first, so that DuckDB notices the shop's new column.)

#### The three updates compared

| moment | shop revenue | warehouse revenue |
|---|---|---|
| after the load | 157,078.41 | 157,078.41 |
| order 1542 returned in the shop | **155,208.41** | **157,078.41** |
| after the incremental load | 155,208.41 | **157,078.41**: 0 rows copied, `loaded_at` unchanged |
| after a full reload | 155,208.41 | 155,208.41: 600 rows copied |
| the return is cancelled | **157,078.41** | **155,208.41** |
| after the `MERGE` | 157,078.41 | 157,078.41: **1 row** copied |

After the full reload the mart follows: Laptops 46 → 45 orders, 53,412.00 → 51,542.00. After the `MERGE` it is back at 46 and 53,412.00, so the rest of the lecture stays at 157,078.41.

Between loads the two disagree, **with no error anywhere**. Worse, the incremental load *ran* and still missed the return: it looks for **new ids**, and 1542 isn't new, it **changed**. That is why real pipelines load what *changed since* the last load, as the `MERGE` does, or use **change data capture**, "a set of software design patterns used to determine and track the data that has changed";[^cdc] a small table can simply be reloaded in full. `MERGE` has two limits: it trusts the shop to set `updated_at` on every change, and it never sees a **deleted** order, because a row that is gone has no `updated_at`. For the analyst the symptom is **revenue that is too high, with no error**, until a load that catches the change.

This is the materialized view's question (Lecture 10, 2.6) again: a stored result is fast, but **as of when?** It is not a rare problem. A vendor survey (Dimensional Research for Fivetran, cited in the Lakehouse paper) found that "86% of analysts use out-of-date data".[^lakehouse] (Notebook diagram *A copy is as fresh as its last load*.)

---

## What this means for you as an analyst

- **Read from marts (or staging), not raw.** Raw has every status, every test order, every typo. The definitions live in the layers above it.
- **Show the load time next to the number.** "Revenue 157,078.41, data as of 10 Dec 22:51" can be trusted; "Revenue 157,078.41" can't.
- **Reconcile after every load.** Row count and one sum, warehouse vs source. If they differ, the load (or the definition) is wrong, not the business.
- **"The dashboard and the shop disagree"** is usually not a bug: the warehouse simply hasn't loaded yet. Check `loaded_at` before you check the SQL.
- **Ask how the load works.** "New rows only" means returns, cancellations and corrections arrive late or never; "changed since" or CDC catches them; a full reload catches everything, at its own time.
- **A new definition = a new view**, not a new copy. Ask for (or write) a staging/mart view rather than exporting raw tables to Excel.

## Common traps

| trap | what happens | what helps |
|---|---|---|
| reading `raw.orders` or `stg_orders` for revenue | returned and cancelled orders are counted (all orders: 177,770.91 vs completed 157,078.41, see Lecture 10's 2.1) | read a mart (`marts.fct_sales`) |
| a load that ran twice (append) | every order counted twice, no error | a key check (`count(*) = count(DISTINCT orderID)`, Part 5) or loading in one transaction |
| an incremental load that misses changes | order 1542, returned after it was copied, still counts as completed: `NOT IN` only sees *new* ids (157,078.41 instead of 155,208.41) | a full reload now and then, a `MERGE` on `updated_at`, or CDC |
| no `loaded_at` | nobody can tell how old the numbers are | add it to every raw row |

## Check yourself

1. Why does the raw layer use `SELECT *` without a `WHERE`?
   *So the copy is faithful. "Which orders count as sales" is a definition; it belongs in one view (the mart `fct_sales`), where it can be read and changed.*
2. The shop says 155,208.41, the dashboard says 157,078.41, and the load ran an hour ago. What happened?
   *Something changed in the shop (here a return) that the load didn't pick up: an incremental load by new ids never sees a change to an old order. Check `loaded_at` and how the load works.*
3. Why is the warehouse attached `READ_ONLY`?
   *The load only reads the source; it must never be able to change the shop's data.*
4. What is the difference between ETL and ELT, in one line?
   *ETL cleans before loading; ELT loads as-is and cleans inside the warehouse with SQL.*
5. Which number proves the copy is complete?
   *The completed revenue, 157,078.41, the same in the warehouse as in the source (and the same row counts).*
6. Why doesn't `stg_orders` filter to completed orders?
   *Staging only cleans (names, types), one view per source table. The rule "completed only" is a business definition; it lives in the mart, so other marts can apply other rules to the same clean rows.*

---

## Sources

[^dw]: Wikipedia, Data warehouse: a data warehouse "is a system used for reporting and data analysis and is a core component of business intelligence." https://en.wikipedia.org/wiki/Data_warehouse
[^etl]: Wikipedia, Extract, transform, load: "Extract, transform, load (ETL) is a three-phase computing process where data are extracted from an input source, transformed (including cleaning), and loaded into an output data container." https://en.wikipedia.org/wiki/Extract,_transform,_load
[^elt]: Wikipedia, Extract, load, transform: "Extract, load, transform (ELT) is an alternative to extract, transform, load (ETL) used with data lake implementations." https://en.wikipedia.org/wiki/Extract,_load,_transform
[^lakehouse]: M. Armbrust, A. Ghodsi, R. Xin, M. Zaharia, *Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics*, CIDR 2021: "According to a survey by Dimensional Research and Fivetran, 86% of analysts use out-of-date data". https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf
[^mvcc]: PostgreSQL documentation, 13.1 Introduction (Concurrency Control): "reading never blocks writing and writing never blocks reading." https://www.postgresql.org/docs/current/mvcc-intro.html
[^sfpg]: ClickHouse, *Databricks Lakebase vs Snowflake Postgres* (7 Dec 2026): Data Mirroring "runs the snowflake_cdc and pg_lake worker directly on the Postgres VM, flushing batches every ~15 seconds into Iceberg $changes tables". https://clickhouse.com/resources/engineering/databricks-lakebase-vs-snowflake-postgres
[^ltap]: Databricks press release, 16 June 2026: LTAP unifies OLTP and OLAP "on a single copy of data in the lake"; "LTAP is coming soon as a part of Lakebase." https://www.databricks.com/company/newsroom/press-releases/databricks-launches-ltap-first-lake-transactionalanalytical
[^stg]: dbt docs, How we structure our dbt projects: Staging: "Renaming", "Type casting"; "joins are almost always a bad idea here"; "our staging models should have a 1-to-1 relationship to our source tables." https://docs.getdbt.com/best-practices/how-we-structure/2-staging
[^marts]: dbt docs, How we structure our dbt projects: Marts: "all our marts are meant to represent a specific entity or concept at its unique grain". https://docs.getdbt.com/best-practices/how-we-structure/4-marts
[^merge]: DuckDB documentation, MERGE INTO Statement: "a very useful alternative for upserting use cases (INSERT + UPDATE) when the destination table does not have a primary key constraint." https://duckdb.org/docs/current/sql/statements/merge_into
[^cdc]: Wikipedia, Change data capture: "change data capture (CDC) is a set of software design patterns used to determine and track the data that has changed". https://en.wikipedia.org/wiki/Change_data_capture
