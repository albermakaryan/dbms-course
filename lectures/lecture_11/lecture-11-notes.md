# Lecture 11 — From one database to a data platform: Class Notes

*Scope: the architecture around the shop's database, from an analyst's side: OLTP vs OLAP, the data warehouse and ELT, the data lake and the lakehouse, what the cloud charges for, the modern data stack and data tests. It builds on Lecture 10 (transactions and views). Engine internals are left out on purpose. Every Demo number below comes from a real run: PostgreSQL 18 and DuckDB 2.0.1 with its `postgres` and `ducklake` extensions.*

**One sentence to carry through the lecture** (the same as Lecture 10's):

> **A number is only as good as the way it got there.**

**The story:** Lecture 10 made the shop's numbers trustworthy inside the database. Now the data leaves it: why analysis runs on a copy (Part 1), a warehouse (Part 2), a lake and a lakehouse (Part 3), the cloud (Part 4), the tools in between (Part 5), and which of the three to use when (Part 6).

---

## Part 0 — Setup

- **PostgreSQL:** `./setup.sh` (or `psql postgres` → `\i steps/00-setup.sql` from `lecture_11/`) drops and recreates **`lecture11`**: the same shop as Lecture 10 (600 orders, 965 lines, completed revenue **157,078.41**). The connection string is `LECTURE11_DSN` (default `postgresql://postgres:postgres@localhost:5432/lecture11`).
- **DuckDB** writes everything to `files/` (not in git): `warehouse.duckdb`, `lake/`, `lakehouse/` + `lakehouse.ducklake`. The `postgres` and `ducklake` extensions download once (needs internet).
- **The notebook** `lecture-11-notebook.py` runs `setup.sh` and empties `files/` at its start, then runs every demo as plain SQL cells (a few DuckDB cells hold a short script). Each cell's first line says where it runs: **DuckDB**, or **PostgreSQL (colleague)**, someone else's psql window, used once (2.3) when the shop changes after the load. The statement that fails on purpose (the broken lakehouse reload in 3.3) is a Python cell: `show_error(connection, SQL)` runs the SQL and shows the error in a red box, so the notebook runs to the end. The description above each cell says what it does; the answer comes after the demo.
- **Step files:** `steps/01–04` are DuckDB (`duckdb`, then `.read steps/01-warehouse.sql`). The whole of Part 2 is also one standalone script, `warehouse-demo.sql`. The full reference for Parts 2 and 3: `part-2-warehouse.md`, `part-3-lake-lakehouse.md`.

---

## Part 1 — OLTP vs OLAP

Two kinds of work on data (notebook diagram *OLTP vs OLAP*):

- **OLTP**: "a type of database system used in transaction-oriented applications".[^oltp] The shop's database: clerks and the website, many small writes, one order at a time, normalized tables (Lecture 2), stored by rows.
- **OLAP**: "an approach to quickly answer multi-dimensional analytical (MDA) queries".[^olap] The analyst: few, huge reads (all orders, grouped), star schema (Lecture 4), column storage (Lecture 8).

Why not let the analyst query the shop's database? **Not because of locks**: in PostgreSQL "reading never blocks writing and writing never blocks reading",[^mvcc] and a report that must not change under you is one `REPEATABLE READ` transaction (Lecture 10, 1.3). A sharp student will say exactly this. The reasons companies **copy** the data into a system built for reading are others:

1. **Load**: heavy reports take CPU and disk away from the checkout.
2. **Many sources**: analysis joins the shop with MongoDB (Lecture 9), files and APIs.
3. **History**: the shop overwrites a status or a stock level; a copy can keep what the number used to be.
4. **Shape**: analysis wants a star schema (Lecture 4) in column storage (Lecture 8).
5. **Access**: analysts don't get into the production database.

**The words of a data platform** (a table in the notebook at the end of Part 1; the rest of the lecture walks through them):

| Term | What it is | In this lecture |
|---|---|---|
| **OLTP** (online transaction processing) | Many small reads and writes, one row at a time, as the business happens[^oltp] | the shop's PostgreSQL (Lecture 10) |
| **OLAP** (online analytical processing) | Few large reads over many rows: totals, trends, comparisons[^olap] | the analyst's reports and dashboards |
| **Source system** | Where data is created; the business runs on it | the shop's database, MongoDB (Lecture 9) |
| **ETL** (extract, transform, load) | Clean and reshape the data first, then load it into the target[^etl] | the older order (diagram in Part 2) |
| **ELT** (extract, load, transform) | Load the data as it is, then transform it inside the warehouse with SQL[^elt] | Part 2 |
| **Data warehouse** | A database for reporting and analysis, filled with copies from the sources[^dw] | a DuckDB file (Part 2); Snowflake, BigQuery, Redshift |
| **Data mart** | The part of a warehouse made for one team or subject[^datamart] | `marts.revenue_by_category` (2.2) |
| **Data lake** | Files in their raw format (often Parquet) in cheap storage: no catalog, no transactions[^lake] | Parquet folders (3.1) |
| **Lakehouse** | A lake's files plus a catalog: tables, transactions, versions[^lakehouse] | DuckLake (3.3); Apache Iceberg, Delta Lake |
| **Zero-ETL** | A vendor's copy that keeps itself in step, with no pipeline to write[^sfpg] | Snowflake Postgres (below) |

The "What it is" column paraphrases the cited definitions in plain words; the OLTP/OLAP access patterns follow the course summary above.

That copy is what the rest of the lecture is about. (The table in the diagram is a course summary.)

*Recent ("zero-ETL"):* platforms now sell a PostgreSQL next to the analytics side and keep the two in step for you. Snowflake Postgres's data mirroring flushes changes "every ~15 seconds" to the Snowflake side, still a copy, made automatically;[^sfpg] Databricks announced Lakebase LTAP (June 2026, "coming soon") with both sides "on a single copy of data in the lake".[^ltap] One sentence in class is enough: it explains the job ads, and "as of when?" still applies.

The picture to keep (notebook diagram *One row, or one column of every row*): the shop touches **a few whole rows** (insert order 1601, look up order 1515); the analyst touches **every row but only a few columns** (date, status, total for revenue by month). Row storage suits the first, column storage (Lecture 8) the second.

**Where the copy lives: warehouse, lake, lakehouse** (teach this before any demo from the notebook diagram *Warehouse → lake → lakehouse*; the text and a comparison table are in a collapsed block under it). The Lakehouse paper tells it as three generations:[^lakehouse]

1. **Data warehouse.** "The history of data warehousing started with helping business leaders get analytical insights by collecting data from operational databases into centralized warehouses", written "with schema-on-write". SQL, tables, transactions; the data must be loaded first. Limits the paper names: compute and storage coupled "into an on-premises appliance", and "more and more datasets were completely unstructured, e.g., video, audio, and text documents, which data warehouses could not store and query at all". Examples: Snowflake, BigQuery, Redshift; here a DuckDB file (Part 2).
2. **Data lake** ("A decade ago", i.e. the 2010s): "low-cost storage systems with a file API that hold data in generic and usually open file formats, such as Apache Parquet and ORC"; "a schema-on-read architecture that enabled the agility of storing any data at low cost", but it "punted the problem of data quality and governance downstream". No transactions; a badly kept lake is a "data swamp".[^lake] In practice a lake usually feeds a warehouse: "This two-tier data lake + warehouse architecture is now dominant in the industry". Here `files/lake/` (Part 3).
3. **Lakehouse**: open files plus a catalog (table format) that gives back tables, transactions and versions: Apache Iceberg,[^iceberg] Delta Lake,[^delta] here DuckLake.[^ducklake]

For an analyst the SQL is nearly the same in all three; the difference is what can go wrong with the data, which is what the Part 2 and 5 demos show.

---

## Part 2 — The data warehouse (ELT)

*The full reference, with every step's SQL, output and traps: [`part-2-warehouse.md`](part-2-warehouse.md). This section is the summary.*

**Before the demo, the concepts** (the notebook opens Part 2 with the diagrams *Many sources → a pipeline → one warehouse → everyone reads* and *ETL or ELT*; this text is in a collapsed block under them):

- **What it is.** A data warehouse "is a system used for reporting and data analysis and is a core component of business intelligence".[^dw] It holds copies from several sources, filled by a scheduled pipeline, reshaped for reading (star schema, Lecture 4; column storage, Lecture 8). Here DuckDB plays the warehouse (Snowflake, BigQuery, Redshift, Databricks at company scale).
- **How data gets in.** ETL transforms the data before loading it[^etl]; ELT loads it as it is and transforms it inside the warehouse, with SQL.[^elt] With ELT the raw copy stays, so a wrong rule is fixed by changing a view, not by loading again.
- **How it is organised.** Three layers: raw (as loaded, plus `loaded_at`) → staging (one cleaned view per table)[^stg] → marts (joins and business rules, what dashboards read).[^marts] Lecture 10's chain of views (its 2.3) with industry names.
- **The demo plan.** 2.1 E + L, 2.2 T, 2.3 the shop changes after the load.

### 2.1 Load: copy the tables as they are

`ATTACH` the shop read-only, copy four tables into schema `raw` with a `loaded_at` column. The row counts match the source. 

**What wraps what** (notebook diagram *database → schema → table*, shown right after the copy): `warehouse.raw.orders` = database `warehouse` → schema `raw` → table `orders`. Note that the order is not "warehouse → database → schema → table": here the warehouse **is** a database, an ordinary DuckDB file we named `warehouse`. DuckDB: "The fully qualified name of catalog objects contains the catalog, the schema, and the name of the object"; the default schema is `main`.[^duckattach] PostgreSQL: "A PostgreSQL database cluster contains one or more named databases."; "A database contains one or more named schemas, which in turn contain tables."[^pgschemas] So `shop.orders` is short for `shop.public.orders` (checked with `duckdb_tables()`). Snowflake: "Each database consists of one or more schemas, which are logical groupings of database objects, such as tables and views."[^sfdb] BigQuery uses project → dataset → table: "A dataset is contained within a specific project."; "A table or view must belong to a dataset."[^bqds] Careful with Snowflake's word "warehouse": a virtual warehouse is compute, not a container (Part 4).[^snowflake]

**Schema, two meanings** (a table in the notebook under the paragraph about the diagram; also in the glossary). (1) The design of a database, as in Lecture 2's schema slide and Lecture 4's star schema: "The database schema is the structure of a database".[^dbschema] (2) A named folder inside one database, the meaning in `warehouse.raw.orders`: "Schemas are analogous to directories at the operating system level, except that schemas cannot be nested"; PostgreSQL lists reasons such as "To organize database objects into logical groups to make them more manageable", and tables created without a schema "are automatically put into a schema named “public”".[^pgschemas] That default is why Lectures 2–9 never wrote a schema name. Say the two meanings out loud in class: students know only the first.

**Catalog** (the notebook defines it after the "what arrived?" query, with a three-row table; also in the glossary and the Part 1 terms table). A catalog is data about the data: "A database catalog of a database instance consists of metadata in which definitions of database objects" are stored.[^dbcatalog] The word appears three times in the lecture, always with this meaning:

- **Every database has one.** `duckdb_tables()` reads DuckDB's; PostgreSQL calls its own the *system catalogs* (`pg_class` holds "tables, indexes, sequences, views"), and the `information_schema` views (Lecture 10, 2.4) show the same kind of information.[^pgcatalog]
- **In DuckDB's names** an attached database is itself called a catalog: the fully qualified name "contains the catalog, the schema, and the name of the object".[^duckattach]
- **In a lakehouse** the catalog is a small database that holds the metadata, while the data stays in Parquet files: DuckLake "uses SQL tables and queries to define the catalog information (metadata, statistics, etc.)" and "uses Parquet files to represent its tables".[^ducklakespec] In the demo it is the file `lakehouse.ducklake`; `snapshots()` (3.4) and `ducklake_data_file` (steps file) read it.

### 2.2 Transform: raw → staging → marts

Views on the raw copy, in dbt's convention. **Staging** = one cleaned view per source table (`stg_orders`, `stg_order_items`, `stg_products`, `stg_customers`): renamed columns, no joins, no business rules; dbt: staging models do "Renaming" and "Type casting", and "joins are almost always a bad idea here".[^stg] **Marts** = the joins and the rules: `fct_sales` (completed lines only: the definition of a sale, written once) → `revenue_by_category`.[^marts] Lecture 10's chain of views (its 2.3), inside the warehouse. The total stays **157,078.41**; Laptops 53,412.00 on top.

### 2.3 As of when? A copy is as fresh as its last load

A customer returns order 1542 (a laptop, 1,870.00) after the load: the shop says **155,208.41**, the warehouse still **157,078.41**, with no error. The next load is incremental by new ids (`NOT IN`): it copies **0 rows**, because 1542 isn't new, it changed; the warehouse stays wrong. A full reload (one transaction) fixes it: 155,208.41 on both sides, but copies 600 rows to fix one. Then the return is cancelled, and the shop now records `updated_at`: a **`MERGE`** (an upsert, "INSERT + UPDATE"[^merge]) takes only the orders changed since the last load and touches **1 row**; both sides are at 157,078.41. Its limits: the shop must set `updated_at` on every change, and deleted orders are never seen. For those, pipelines use change data capture, "a set of software design patterns used to determine and track the data that has changed".[^cdc] The materialized view's question (Lecture 10, 2.6) again. A vendor survey (Dimensional Research for Fivetran, cited in the Lakehouse paper) found "86% of analysts use out-of-date data".[^lakehouse] Show `loaded_at` next to the number.

---

## Part 3 — Data lake, then lakehouse

*The full reference, with every step's SQL, output, the `EXPLAIN ANALYZE` plan and the catalog's file list: [`part-3-lake-lakehouse.md`](part-3-lake-lakehouse.md). This section is the summary.*

**Before the demo, the concepts** (the notebook opens Part 3 with the diagram *Files anyone can read, or files with a catalog*; this text is in a collapsed block under it): a lake is files written straight into cheap storage, in their raw format ("in its natural, raw format, usually object blobs or files"[^lake]), often one folder per month so a query can skip folders; no database server, any engine reads the files; cheap and open, but the folder knows nothing about tables, loads or `COMMIT`. A lakehouse adds a catalog listing which files make up each table, version by version, so a load becomes a transaction and older versions stay readable (Iceberg, Delta Lake; here DuckLake). Demo plan: 3.1 build the lake, 3.2 a load run twice, 3.3 the same reload in a lakehouse, 3.4 back to an older version.

### 3.1 The lake: one folder per month

A data lake is "a system or repository of data stored in its natural, raw format, usually object blobs or files"[^lake]: here Parquet files in Hive-style folders (`order_month=2024-12/`: with the year, so next December gets its own folder), where "the partition key has a value that is determined by the name of the folder".[^hive] 600 orders, 157,078.41.

### 3.2 Trap: a load that ran twice

A scheduled job loses its connection after writing December's file; the scheduler sees a failure and runs it again, and the second run **appends** a file with a random name.[^append] **686 orders, 184,954.24**, no error. A folder can't tell a retry from new data. ("Poorly managed data lakes have been facetiously called data swamps."[^lake]) 

**How to avoid it.** Find it: `count(*)` 686 vs `count(DISTINCT orderID)` 600 = **86 duplicates**. Then **replace, don't append**: the job overwrites December's folder only (`OVERWRITE` on `order_month=2024-12`), so running it twice gives 600 orders, 0 duplicates, 157,078.41: an **idempotent** load. Shown on a copy, `files/lake_fixed/`. Careful: `OVERWRITE` with `PARTITION_BY` on the whole lake deletes every other month first. What remains: readers during the replace can see December half-written, and a failed replace leaves it broken.

**A transaction doesn't help on plain files.** One transaction writes December to a DuckDB table and to a Parquet file. Between `BEGIN` and `ROLLBACK` both hold 86 orders; after `ROLLBACK`, the table has 0 and **the file still 86**. A transaction protects only what the database keeps track of; `COPY … TO` hands the file to the file system. The missing piece is a list of which files count: the catalog.

### 3.3 The lakehouse: the same files, plus a catalog

The Lakehouse paper: "open direct-access data formats", data science support and "state-of-the-art performance".[^lakehouse] A table format records which files make up the table. At work: **Apache Iceberg** ("a high-performance format for huge analytic tables"[^iceberg]; Thoughtworks Radar *Adopt*, April 2026, read by AWS, Snowflake, Databricks and BigQuery[^radar]) or **Delta Lake** on Databricks.[^delta] Here: DuckLake, "a data lake with a catalog"[^ducklake] (1.0 in April 2026[^ducklake10]). **Inside the catalog** (four query cells right after the load): `lakehouse.ducklake` is a DuckDB database that DuckDB opens as `__ducklake_metadata_lakehouse`. `ducklake_table` has one row (`orders`, from snapshot 1), `ducklake_column` its 11 columns and types, `ducklake_data_file` one Parquet file with `record_count` 600 (14,222 bytes; varies by a few bytes per run), `ducklake_snapshot` versions 0 and 1. No orders are stored in the catalog itself.[^ducklakespec] After all the commits (the cell before the 3.4 diagrams) three files hold 1,215 rows, delete files remove 615 (541 + 74), and 600 are the table. A reload runs as one transaction: reloaded, not doubled. Half-way through a failed reload the loading job sees 514 orders, but **a second connection (a dashboard) sees 600 / 157,078.41 the whole time**: readers never see a half-finished load. Then `ROLLBACK`. **The lake had to re-invent `COMMIT`.**

### 3.4 Time travel: every commit is a version

Each commit is a version; `AT (TIMESTAMP => getvariable('before_mistake'))` or `AT (VERSION => 2)`[^timetravel] reads the table before a committed mistake (by time, as analysts ask, or by version number), and copying from it restores the table. Snowflake (`AT(TIMESTAMP => …)`[^sftt]) and BigQuery (`FOR SYSTEM_TIME AS OF`[^bqtt]) ask by time too. A version is a list of files: a file is part of the table from its `begin_snapshot`, and deletes go to delete files.[^ducklakefiles] (`DATA_INLINING_ROW_LIMIT 0` makes DuckLake always write Parquet; by default it keeps up to 10 rows in the catalog.[^inlining])

### 3.5 The whole shop in the lakehouse

The other three tables are loaded in one transaction (one new version, 5, for all three), then the warehouse's marts are built again on the lakehouse. Every category agrees with the warehouse; total **157,078.41**. Same SQL, different home for the data: one database file, or open Parquet files plus a catalog.

---

## Part 4 — The cloud: you pay for what a query reads

Cloud warehouses keep data in cheap storage and rent computers to run queries, separately: "Snowflake separates storage and compute"; "A virtual warehouse is a cluster of compute resources in Snowflake."[^snowflake] So you pay for storage, plus for the work each query does. In BigQuery's on-demand model, "queries are billed according to the number of bytes read" and "you incur charges per TiB".[^bqcost] (Check the current price on Google's pricing page; it isn't quoted here.) Notebook diagram *Storage and compute, paid separately*.

**Demo (`06`):** a Parquet footer knows each column's size (Lecture 8). Our lake: 20,653 bytes for all 11 columns; the monthly report needs `status` and `orderTotal` only (the month is in the folder name), so **4,400 bytes = 21.3%**. On 20 kB it costs nothing. On a 10 TB table it is roughly 2 TB billed instead of 10 TB, for the same answer (scaling is an illustration). Notebook diagram *Name the columns: 21% of the bytes*.

**Trap:** "Applying a LIMIT clause to a SELECT * query does not affect the amount of data read."[^bqlimit] `SELECT * … LIMIT 10` to "just look at the data" is billed like the whole table (Google notes that clustered tables can be an exception[^bqcost]). Name the columns, and filter on the partition column.

---

## Part 5 — The modern data stack, and data tests

The usual picture (notebook diagram *From one database to a data platform*; tool names are examples, not a recommendation):

**sources** (PostgreSQL, MongoDB, files, APIs) → **ingest** (a tool such as Fivetran or Airbyte, or a script like Lecture 8's pipeline) → **store** (warehouse, or lake/lakehouse) → **transform** (SQL; dbt) → **use** (BI tools: Power BI, Tableau, Looker; notebooks; ML).

- **dbt** "transforms raw warehouse data into trusted data products"; "You write simple SQL select statements, and dbt handles the heavy lifting by creating modular, maintainable data models".[^dbt] In other words, Lecture 10's views kept in files, run in order, with tests. What a project looks like (notebook diagram *Views, kept in files, run in order*; a sketch, not run in this course): a `.sql` file per model; `ref()` "is how you reference one model within another", and dbt uses these references "to automatically build the dependency graph"[^dbtref]; `dbt build` runs models and tests "In DAG order", and "a test failure will cause those downstream resources to skip entirely".[^dbtbuild]
- **Medallion layers**: "bronze (raw), silver (validated), and gold (enriched)"; gold is "highly refined views of the data that drive downstream analytics, dashboards, ML, and applications".[^medallion] The same chain again: raw → staging → marts (notebook diagram *Bronze, silver, gold*: bronze = `raw.*` and the lake's files, silver = `staging.sales_lines`, gold = `marts.revenue_by_category`; the mapping is a course illustration).

**Data tests.** A test is a query that returns the bad rows (or, for a reconciliation, the difference); nothing bad, or a difference of 0, = pass. **Demo (`07`):** four tests on the lake (with the double load) and on the lakehouse:

| place | unique orderID | not null customerID | accepted status | revenue vs source |
|---|---|---|---|---|
| lake | **86** | 0 | 0 | **27,875.83** |
| lakehouse | 0 | 0 | 0 | 0.00 |

The lake fails two tests; the lakehouse passes. In dbt the first three are built-in tests (`unique`, `not_null`, `accepted_values`) and the last is a custom one; they run before a dashboard is refreshed (notebook diagram *Test the data before the dashboard*).

---

## Part 6 — Warehouse, lake or lakehouse: which one, and when?

| | Data warehouse | Data lake | Lakehouse |
|---|---|---|---|
| **In one line** | a database built for analysis | a folder of files | a lake's files + a catalog |
| **Why it's used** | numbers everyone agrees on, quick to query | keep everything, cheaply, before knowing what it's for | tables you can trust, on cheap open files |
| **What goes in** | tables, cleaned and modelled | anything: Parquet, CSV, JSON, images, logs | mostly tables, stored as Parquet; other files can sit next to them |
| **Who uses it most** | analysts, dashboards, finance | data engineers, data scientists | all of them, on the same data |
| **How you read it** | SQL, in that system | any tool that reads files | SQL or Python, in any tool that knows the table format |
| **Changing one row** | `UPDATE`, `MERGE` | rewrite the file | `UPDATE`, `MERGE` |
| **A load fails half-way** | `ROLLBACK` | half the files may stay | `ROLLBACK` |
| **A load runs twice** | replace in a transaction, or `MERGE`; a plain `INSERT` doubles it | an append doubles it, with no error (3.2) | as in a warehouse |
| **Older versions** | depends on the product | no, unless you keep copies | yes, time travel (3.4) |
| **Main weakness** | data must be loaded and modelled first; images and video don't fit well | nobody guards quality: it can become a "data swamp" | more parts to set up and look after |
| **Examples** | Snowflake, BigQuery, Redshift | Amazon S3 or Google Cloud Storage with files | Iceberg or Delta Lake tables, e.g. on Databricks |
| **In this lecture** | Part 2 | 3.1–3.2 | 3.3–3.5 |

(The weaknesses follow the Lakehouse paper: unstructured data "which data warehouses could not store and query at all"; lakes "punted the problem of data quality and governance downstream".[^lakehouse] "Data swamp": [^lake].)

**When to use which** (rules of thumb, not a standard):

| If the situation is… | Start with |
|---|---|
| dashboards and monthly reports from the shop's tables | a **warehouse** |
| a small company with one database and a few reports | **none yet**: views in PostgreSQL (Lecture 10) may be enough |
| years of logs, images or raw exports, "we may need them later" | a **lake** |
| big tables that SQL, Python and machine learning all read, and that get corrected | a **lakehouse** |
| files already in a lake, and reports that keep going wrong | a **lakehouse**: add a table format to the tables that matter |

**Don't count on a primary key to stop duplicates.** The shop's PostgreSQL refuses a second order 1542. Snowflake (standard tables), BigQuery and Databricks let you *declare* a primary key but **don't enforce** it. That is why Part 5 tests for duplicates.[^keys]

The borders are blurring: Snowflake and BigQuery can also read Iceberg tables, and many companies use a lake *and* a warehouse. So ask less "which one is it?" and more "how is it loaded, and as of when?" (Who reads Iceberg: [^radar]; lake + warehouse "is now dominant in the industry", as of 2021: [^lakehouse].)

---

## Part 7 — The one idea to leave the room with

(Notebook diagram *What protects the number*.)

| where | what protects the number |
|---|---|
| changing data | a transaction: all or nothing; check before `COMMIT` |
| a report of several queries | one `REPEATABLE READ` transaction |
| defining a number | a view, written once; in layers: raw → staging → marts |
| a copy for analysis (materialized view, warehouse, extract) | know **as of when** (`loaded_at`) |
| files (a lake) | a table format with transactions (a lakehouse) |
| before a dashboard | data tests, and a total you already know |

> **A number is only as good as the way it got there. Change data in transactions, define numbers once in views, know as of when a copy is, give files a `COMMIT`, and test the data before anyone sees a dashboard.**

---

## Open questions / TODO

- **Not covered:** dbt itself (only its idea), streaming.
- **Cloud demos are local.** DuckDB stands in for a cloud warehouse and DuckLake for Iceberg; nothing here runs in a real cloud. The BigQuery price isn't quoted (the pricing page couldn't be read when the notes were written).
- **Step files 04–07** read `LECTURE11_DSN` (via DuckDB's `getenv`), like `setup.sh`; without it they use `postgresql://postgres:postgres@localhost:5432/lecture11`.
- **Version numbers in Part 3** assume a fresh `files/` folder (the notebook empties it; step-file users delete it by hand).

---

[^oltp]: Wikipedia, Online transaction processing: "Online transaction processing (OLTP) is a type of database system used in transaction-oriented applications". https://en.wikipedia.org/wiki/Online_transaction_processing
[^olap]: Wikipedia, Online analytical processing: OLAP "is an approach to quickly answer multi-dimensional analytical (MDA) queries." https://en.wikipedia.org/wiki/Online_analytical_processing
[^mvcc]: PostgreSQL documentation, 13.1 Introduction (Concurrency Control): "reading never blocks writing and writing never blocks reading." https://www.postgresql.org/docs/current/mvcc-intro.html
[^etl]: Wikipedia, Extract, transform, load: "Extract, transform, load (ETL) is a three-phase computing process where data are extracted from an input source, transformed (including cleaning), and loaded into an output data container." https://en.wikipedia.org/wiki/Extract,_transform,_load
[^elt]: Wikipedia, Extract, load, transform: "Extract, load, transform (ELT) is an alternative to extract, transform, load (ETL) used with data lake implementations." https://en.wikipedia.org/wiki/Extract,_load,_transform
[^dw]: Wikipedia, Data warehouse: a data warehouse "is a system used for reporting and data analysis and is a core component of business intelligence." https://en.wikipedia.org/wiki/Data_warehouse
[^datamart]: Wikipedia, Data mart: "The data mart is a subset of the data warehouse that focuses on a specific business line, department, subject area, or team." https://en.wikipedia.org/wiki/Data_mart
[^lake]: Wikipedia, Data lake: "A data lake is a system or repository of data stored in its natural, raw format, usually object blobs or files."; "Poorly managed data lakes have been facetiously called data swamps." https://en.wikipedia.org/wiki/Data_lake
[^lakehouse]: M. Armbrust, A. Ghodsi, R. Xin, M. Zaharia, *Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics*, CIDR 2021: the Lakehouse is "characterized by (i) open direct-access data formats, such as Apache Parquet and ORC, (ii) first-class support for machine learning and data science workloads, and (iii) state-of-the-art performance"; data lakes are "low-cost storage systems with a file API that hold data in generic and usually open file formats" that "punted the problem of data quality and governance downstream"; "According to a survey by Dimensional Research and Fivetran, 86% of analysts use out-of-date data"; history: "The history of data warehousing started with helping business leaders get analytical insights by collecting data from operational databases into centralized warehouses"; "Data in these warehouses would be written with schema-on-write"; "A decade ago, the first generation systems started to face several challenges. First, they typically coupled compute and storage into an on-premises appliance"; "more and more datasets were completely unstructured, e.g., video, audio, and text documents, which data warehouses could not store and query at all"; "The data lake was a schema-on-read architecture that enabled the agility of storing any data at low cost"; "This two-tier data lake + warehouse architecture is now dominant in the industry in our experience". https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf
[^sfpg]: ClickHouse, *Databricks Lakebase vs Snowflake Postgres* (7 Dec 2026): Data Mirroring "runs the snowflake_cdc and pg_lake worker directly on the Postgres VM, flushing batches every ~15 seconds into Iceberg $changes tables". https://clickhouse.com/resources/engineering/databricks-lakebase-vs-snowflake-postgres
[^ltap]: Databricks press release, 16 June 2026: LTAP unifies OLTP and OLAP "on a single copy of data in the lake"; "LTAP is coming soon as a part of Lakebase." https://www.databricks.com/company/newsroom/press-releases/databricks-launches-ltap-first-lake-transactionalanalytical
[^iceberg]: Apache Iceberg: "Iceberg is a high-performance format for huge analytic tables." https://iceberg.apache.org/
[^delta]: Delta Lake documentation: "Delta Lake is an open source project that enables building a Lakehouse architecture on top of data lakes." https://docs.delta.io/latest/index.html
[^ducklake]: DuckLake documentation: "DuckLake provides a lightweight one-stop solution if you need a lakehouse, i.e., a data lake with a catalog." https://ducklake.select/docs/stable/
[^stg]: dbt docs, How we structure our dbt projects: Staging: "Renaming", "Type casting"; "joins are almost always a bad idea here"; "our staging models should have a 1-to-1 relationship to our source tables." https://docs.getdbt.com/best-practices/how-we-structure/2-staging
[^marts]: dbt docs, How we structure our dbt projects: Marts: "all our marts are meant to represent a specific entity or concept at its unique grain". https://docs.getdbt.com/best-practices/how-we-structure/4-marts
[^duckattach]: DuckDB documentation (2.0), ATTACH and DETACH: "The fully qualified name of catalog objects contains the catalog, the schema, and the name of the object."; "When a table is created without any qualifications, the table is created in the default schema of the default database."; "the default schema is `main`." https://duckdb.org/docs/2.0/sql/statements/attach.html
[^pgschemas]: PostgreSQL documentation, 5.11 Schemas (PostgreSQL 19 numbering): "A PostgreSQL database cluster contains one or more named databases."; "A database contains one or more named schemas, which in turn contain tables."; "Schemas are analogous to directories at the operating system level, except that schemas cannot be nested."; "To organize database objects into logical groups to make them more manageable."; "By default such tables (and other objects) are automatically put into a schema named “public”." https://www.postgresql.org/docs/current/ddl-schemas.html
[^sfdb]: Snowflake documentation, Databases, Tables and Views - Overview: "All data in Snowflake is maintained in databases."; "Each database consists of one or more schemas, which are logical groupings of database objects, such as tables and views." https://docs.snowflake.com/en/guides-overview-db
[^bqds]: Google Cloud, BigQuery, Introduction to datasets: "A dataset is contained within a specific project."; "A table or view must belong to a dataset." https://docs.cloud.google.com/bigquery/docs/datasets-intro
[^snowflake]: Snowflake documentation, Key concepts and architecture: "Snowflake separates storage and compute, which simplifies some traditional challenges of data engineering"; "A virtual warehouse is a cluster of compute resources in Snowflake." https://docs.snowflake.com/en/user-guide/intro-key-concepts
[^dbschema]: Wikipedia, Database schema: "The database schema is the structure of a database" described in a formal language, typically one supported by a relational DBMS. https://en.wikipedia.org/wiki/Database_schema
[^dbcatalog]: Wikipedia, Database catalog: "A database catalog of a database instance consists of metadata in which definitions of database objects" (such as tables and views) are stored. https://en.wikipedia.org/wiki/Database_catalog
[^pgcatalog]: PostgreSQL documentation, 52.1 System Catalogs, Overview: "Table 52.1 lists the system catalogs."; `pg_class`: "tables, indexes, sequences, views (\"relations\")". https://www.postgresql.org/docs/current/catalogs-overview.html
[^ducklakespec]: DuckLake specification, Introduction: "DuckLake uses SQL tables and queries to define the catalog information (metadata, statistics, etc.)."; "DuckLake uses Parquet files to represent its tables." https://ducklake.select/docs/stable/specification/introduction
[^keys]: Primary keys not enforced: Snowflake documentation, Constraints: "Snowflake doesn't enforce PRIMARY KEY, UNIQUE, and FOREIGN KEY constraints on standard tables." https://docs.snowflake.com/en/sql-reference/constraints-overview; Google Cloud, BigQuery, Primary and foreign keys: "Key constraints aren't enforced in BigQuery." https://cloud.google.com/bigquery/docs/primary-foreign-keys; Databricks documentation, Constraints: "Primary key, foreign key, and unique constraints are informational only and aren't enforced." https://docs.databricks.com/aws/en/tables/constraints
[^merge]: DuckDB documentation, MERGE INTO Statement: "a very useful alternative for upserting use cases (INSERT + UPDATE) when the destination table does not have a primary key constraint." https://duckdb.org/docs/current/sql/statements/merge_into
[^cdc]: Wikipedia, Change data capture: "change data capture (CDC) is a set of software design patterns used to determine and track the data that has changed". https://en.wikipedia.org/wiki/Change_data_capture
[^append]: DuckDB documentation, Partitioned Writes: "By default the partitioned write will not allow overwriting existing directories."; "To append to an existing Hive partitioned directory structure, use the APPEND option"; it behaves like `FILENAME_PATTERN '{uuid}'`. https://duckdb.org/docs/current/data/partitioning/partitioned_writes
[^hive]: DuckDB documentation (2.0), Hive Partitioning: "Within each folder, the partition key has a value that is determined by the name of the folder."; Filter Pushdown: "Filters on the partition keys are automatically pushed down into the files. This way the system skips reading files that are not necessary to answer a query." https://duckdb.org/docs/2.0/data/partitioning/hive_partitioning.html
[^radar]: Thoughtworks Technology Radar, Apache Iceberg (Adopt, April 2026): "we recommend it as a default choice for organizations building modern data platforms"; "including AWS (Athena, EMR, Redshift), Snowflake, Databricks and Google BigQuery". https://www.thoughtworks.com/en-cl/radar/languages-and-frameworks/apache-iceberg
[^ducklake10]: DuckLake blog, 13 April 2026: "We are happy to release DuckLake 1.0, a production-ready lakehouse format specification built on SQL." https://ducklake.select/2026/04/13/ducklake-10/
[^timetravel]: DuckLake documentation, Time Travel: `SELECT * FROM tbl AT (VERSION => 3);`; `SELECT * FROM tbl AT (TIMESTAMP => now() - INTERVAL '1 week');`; "The snapshot to query can be specified either (1) using a timestamp, or (2) explicitly using a snapshot identifier." https://ducklake.select/docs/stable/duckdb/usage/time_travel
[^sftt]: Snowflake documentation, AT | BEFORE: `SELECT * FROM my_table AT(TIMESTAMP => 'Wed, 26 Jun 2024 09:20:00 -0700'::TIMESTAMP_LTZ);` https://docs.snowflake.com/en/sql-reference/constructs/at-before
[^bqtt]: Google Cloud, BigQuery, Access historical data: `FOR SYSTEM_TIME AS OF TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR);` https://docs.cloud.google.com/bigquery/docs/access-historical-data
[^ducklakefiles]: DuckLake specification, ducklake_data_file: "The file is part of the table starting with this snapshot id."; "If end_snapshot is NULL, the file is currently part of the table."; ducklake_delete_file: "Delete files contain the positions of rows that are deleted within a data file." https://ducklake.select/docs/stable/specification/tables/ducklake_data_file, https://ducklake.select/docs/stable/specification/tables/ducklake_delete_file
[^inlining]: DuckLake documentation, Data Inlining: "Data inlining is enabled by default with a row limit of 10."; "The DATA_INLINING_ROW_LIMIT parameter of the ATTACH statement overrides the default for the attached catalog." https://ducklake.select/docs/stable/duckdb/advanced_features/data_inlining
[^bqcost]: Google Cloud, BigQuery, Estimate and control costs: "queries are billed according to the number of bytes read"; "For on-demand compute in BigQuery, you incur charges per TiB for BigQuery queries."; "With a clustered table, a LIMIT clause can reduce the number of bytes scanned". https://cloud.google.com/bigquery/docs/best-practices-costs
[^bqlimit]: Google Cloud, BigQuery, Optimize query computation: "Applying a LIMIT clause to a SELECT * query does not affect the amount of data read."; "Control projection by querying only the columns that you need." https://cloud.google.com/bigquery/docs/best-practices-performance-compute
[^dbt]: dbt documentation, What is dbt?: "dbt transforms raw warehouse data into trusted data products."; "You write simple SQL select statements, and dbt handles the heavy lifting by creating modular, maintainable data models". https://docs.getdbt.com/docs/introduction
[^dbtref]: dbt documentation, About ref function: "ref() is how you reference one model within another."; "using these references between models to automatically build the dependency graph". https://docs.getdbt.com/reference/dbt-jinja-functions/ref
[^dbtbuild]: dbt documentation, About dbt build command: "In DAG order, for selected resources or an entire project."; Skipping on failures: "a test failure will cause those downstream resources to skip entirely." https://docs.getdbt.com/reference/commands/build
[^medallion]: Databricks documentation, What is the medallion lakehouse architecture?: "The terms bronze (raw), silver (validated), and gold (enriched) describe the quality of the data in each of these layers."; "The bronze layer contains raw, unvalidated data."; "The silver layer represents validated, cleaned, and enriched versions of the data."; "The gold layer represents highly refined views of the data that drive downstream analytics, dashboards, ML, and applications." https://docs.databricks.com/aws/en/lakehouse/medallion
