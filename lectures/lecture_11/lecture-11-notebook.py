import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lecture 11 — From one database to a data platform

    Lecture 10 made the numbers trustworthy inside the shop's database (transactions, views). Now the data leaves it: why analysis runs on a **copy** (OLTP vs OLAP), a **warehouse**, a **lake** and a **lakehouse**, what the cloud charges for, and the "modern data stack" with its **data tests**.

    - **PostgreSQL**: the shop's database `lecture11`, the same shop as Lecture 10. The notebook rebuilds it at the start (`setup.sh`), so every run starts from the same data. Connection: `LECTURE11_DSN`, default `postgresql://postgres:postgres@localhost:5432/lecture11`.
    - **DuckDB** writes the warehouse, the lake and the lakehouse to `files/`, emptied at the start. Its `postgres` and `ducklake` extensions download once (needs internet).

    > **One idea:** a number is only as good as the way it got there.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.outline(label="Table of contents")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion({
        "New words in this lecture (click to open)": mo.md(r"""
        **The data platform**

        - **OLTP** (online transaction processing): many small reads and writes of single rows, like the shop's database.
        - **OLAP** (online analytical processing): few large reads over many rows, like reports and dashboards.
        - **Source system**: a database where the data is created and the business runs on it (the shop's PostgreSQL, MongoDB in Lecture 9).
        - **Zero-ETL**: a vendor's name for a database that keeps an analytics copy in step automatically, with no pipeline to write (Part 1).
        - **Data warehouse**: a separate database built for analysis, holding copies of the data (Snowflake, BigQuery, Redshift, Databricks; here a DuckDB file).
        - **Data mart**: the part of a warehouse made for one team or subject (here `marts.revenue_by_category`).
        - **Schema** (two meanings): (1) the **design** of a database: its tables, columns and links, as in Lecture 2's schema and Lecture 4's star schema; (2) a **named folder** for tables and views inside one database, as in `warehouse.raw` (2.1). Folders can't be nested; a name without one uses the default (`main` in DuckDB, `public` in PostgreSQL).
        - **Database → schema → table**: the three levels of a name such as `warehouse.raw.orders`.
        - **ETL / ELT**: extract, transform, load. ETL transforms before loading; ELT loads the data as it is, then transforms it inside the warehouse with SQL.
        - **raw → staging → marts**: the warehouse's layers: data as loaded → one cleaned view per source table (names, types; no joins, no rules) → joins and business rules, ready for dashboards.
        - **loaded_at / incremental load / full reload**: the time a row was copied / a load that copies only what is new since the last one / a load that copies the whole table again.
        - **Change data capture (CDC)**: loading by reading the source database's own log of changes, so updates and deletes reach the copy too, not only new rows.
        - **Upsert / `MERGE`**: update the row if the table already has it, insert it if not; `MERGE` is the SQL statement that does it (2.3).
        - **Catalog**: data about the data (metadata): the list of what exists, such as tables, columns and views, not the rows themselves. Every database keeps one (`duckdb_tables()` reads DuckDB's, 2.1). In DuckDB a whole attached database is also called a catalog (`catalog.schema.table`). A lakehouse's catalog lists which files make up each table, version by version (3.3).
        - **Idempotent** load: a load that can run twice and leave the same result as running once, for example by replacing a month instead of adding to it (3.2).
        - **Data lake**: files (often Parquet) in folders: cheap, any format, but no transactions.
        - **Lakehouse**: a lake's files plus a **catalog** that records which files make up each table, so it gets transactions and versions. Its **table format** is, for example, Apache Iceberg, Delta Lake or DuckLake.
        - **Apache Iceberg / Delta Lake**: the two table formats used at work: Iceberg is read by Snowflake, BigQuery, AWS and Databricks; Delta Lake is Databricks' own. DuckLake (here) is the same idea, small enough for a laptop.
        - **Version (snapshot) / time travel**: every commit creates a new version of the table; time travel reads an older one, by version (`AT (VERSION => 2)`) or by time (`AT (TIMESTAMP => …)`).
        - **Storage and compute**: a cloud warehouse bills keeping the data and running queries separately; BigQuery's on-demand price is per byte a query reads.
        - **Modern data stack**: ingest tools copy data in → a warehouse or lakehouse stores it → dbt transforms it → BI tools (dashboards) show it.
        - **dbt**: a tool that keeps the transformations as SQL `SELECT` files (models) and builds them in order, with tests.
        - **Medallion layers**: bronze (raw) → silver (validated) → gold (ready for dashboards): raw → staging → marts again.
        - **Data test**: a query that returns the rows breaking a rule (duplicate ids, missing values, unknown statuses), or the difference from the source's total (**reconciliation**). Nothing returned = pass.
        """),
    })
    return


@app.cell
def _():
    import os
    import shutil
    import subprocess

    import duckdb
    import marimo as mo
    import psycopg

    from notebook_tools import diagrams
    from notebook_tools.errors import show_error
    from notebook_tools.transactions import psql_like

    HERE = mo.notebook_dir()                       # the lecture_11/ folder
    FILES = HERE / "files"                         # what DuckDB writes: warehouse, lake, lakehouse
    PG_DSN = os.environ.get("LECTURE11_DSN", "postgresql://postgres:postgres@localhost:5432/lecture11")
    DIAGRAMS = diagrams.render_all(HERE / "diagrams")
    return (
        DIAGRAMS,
        FILES,
        HERE,
        PG_DSN,
        duckdb,
        mo,
        os,
        psql_like,
        psycopg,
        show_error,
        shutil,
        subprocess,
    )


@app.cell
def _(HERE, PG_DSN, os, shutil, subprocess):
    # Part 0: rebuild the lecture11 database, and empty files/
    _setup = subprocess.run(["bash", str(HERE / "setup.sh")], env={**os.environ, "LECTURE11_DSN": PG_DSN},
                            capture_output=True, text=True)
    print(_setup.stdout[-200:] or _setup.stderr[-400:])
    for _old in ("warehouse.duckdb", "warehouse.duckdb.wal", "lake", "lakehouse", "lakehouse.ducklake",
                 "lakehouse.ducklake.wal", "december.parquet", "lake_fixed"):
        _path = HERE / "files" / _old
        if _path.is_dir():
            shutil.rmtree(_path)
        elif _path.exists():
            _path.unlink()
    (HERE / "files").mkdir(exist_ok=True)
    setup_done = _setup.returncode == 0
    setup_done
    return (setup_done,)


@app.cell
def _(PG_DSN, duckdb, psql_like, psycopg, setup_done):
    # The connections for the SQL cells:
    #   colleague: a colleague's psql window on the shop's database (2.3: someone changes the shop after the load)
    #   duck_db:   DuckDB, in memory (Parts 2–5); the warehouse, the lake and the lakehouse are ATTACHed to it
    #   duck_reader: a second connection to the same DuckDB (3.3: a dashboard reading during a reload)
    # autocommit=True behaves like psql: every statement is saved at once, unless we type BEGIN.
    # psql_like: marimo would send COMMIT after every SQL cell; this way only the COMMIT or ROLLBACK we type counts.
    assert setup_done, "setup.sh failed: is PostgreSQL running, and LECTURE11_DSN right?"
    colleague = psql_like(psycopg.connect(PG_DSN, autocommit=True, application_name="colleague"))
    duck_db = duckdb.connect()
    duck_db.execute("INSTALL postgres; LOAD postgres; INSTALL ducklake; LOAD ducklake;")   # DuckDB's extensions, once
    duck_reader = duck_db.cursor()
    return colleague, duck_db, duck_reader


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **How to read the SQL cells:** run them top to bottom. The first line says where a cell runs: **DuckDB**, where `{FILES}` and `{PG_DSN}` are filled in by marimo (a few DuckDB cells hold a short script), or **PostgreSQL (colleague)**, someone else's psql window on the shop's database, used only in 2.3, when the shop changes after the load. The box above each cell says what it does and what to look for; the answer comes after the demo. One statement fails **on purpose** (the broken reload in 3.3): that cell is Python, `show_error(connection, SQL)`, which runs the SQL and shows the error in a red box.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 1. OLTP vs OLAP: why the dashboard shouldn't query the shop's database

    The shop's database is built for **many small writes** (OLTP). An analyst sends **few huge reads** (OLAP). Not because of locks: in PostgreSQL "reading never blocks writing and writing never blocks reading", and a report that must not change under you is one `REPEATABLE READ` transaction (Lecture 10, 1.3). Companies **copy** the data to a system built for reading for other reasons:

    1. **Load**: a report that reads every order takes CPU and disk away from the checkout.
    2. **Many sources**: analysis joins the shop with MongoDB (Lecture 9), files and APIs; no single source database holds them all.
    3. **History**: the shop overwrites a status or a stock level; a copy can keep what the number used to be.
    4. **Shape**: analysis wants wide tables or a star schema (Lecture 4) in column storage (Lecture 8).
    5. **Access**: analysts don't get into the production database.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["oltp_olap"])
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["access_patterns"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    *Recent:* the big platforms now sell a PostgreSQL next to the analytics side that keeps the two in step for you ("zero-ETL"). Snowflake Postgres mirrors the changes into Snowflake every ~15 seconds: still a copy, made automatically. Databricks has announced Lakebase LTAP (June 2026, "coming soon"), where both sides use one copy in the lake. The questions in this lecture (which data, **as of when**) stay the same.

    ### Where the copy lives: warehouse, lake, lakehouse

    Three answers, one after another: each fixes the last one's problem.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["three_architectures"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | In words: warehouse, lake, lakehouse (for reading after class)

    Three answers, which came one after another, each fixing the problem of the one before:

    **1. Data warehouse** (the first, and still the standard). A separate database "used for reporting and data analysis", "a core component of business intelligence". Data is copied in from the source systems (the shop, the CRM, MongoDB…), cleaned into tables that suit analysis (star schema, column storage) and kept with its history. You read it with SQL; it has transactions. Its limits: everything must be **loaded into it first**, as tables; video, audio or text documents don't fit; and for years storage and compute were bought together, which got costly as data grew. *Examples: Snowflake, BigQuery, Redshift; here a DuckDB file (Part 2).*

    **2. Data lake** (the 2010s). Keep **everything as files**, in their raw format, in cheap storage: Parquet, CSV, JSON, images. Any tool reads the files: SQL engines, Python, machine learning. Its limits: a folder of files has **no transactions** and no idea what a "table" or a "load" is, so nothing stops a duplicate or a half-written month. A badly kept lake is called a **data swamp**. *Examples: a cloud bucket (Amazon S3, Google Cloud Storage) full of Parquet; here `files/lake/` (Part 3).*

    **3. Lakehouse** (the 2020s). The **lake's files, plus a catalog**: a small database that records which files make up each table, version by version. That gives the files back what the warehouse had (tables, `COMMIT` / `ROLLBACK`) plus older versions (time travel), while the data stays open files that any engine can read. The rules for the catalog are a **table format**: **Apache Iceberg** or **Delta Lake** at work; DuckLake here (Part 3).

    Many companies run a lake *and* a warehouse next to each other; the lakehouse tries to be both in one place. For an analyst the SQL looks almost the same in all three. What differs is **what can go wrong with the data**, and the demos in Parts 2 and 3 show exactly that.

    | | data warehouse | data lake | lakehouse |
    |---|---|---|---|
    | what it holds | tables inside one database system | files (Parquet, CSV, JSON, images…) | the lake's files + a catalog |
    | who can read it | that system's SQL | any engine that reads the files | any engine that knows the table format |
    | transactions, versions | yes (versions: depends on the product) | **no** | yes |
    | a load that ran twice | doubled by a plain `INSERT`; `MERGE` or a replace in a transaction is safe | **counted twice, no error** | a reload in one transaction replaces |
    | examples | Snowflake, BigQuery, Redshift | a cloud bucket of Parquet | Iceberg, Delta Lake |
    | in this lecture | Part 2 (DuckDB file) | 3.1–3.2 (`files/lake/`) | 3.3–3.5 (DuckLake) |

    ///

    ### The words of a data platform

    The rest of the lecture walks through these, one part at a time:

    | Term | What it is | In this lecture |
    |---|---|---|
    | **OLTP** (online transaction processing) | Many small reads and writes, one row at a time, as the business happens | the shop's PostgreSQL (Lecture 10) |
    | **OLAP** (online analytical processing) | Few large reads over many rows: totals, trends, comparisons | the analyst's reports and dashboards |
    | **Source system** | Where data is created; the business runs on it | the shop's database, MongoDB (Lecture 9) |
    | **ETL** (extract, transform, load) | Clean and reshape the data first, then load it into the target | the older order (diagram in Part 2) |
    | **ELT** (extract, load, transform) | Load the data as it is, then transform it inside the warehouse with SQL | Part 2 |
    | **Data warehouse** | A database for reporting and analysis, filled with copies from the sources | a DuckDB file (Part 2); Snowflake, BigQuery, Redshift |
    | **Data mart** | The part of a warehouse made for one team or subject | `marts.revenue_by_category` (2.2) |
    | **Catalog** | Data about the data (metadata): the list of tables, columns, views; in a lakehouse also which files make up each table | DuckDB's (2.1), the lakehouse's (3.3) |
    | **Data lake** | Files in their raw format (often Parquet) in cheap storage: no catalog, no transactions | Parquet folders (3.1) |
    | **Lakehouse** | A lake's files plus a catalog: tables, transactions, versions | DuckLake (3.3); Apache Iceberg, Delta Lake |
    | **Zero-ETL** | A vendor's copy that keeps itself in step, with no pipeline to write | Snowflake Postgres (above) |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 2. A small data warehouse (ELT)

    A warehouse holds **copies** from many sources, filled by a pipeline and read by everyone. How the data gets in (ETL or ELT) and how it is organised (raw → staging → marts):
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["warehouse_flow"])
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["etl_elt"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | In words: what a warehouse is, ETL or ELT, the three layers (for reading after class)

    **What a warehouse is.** A separate database that holds **copies** of the company's data for analysis: the shop's orders, the CRM's customers, the app's events, side by side. Nobody types orders into it; it is filled by a **pipeline**, a scheduled job (every night, every hour) that copies new data from the sources. Inside, the data is reshaped for reading: wide or star-schema tables (Lecture 4), column storage (Lecture 8). Analysts and dashboards read it with ordinary SQL. Snowflake, BigQuery, Redshift and Databricks sell this as a cloud service; here **DuckDB plays the warehouse**, in one file, `files/warehouse.duckdb`.

    **How data gets in: ETL or ELT.**

    - **ETL** (extract, transform, load), the older way: a separate tool or script cleans and reshapes the data **before** it reaches the warehouse; the warehouse only gets the finished tables.
    - **ELT** (extract, load, transform), the usual way today: copy the tables **as they are** into the warehouse, then transform them **inside** it with SQL views. The raw copy stays, so a wrong rule is fixed by changing a view, not by loading again.

    **How a warehouse is organised: three layers.** The same chain of views as Lecture 10's Part 2 (2.3), now with names the industry uses:

    | layer | holds | here |
    |---|---|---|
    | **raw** | the tables exactly as loaded, plus `loaded_at` (when the copy was made) | `raw.orders`, `raw.order_items`, … |
    | **staging** | one cleaned view per raw table: one naming style, right types; no joins, no rules | `staging.stg_orders`, … |
    | **marts** | joins and business rules ("completed only"): what dashboards read | `marts.fct_sales`, `marts.revenue_by_category` |

    ///

    **The demo:** 2.1 loads four tables from the shop (E + L), 2.2 builds the layers (T), 2.3 shows what happens when the shop changes after the load. (In detail, with every step's SQL and output: `part-2-warehouse.md`.)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 2.1 Load: copy the tables as they are
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: connect to the shop's database, read-only

    `shop.orders` is now the shop's live table, seen from DuckDB. `READ_ONLY`: the load must never change the source.

    ///
    """)
    return


@app.cell
def _(PG_DSN, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        ATTACH '{PG_DSN}' AS shop (TYPE postgres, READ_ONLY)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: open the warehouse, one file

    Created if it doesn't exist.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        ATTACH '{FILES}/warehouse.duckdb' AS warehouse
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: E + L: copy four tables as they are

    `SELECT *`, no `WHERE`, plus `loaded_at`: when the copy was made.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CREATE SCHEMA warehouse.raw;
        CREATE TABLE warehouse.raw.orders AS SELECT *, now() AS loaded_at FROM shop.orders;
        CREATE TABLE warehouse.raw.order_items AS SELECT *, now() AS loaded_at FROM shop.order_items;
        CREATE TABLE warehouse.raw.products    AS SELECT *, now() AS loaded_at FROM shop.products;
        CREATE TABLE warehouse.raw.customers   AS SELECT *, now() AS loaded_at FROM shop.customers;
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **What wraps what.** `warehouse.raw.orders` is three names: the **database** `warehouse` (the file attached above) → the **schema** `raw` (created just now) → the **table** `orders`. A schema is a folder for tables inside one database; 2.2 adds two more, `staging` and `marts`. The shop is a second database in the same session, `shop`, with its tables in schema `public`.

    **"Schema" has two meanings**, and this lecture uses the second one:

    | | meaning | example |
    |---|---|---|
    | 1 | the **design** of a database: which tables, which columns, how they link | Lecture 2's four tables, Lecture 4's star schema |
    | 2 | a **named folder** for tables and views inside one database | `raw`, `staging`, `marts`; `public` in PostgreSQL |

    Folders of the second kind keep things apart: the raw copy, the cleaned views and the dashboard tables each get their own, and two tables may share a name (`raw.orders`, `marts.orders`) if they are in different schemas. Schemas can't be nested. A name without a schema means the default one (`main` in DuckDB, `public` in PostgreSQL), which is why Lectures 2–9 never needed one.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["what_wraps_what"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: what arrived?

    Compare with the source: 600 orders, 965 lines.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT table_name, estimated_size AS rows
        FROM duckdb_tables()
        WHERE database_name = 'warehouse' AND schema_name = 'raw'
        ORDER BY table_name
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    `duckdb_tables()` doesn't read the tables: it reads DuckDB's **catalog**, the database's own list of what exists (databases, schemas, tables, columns, an estimate of the rows). A catalog is **data about the data** (metadata), not the rows themselves. The word comes up three times in this lecture:

    | where | "catalog" means | you read it with |
    |---|---|---|
    | every database | its list of tables, columns, views | `duckdb_tables()`; in PostgreSQL `information_schema` (Lecture 10, 2.4) |
    | DuckDB's names | an attached database: `catalog.schema.table` | `warehouse.raw.orders` |
    | a lakehouse | a small database listing which Parquet files make up each table, version by version | `lakehouse.snapshots()` (3.4) |

    The idea is always the same: a list that says what the data is and where it lives.

    ### 2.2 Transform: raw → staging → marts
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: T, staging = one cleaned view per source table

    Each view picks the columns and renames them to one style (`order_id`, `order_total`). No joins, no `WHERE`: every order is still there, returned and cancelled ones too.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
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
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: T, marts = the business rules, and what dashboards read

    `fct_sales`: one row per sold line, joined. `WHERE status = 'completed'` is the definition of a sale, written once (like `sales` in Lecture 10's 2.2). `revenue_by_category` is built on it.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CREATE SCHEMA IF NOT EXISTS warehouse.marts;

        CREATE VIEW IF NOT EXISTS warehouse.marts.fct_sales AS
        SELECT o.order_id, o.order_date, o.channel, c.city, p.category, p.product_name, i.quantity, i.line_total
        FROM warehouse.staging.stg_orders o
        JOIN warehouse.staging.stg_order_items i USING (order_id)
        JOIN warehouse.staging.stg_products    p USING (product_id)
        JOIN warehouse.staging.stg_customers   c USING (customer_id)
        WHERE o.status = 'completed';

        CREATE VIEW IF NOT EXISTS warehouse.marts.revenue_by_category AS
        SELECT category, count(DISTINCT order_id) AS orders, sum(line_total) AS revenue
        FROM warehouse.marts.fct_sales
        GROUP BY category;
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the top categories

    What would the dashboard show?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT * FROM warehouse.marts.revenue_by_category ORDER BY revenue DESC LIMIT 5
        """,
        engine=duck_db
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["warehouse_shapes"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Laptops 53,412.00, Phones 25,991.90, Audio 19,038.90 … Layers: `raw` (as loaded) → `staging` (one cleaned view per table: names and types, nothing else) → `marts` (joins and business rules: what dashboards read). Lecture 10's chain of views, now inside the warehouse. `stg_` is dbt's prefix for staging views (Part 5); `fct_` marks a fact table, one row per sale (Lecture 4's star schema).

    ### 2.3 As of when? A copy is as fresh as its last load
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: shop vs warehouse, right after the load

    Completed revenue in the source and in the copy, and when the copy was made. Is the copy complete?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'after the load' AS moment,
               (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
               (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
               (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### The problem: the shop changes, the copy doesn't
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Colleague: a customer returns order 1542

    A laptop, 1,870.00, sold on 11 December. The shop changes the order's status; committed at once.

    ///
    """)
    return


@app.cell
def _(colleague, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (colleague)
        UPDATE orders SET status = 'returned' WHERE orderID = 1542
        RETURNING orderID, status, orderTotal
        """,
        engine=colleague
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: shop vs warehouse after the return

    Does the warehouse know about the return?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'order 1542 returned' AS moment,
               (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
               (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
               (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Update 1: new rows only (incremental load)

    Looks for order ids the warehouse doesn't have yet.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the next load copies what is new

    An incremental load: only the orders (and lines) whose id the warehouse doesn't have yet. Fast, and common. How many rows does it copy?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        INSERT INTO warehouse.raw.orders
        SELECT *, now() FROM shop.orders WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.orders);
        INSERT INTO warehouse.raw.order_items
        SELECT *, now() FROM shop.order_items WHERE orderID NOT IN (SELECT orderID FROM warehouse.raw.order_items);
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: shop vs warehouse after the incremental load

    Fixed?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'after the incremental load' AS moment,
               (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
               (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
               (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Update 2: full load (copy everything again)

    Looks for nothing: empties the copy and fills it again.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: a full reload of the orders

    Empty the copy and load the whole table again, with a new `loaded_at`; one transaction, so no one ever reads an empty table.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        BEGIN;
        DELETE FROM warehouse.raw.orders;
        INSERT INTO warehouse.raw.orders SELECT *, now() FROM shop.orders;
        COMMIT;
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: shop vs warehouse after the full reload

    And now?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'after a full reload' AS moment,
               (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
               (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
               (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Update 3: changed rows only (`MERGE`)

    Looks for rows that changed since the last load, and updates just those. The unit is a **row**, not a cell: if one value changed, the whole row is copied.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Colleague: the shop starts to record when a row changed

    The full reload copied 600 orders to fix one. To copy only what changed, the shop must tell us **what** changed: a column `updated_at`. (A real shop has it from the start and sets it on every change; here we add it for this demo and remove it afterwards.)

    ///
    """)
    return


@app.cell
def _(colleague, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (colleague)
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ
        """,
        engine=colleague
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Colleague: the return was a mistake

    The customer keeps the laptop: order 1542 is `completed` again, and `updated_at` says when that changed. The shop is back at 157,078.41; the warehouse isn't.

    ///
    """)
    return


@app.cell
def _(colleague, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (colleague)
        UPDATE orders SET status = 'completed', updated_at = now() WHERE orderID = 1542
        RETURNING orderID, status, orderTotal, updated_at
        """,
        engine=colleague
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: MERGE, copy only what changed

    An **upsert**: take the orders changed since the last load; if the warehouse has the order, update it, if not, insert it. `RETURNING` lists the rows it touched. How many of the 600?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CALL postgres_clear_cache();      -- the shop's table has a new column: look again

        MERGE INTO warehouse.raw.orders AS w
        USING (SELECT * EXCLUDE (updated_at), now() AS loaded_at
               FROM shop.orders
               WHERE updated_at > (SELECT max(loaded_at) FROM warehouse.raw.orders)) AS s   -- changed since the last load
        ON w.orderID = s.orderID
        WHEN MATCHED     THEN UPDATE      -- we have this order: overwrite it
        WHEN NOT MATCHED THEN INSERT      -- a new order: add it
        RETURNING merge_action, orderID, status, orderTotal, loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: shop vs warehouse after the MERGE

    One row copied. Is the number right?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'after the MERGE' AS moment,
               (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')            AS shop_revenue,
               (SELECT sum(orderTotal) FROM warehouse.raw.orders WHERE status = 'completed') AS warehouse_revenue,
               (SELECT max(loaded_at) FROM warehouse.raw.orders)                             AS loaded_at
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(colleague, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (colleague): reset, remove the demo's column
        ALTER TABLE orders DROP COLUMN IF EXISTS updated_at
        """,
        engine=colleague
    )
    return


@app.cell(hide_code=True)
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB: reset, forget the removed column
        CALL postgres_clear_cache()
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### The three updates compared
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["as_of_when"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    | moment | shop | warehouse |
    |---|---|---|
    | after the load | 157,078.41 | 157,078.41: the copy is complete |
    | order 1542 returned | **155,208.41** | **157,078.41** |
    | after the incremental load | 155,208.41 | **157,078.41**: 0 rows copied, `loaded_at` unchanged |
    | after a full reload | 155,208.41 | 155,208.41: 600 rows copied |
    | the return is cancelled | **157,078.41** | **155,208.41** |
    | after the `MERGE` | 157,078.41 | 157,078.41: **1 row** copied |

    Between loads the shop and the warehouse disagree, **with no error**: the materialized view's question (Lecture 10, 2.6) again. Worse, the incremental load *ran* and still missed the return: it looks for new ids, and 1542 isn't new, it **changed**. Three loads that do catch it:

    - **Full reload**: copy everything again. Simple and right; fine for a small table, slow for a huge one.
    - **`MERGE` on `updated_at`** (an upsert): copy only what changed since the last load. It trusts the shop to set `updated_at` on every change, and it never sees a **deleted** order: a row that is gone has no `updated_at`.
    - **Change data capture** (CDC): read the database's own log of changes, deletes too.

    For the analyst, a load that misses changes means **revenue that is too high, with no error**. On a dashboard, show `loaded_at` next to the number.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 3. Data lake, then lakehouse

    The other two places for the copy: files anyone can read (a lake), and the same files with a catalog (a lakehouse).
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["lake_intro"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | In words: what a lake is, what a lakehouse adds (for reading after class)

    **What a data lake is.** Instead of loading data into a database, you **write files** into cheap storage, usually a cloud bucket, and keep them there in their raw format. Tables are saved as Parquet (Lecture 8), often one folder per month or per day so that a query can skip whole folders. There is no database server: whoever needs the data (DuckDB, Spark, Python, a warehouse) **reads the files directly**. That makes a lake cheap, open to any tool, and able to hold data a warehouse can't (logs, JSON, images). The price: the folder doesn't know what a table, a load or a `COMMIT` is.

    **What a lakehouse adds.** The same files, plus a **catalog** that lists which files make up each table, version by version. A load becomes a transaction: the new files count only after `COMMIT`, and each commit leaves a version you can go back to. At work the catalog follows **Apache Iceberg** or **Delta Lake**; here **DuckLake**, the same idea on a laptop.

    ///

    **The demo:** 3.1 builds a lake from the shop's orders, 3.2 runs one load twice, watches the lake count December twice, repairs it, and tries a transaction on a plain file; 3.3 does the same reload in a lakehouse, 3.4 goes back to an older version, 3.5 loads the whole shop. (In detail, with every step's SQL and output: `part-3-lake-lakehouse.md`.)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 3.1 The lake: one folder per month
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the lake, one folder per month

    Writes one Parquet file per month, in folders named `order_month=2024-01/`, `order_month=2024-02/` … (Lecture 8). The year is part of the name: next December gets its own folder.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        COPY (SELECT *, strftime(orderDate, '%Y-%m') AS order_month FROM shop.orders)
        TO '{FILES}/lake' (FORMAT parquet, PARTITION_BY (order_month))
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: read the whole lake as one table

    A glob (`*/*.parquet`) reads every file. Complete?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT '12 monthly files' AS lake, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM read_parquet('{FILES}/lake/*/*.parquet', hive_partitioning = true)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    600 orders, 157,078.41: complete.

    ### 3.2 Trap: a load that ran twice

    Every night a scheduled job loads December. Tonight it wrote its file, but the connection dropped before it could report "done". The scheduler sees a failed job and does what it is set up to do: **it runs the job again**. Nobody typed anything.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the scheduler runs the December load again

    The job adds (`APPEND`) December's orders to the lake. DuckDB gives the new file a random name, so it can't clash with a file that is already there. The job reports success.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        COPY (SELECT *, strftime(orderDate, '%Y-%m') AS order_month
              FROM shop.orders WHERE strftime(orderDate, '%Y-%m') = '2024-12')
        TO '{FILES}/lake' (FORMAT parquet, PARTITION_BY (order_month), APPEND)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the same query as before

    Same answer?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'after the retry' AS lake, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM read_parquet('{FILES}/lake/*/*.parquet', hive_partitioning = true)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: what's in the folders now?

    One row per file, with its number of orders. Look at December: does either name say "duplicate"?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT regexp_extract(filename, 'lake/.*') AS file, count(*) AS orders
        FROM read_parquet('{FILES}/lake/*/*.parquet', filename = true, hive_partitioning = true)
        GROUP BY filename, order_month
        ORDER BY order_month, file
        """,
        engine=duck_db
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["lake_folders"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **686 orders, 184,954.24**: December (86 orders, 27,875.83) is counted twice, with no error. A folder of files has no idea what a "load" is; reading `*.parquet` reads every file that is there. (The folder names still help: a filter on `order_month` reads only December's folder, as in Lecture 8; but both December files are in it.) The second file's random name (yours differs) gives no hint that it is a copy.

    The mistake is `APPEND` in a job that can run twice. Without it DuckDB refuses to write into a folder that already has files (`Directory … is not empty!`).

    #### How to avoid it

    First **find** it, then load in a way that can safely run twice.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: find the duplicates

    An order id should appear once. How many rows are too many?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT count(*) AS orders, count(DISTINCT orderID) AS different_orders,
               count(*) - count(DISTINCT orderID) AS duplicates,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM read_parquet('{FILES}/lake/*/*.parquet', hive_partitioning = true)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: a copy of the broken lake, to repair

    The copy has the duplicates too. (We keep the broken lake: Part 5 tests it.)

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        COPY (SELECT * FROM read_parquet('{FILES}/lake/*/*.parquet', hive_partitioning = true))
        TO '{FILES}/lake_fixed' (FORMAT parquet, PARTITION_BY (order_month))
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the safe job, replace December's folder

    `OVERWRITE` empties the folder it writes to, here only `order_month=2024-12`, and writes it again. (`PER_THREAD_OUTPUT` tells DuckDB that the target is a folder, not one file.)

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        COPY (SELECT * FROM shop.orders WHERE strftime(orderDate, '%Y-%m') = '2024-12')
        TO '{FILES}/lake_fixed/order_month=2024-12' (FORMAT parquet, PER_THREAD_OUTPUT, OVERWRITE)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the scheduler runs it again

    Exactly the same job, a second time.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB: the same job, again
        COPY (SELECT * FROM shop.orders WHERE strftime(orderDate, '%Y-%m') = '2024-12')
        TO '{FILES}/lake_fixed/order_month=2024-12' (FORMAT parquet, PER_THREAD_OUTPUT, OVERWRITE)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the same check

    Two more runs of the December load. How many duplicates now?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT count(*) AS orders, count(DISTINCT orderID) AS different_orders,
               count(*) - count(DISTINCT orderID) AS duplicates,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM read_parquet('{FILES}/lake_fixed/*/*.parquet', hive_partitioning = true)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **600 orders, 0 duplicates, 157,078.41**: the old duplicate is gone, and the second run added nothing.

    | Rule | Why |
    |---|---|
    | **Replace, don't append** | one run = one month's folder, emptied and written again; a second run gives the same result |
    | **Check after every load** | `count(*)` must equal `count(DISTINCT orderID)`, and the total must match the source (Part 5) |
    | **Use a table, not a folder, when it matters** | a lakehouse does the replace in one transaction (3.3); in a warehouse, `MERGE` by `orderID` updates instead of adding (2.3) |

    A job that can run twice and leave the same result as running once is called **idempotent**. Schedulers retry by themselves, so ask for it in every load.

    **Careful with `OVERWRITE`:** point it at **December's folder**, as here. With `PARTITION_BY` and the whole lake as the target, DuckDB first deletes **every month**, and only December is left.

    One weakness remains: while the folder is being replaced, a reader can see December missing or half-written, and if the job fails half-way, it stays that way. Could a transaction protect us?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Can a transaction fix it? Not on plain files

    In Lecture 10, `ROLLBACK` undid a half-finished change. **Does it also undo a file?** Write December's 86 orders to a table and to a file, count both, `ROLLBACK`, count again.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: BEGIN, then write to a table and to a file

    No `COMMIT` yet.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CREATE OR REPLACE TABLE december_table AS SELECT * FROM shop.orders LIMIT 0;   -- empty

        BEGIN;
        INSERT INTO december_table SELECT * FROM shop.orders WHERE month(orderDate) = 12;
        COPY (SELECT * FROM shop.orders WHERE month(orderDate) = 12) TO '{FILES}/december.parquet' (FORMAT parquet)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: count, between BEGIN and ROLLBACK

    Both written?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'table' AS place, count(*) AS orders FROM december_table
        UNION ALL
        SELECT 'file', count(*) FROM read_parquet('{FILES}/december.parquet')
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: ROLLBACK

    Undo everything since `BEGIN`.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        ROLLBACK
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the same count, after ROLLBACK

    Both undone?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'table' AS place, count(*) AS orders FROM december_table
        UNION ALL
        SELECT 'file', count(*) FROM read_parquet('{FILES}/december.parquet')
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    | | the table | the Parquet file |
    |---|---|---|
    | between `BEGIN` and `ROLLBACK` | 86 | 86 |
    | after `ROLLBACK` | **0** | **86** |

    `BEGIN` and `ROLLBACK` ran with no error, and did nothing for the file. A transaction protects only what the **database keeps track of**: its own tables. `COPY … TO` hands the file to the file system, outside the database; from then on anyone can read it, and no one remembers that it belonged to a transaction. (There is no `UPDATE` or `DELETE` on a Parquet file either: to change one row, you write the file again.)

    So the fix is to make the database keep track of the files: a list that says which files count, changed only by `COMMIT`. That list is the **catalog**, and files + catalog = a lakehouse.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 3.3 The lakehouse: the same files, plus a catalog

    Now the same orders in a lakehouse: Parquet files again, plus a **catalog** (here DuckLake, which is easy to look inside; at work **Apache Iceberg**, read by Snowflake, BigQuery, AWS and Databricks, or **Delta Lake** on Databricks). Then the reload from 3.2, as a transaction.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the lakehouse = Parquet files + a catalog

    `lakehouse.ducklake` is the catalog (metadata: which files make up the table, version by version; a DuckDB file of its own); the data files go to `lakehouse/`.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        ATTACH 'ducklake:{FILES}/lakehouse.ducklake' AS lakehouse
            (DATA_PATH '{FILES}/lakehouse/', DATA_INLINING_ROW_LIMIT 0)
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: load the orders

    A table, as in any database.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CREATE TABLE lakehouse.orders AS SELECT * FROM shop.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: where did the data go?

    Look at the file type.

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT regexp_extract(file, 'lakehouse/.*') AS file
        FROM glob('{FILES}/lakehouse/**/*.parquet')
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Inside the catalog.** The rows went to a Parquet file. So what is in `lakehouse.ducklake`? It is a small DuckDB database of its own, which DuckDB opens under the name `__ducklake_metadata_lakehouse`. Its tables can be queried like any others; four of them:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the catalog: which tables exist?

    One row per table. `begin_snapshot`: the version it appeared in; `end_snapshot` empty: it still exists.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT table_id, table_name, path, begin_snapshot, end_snapshot
        FROM __ducklake_metadata_lakehouse.ducklake_table
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the catalog: which columns?

    The table's columns and their types: what `CREATE TABLE` defined.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT column_order, column_name, column_type
        FROM __ducklake_metadata_lakehouse.ducklake_column
        WHERE table_id = 1 AND end_snapshot IS NULL
        ORDER BY column_order
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the catalog: where are the rows?

    One row per Parquet file: its name, how many rows it holds, and from which version it belongs to the table.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT data_file_id, path, record_count, file_size_bytes, begin_snapshot, end_snapshot
        FROM __ducklake_metadata_lakehouse.ducklake_data_file
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the catalog: which versions?

    One row per commit (version 0: the empty lakehouse).

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT snapshot_id, snapshot_time, schema_version
        FROM __ducklake_metadata_lakehouse.ducklake_snapshot
        ORDER BY snapshot_id
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The catalog holds **no orders at all**: only names, column types, file paths, row counts and versions (data about the data). The 600 orders are in one Parquet file of about 14 KB. To read `lakehouse.orders`, DuckDB asks the catalog which files make up the table now (`end_snapshot` empty), then reads those files. Every engine that knows the format does the same, which is how Snowflake, Spark and DuckDB can all read one Iceberg table.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: count it

    600 orders, 157,078.41, as in the shop?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'loaded' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Reload December as one transaction** (Lecture 10's `BEGIN … COMMIT`, now on files):
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: remove December and load it again, as one transaction

    Readers see the old December or the new one, never both, never none. In a lake there is no such thing.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        BEGIN;
        DELETE FROM lakehouse.orders WHERE month(orderDate) = 12;
        INSERT INTO lakehouse.orders SELECT * FROM shop.orders WHERE month(orderDate) = 12;
        COMMIT;
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: count again

    Doubled, like the lake?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'December reloaded' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **A reload that goes wrong:** December is deleted, and then the new data turns out to be broken. Meanwhile a dashboard reads the table through a **second connection** (`duck_reader`).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: start a transaction

    The same reload.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        BEGIN
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: remove December

    Pending.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        DELETE FROM lakehouse.orders WHERE month(orderDate) = 12
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the loading job counts, half-way

    Inside its own transaction: is December gone?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'the loading job, half-way' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB, second connection: a dashboard reads at the same moment

    Another connection to the same lakehouse, while the reload is half-way. What does it see?

    ///
    """)
    return


@app.cell
def _(duck_reader, mo):
    _df = mo.sql(
        f"""
        -- DuckDB (a second connection: the dashboard)
        SELECT 'a dashboard, at the same moment' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_reader
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: load the new December data (fails on purpose)

    `REPLACE ('n/a' AS orderTotal)` imitates a broken file: the text 'n/a' where a number should be.

    ///
    """)
    return


@app.cell
def _(duck_db, show_error):
    show_error(duck_db, """
        -- DuckDB
        INSERT INTO lakehouse.orders
        SELECT * REPLACE ('n/a' AS orderTotal) FROM shop.orders WHERE month(orderDate) = 12
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: undo the half-done reload

    December's `DELETE` is still pending; `ROLLBACK` undoes it.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        ROLLBACK
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: count again

    Is December still there?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'failed reload, rolled back' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Reloaded: still **600 / 157,078.41**, not doubled. Half-way through the failed reload, the loading job saw **514** orders (December gone), but the dashboard saw **600 / 157,078.41** the whole time: **readers never see a half-finished load** (the isolation of Lecture 10's 1.3, now on files). After `ROLLBACK`: also **600 / 157,078.41**, December is back. **The lake had to re-invent `COMMIT`.**
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["lake"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 3.4 Time travel: every commit is a version
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: note the time

    Keep the time in a DuckDB variable, as you'd say "as it was at 9:00 this morning".

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SET VARIABLE before_mistake = now()
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: oops (and it is committed)

    Someone deletes every completed order. Autocommit: it's saved at once.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        DELETE FROM lakehouse.orders WHERE status = 'completed'
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the table's versions

    One row per commit. Which version is the table before the mistake? Is the failed reload there?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT snapshot_id, changes FROM lakehouse.snapshots() ORDER BY snapshot_id
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: how bad is it?

    What's left?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT count(*) AS orders FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: read the table as it was

    Two ways to say *when*: a time (how analysts ask: "as of this morning") or a version number from `snapshots()`. The last row is the table now, to compare.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'AT (TIMESTAMP => before_mistake)' AS read_as, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders AT (TIMESTAMP => getvariable('before_mistake'))
        UNION ALL
        SELECT 'AT (VERSION => 2)', count(*), sum(orderTotal) FILTER (WHERE status = 'completed')
        FROM lakehouse.orders AT (VERSION => 2)
        UNION ALL
        SELECT 'now, after the mistake', count(*), coalesce(sum(orderTotal) FILTER (WHERE status = 'completed'), 0)
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: restore from version 2

    Copy the deleted rows back from the old version.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        INSERT INTO lakehouse.orders
        SELECT * FROM lakehouse.orders AT (VERSION => 2) WHERE status = 'completed'
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: count again

    All back?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'restored' AS step, count(*) AS orders,
               sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM lakehouse.orders
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the catalog again, after all the commits

    The files that make up the table now, and how many of their rows a *delete file* marks as deleted. Do the last column's rows add up to the table?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT f.data_file_id, f.record_count AS rows_in_file,
               coalesce(d.delete_count, 0) AS rows_deleted,
               f.record_count - coalesce(d.delete_count, 0) AS rows_in_table
        FROM __ducklake_metadata_lakehouse.ducklake_data_file f
        LEFT JOIN __ducklake_metadata_lakehouse.ducklake_delete_file d
               ON d.data_file_id = f.data_file_id AND d.end_snapshot IS NULL
        WHERE f.end_snapshot IS NULL
        ORDER BY f.data_file_id
        """,
        engine=duck_db
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["time_travel"])
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["lakehouse_files"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    After the mistake only **71** orders are left; the table as of `before_mistake`, which is version 2, still has **600 / 157,078.41**, and copying from it restores the table. At work it reads the same: Snowflake writes `AT (TIMESTAMP => …)`, BigQuery `FOR SYSTEM_TIME AS OF …`, Iceberg in Spark `TIMESTAMP AS OF …`. The rolled-back reload left **no version at all**. How it works: the catalog keeps, for each version, the list of Parquet files that make up the table; files are never changed, deletes go into small *delete files*. An old version is an old list of files. The last catalog query shows it: three files hold 1,215 rows, the delete files remove 615, and 600 are the table.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 3.5 The whole shop in the lakehouse

    So far the lakehouse held one table, enough to show commits and versions. A real one holds them all. Add the other three tables, then the same marts as in the warehouse (2.2). Will the numbers agree?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: three more tables, one transaction

    All three tables appear together, or none of them.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        BEGIN;
        CREATE TABLE lakehouse.order_items AS SELECT * FROM shop.order_items;
        CREATE TABLE lakehouse.products    AS SELECT * FROM shop.products;
        CREATE TABLE lakehouse.customers   AS SELECT * FROM shop.customers;
        COMMIT
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: what is in the lakehouse now?

    The same four tables as the warehouse's `raw`. Compare with 2.1: 600 orders, 965 lines, 37 products, 30 customers.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT 'orders' AS table_name, count(*) AS rows FROM lakehouse.orders
        UNION ALL SELECT 'order_items', count(*) FROM lakehouse.order_items
        UNION ALL SELECT 'products', count(*) FROM lakehouse.products
        UNION ALL SELECT 'customers', count(*) FROM lakehouse.customers
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: how many versions did that make?

    Version 4 was the restore in 3.4. Three new tables: three versions, or one?

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT snapshot_id, changes
        FROM lakehouse.snapshots()
        WHERE snapshot_id >= 4
        ORDER BY snapshot_id
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: the marts, with the same rules as the warehouse

    The same joins and the same rule (`completed` only) as in 2.2, reading `lakehouse` instead of `warehouse`. To keep it short there is no staging layer, and the views go into the default schema, `main`.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        CREATE OR REPLACE VIEW lakehouse.main.fct_sales AS
        SELECT o.orderID AS order_id, o.orderDate AS order_date, o.channel, c.city, p.category,
               p.productName AS product_name, i.quantity, i.lineTotal AS line_total
        FROM lakehouse.main.orders o
        JOIN lakehouse.main.order_items i USING (orderID)
        JOIN lakehouse.main.products    p USING (productID)
        JOIN lakehouse.main.customers   c USING (customerID)
        WHERE o.status = 'completed';

        CREATE OR REPLACE VIEW lakehouse.main.revenue_by_category AS
        SELECT category, count(DISTINCT order_id) AS orders, sum(line_total) AS revenue
        FROM lakehouse.main.fct_sales
        GROUP BY category
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: warehouse vs lakehouse, category by category

    One query reads both. Look at `difference`.

    ///
    """)
    return


@app.cell
def _(duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT category, w.revenue AS warehouse_revenue, l.revenue AS lakehouse_revenue,
               w.revenue - l.revenue AS difference
        FROM warehouse.marts.revenue_by_category w
        FULL JOIN lakehouse.main.revenue_by_category l USING (category)
        ORDER BY warehouse_revenue DESC
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The same four tables, the same rules, the same revenue: **157,078.41** in both, and no category differs. Three tables loaded in one transaction made **one** version, so nobody could read new order lines next to missing products. For the analyst the SQL is the same in both; what differs is where the data lives: inside one database file (`warehouse.duckdb`), or in open Parquet files plus a catalog.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 4. In the cloud, you pay for what a query reads

    Cloud warehouses keep the data in cheap storage and rent the computers that run queries separately ("Snowflake separates storage and compute"). BigQuery's on-demand price is charged **per TiB a query reads**. How much does a query read? Each Parquet file's footer knows the size of every column (Lecture 8):
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["cloud"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: bytes per column, from the Parquet footers

    Which columns are the expensive ones?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT path_in_schema AS column_name, sum(total_compressed_size) AS bytes
        FROM parquet_metadata('{FILES}/lake/*/data_0.parquet')
        GROUP BY column_name
        ORDER BY bytes DESC
        """,
        engine=duck_db
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: SELECT * vs the two columns a report needs

    The monthly report needs only `status` and `orderTotal`. What share of the bytes is that?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        SELECT sum(total_compressed_size) AS select_star_bytes,
               sum(total_compressed_size) FILTER (WHERE path_in_schema IN ('status', 'ordertotal')) AS report_bytes,
               round(100.0 * report_bytes / select_star_bytes, 1) AS report_pct
        FROM parquet_metadata('{FILES}/lake/*/data_0.parquet')
        """,
        engine=duck_db
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["bytes_read"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The monthly report needs `status` and `orderTotal` (the month is in the folder name): **21%** (4,400 of 20,653 bytes) of the bytes of `SELECT *`. On 20 kB it costs nothing; on a 10 TB table it is the difference between paying for 2 TB and for 10 TB, for the same answer.

    **Trap:** `LIMIT` doesn't make it cheaper. BigQuery: *"Applying a LIMIT clause to a SELECT \* query does not affect the amount of data read."* Name the columns; filter on the partition column.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 5. The modern data stack, and data tests
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["platform"])
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["dbt_project"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - **Ingest** tools copy tables from sources into the warehouse or lake (Part 2's `raw`).
    - **dbt** keeps the transformations as SQL `SELECT` files: "You write simple SQL select statements, and dbt handles the heavy lifting by creating modular, maintainable data models". It is Lecture 10's views, kept in files, in order, with tests.
    - **Medallion** layers (bronze → silver → gold) are the same idea under another name: raw → staging → marts.

    **A data test is a query that returns the bad rows (or, for a reconciliation, a difference); nothing bad = pass.** The same four tests on the lake (with the double load) and on the lakehouse:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | DuckDB: four data tests, on the lake and on the lakehouse

    Each column counts the rows that break one rule (duplicate ids, missing customer, unknown status), or the difference from the source's revenue. 0 = pass. Which place passes?

    ///
    """)
    return


@app.cell
def _(FILES, duck_db, mo):
    _df = mo.sql(
        f"""
        -- DuckDB
        WITH checks AS (
            SELECT 'lake' AS place, * FROM read_parquet('{FILES}/lake/*/*.parquet', hive_partitioning = true)
            UNION ALL BY NAME
            SELECT 'lakehouse' AS place, * FROM lakehouse.orders
        )
        SELECT place,
               count(*) - count(DISTINCT orderID)                                           AS unique_orderID,
               count(*) FILTER (WHERE customerID IS NULL)                                   AS not_null_customerID,
               count(*) FILTER (WHERE status NOT IN ('completed', 'returned', 'cancelled')) AS accepted_status,
               sum(orderTotal) FILTER (WHERE status = 'completed')
                 - (SELECT sum(orderTotal) FROM shop.orders WHERE status = 'completed')     AS revenue_vs_source
        FROM checks
        GROUP BY place
        ORDER BY place
        """,
        engine=duck_db
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["data_tests"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The lake fails two tests (86 duplicate orders, revenue 27,875.83 too high); the lakehouse passes all four. In dbt these are `unique`, `not_null`, `accepted_values` in a YAML file, plus a custom test for the reconciliation, and they run **before** anyone sees a dashboard.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 6. Warehouse, lake or lakehouse: which one, and when?

    You have now seen all three. Side by side:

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
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### When to use which

    | If the situation is… | Start with |
    |---|---|
    | dashboards and monthly reports from the shop's tables | a **warehouse** |
    | a small company with one database and a few reports | **none yet**: views in PostgreSQL (Lecture 10) may be enough |
    | years of logs, images or raw exports, "we may need them later" | a **lake** |
    | big tables that SQL, Python and machine learning all read, and that get corrected | a **lakehouse** |
    | files already in a lake, and reports that keep going wrong | a **lakehouse**: add a table format to the tables that matter |

    **Don't count on a primary key to stop duplicates.** The shop's PostgreSQL refuses a second order 1542. Snowflake (standard tables), BigQuery and Databricks let you *declare* a primary key but **don't enforce** it. That is why Part 5 tests for duplicates.

    The borders are blurring: Snowflake and BigQuery can also read Iceberg tables, and many companies use a lake *and* a warehouse. So ask less "which one is it?" and more "how is it loaded, and as of when?"
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 7. The one idea to leave the room with

    | Where | What protects the number |
    |---|---|
    | changing data (Lecture 10) | a transaction: all or nothing; check before `COMMIT` |
    | a report of several queries (Lecture 10) | one `REPEATABLE READ` transaction |
    | defining a number | a view, written once; in layers raw → staging → marts |
    | a copy for analysis (materialized view, warehouse, extract) | know **as of when** (`loaded_at`) |
    | files (a lake) | a table format with transactions (a lakehouse) |
    | before a dashboard | data tests, and a total you already know |

    > **A number is only as good as the way it got there.** Change data in transactions, define numbers once in views, know as of when a copy is, give files a `COMMIT`, and test the data before anyone sees a dashboard.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["summary"])
    return


if __name__ == "__main__":
    app.run()
