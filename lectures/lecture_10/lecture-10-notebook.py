import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lecture 10 — Numbers you can trust: transactions and views

    Inside the shop's database: change data **safely** (transactions) and give every number **one definition** (views). Lecture 11 takes the data out of the database: warehouse, lake, lakehouse, cloud and data tests.

    - **PostgreSQL**: the shop's database `lecture10`. The notebook rebuilds it at the start (`setup.sh`), so every run starts from the same data. Connection: `LECTURE10_DSN`, default `postgresql://postgres:postgres@localhost:5432/lecture10`.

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
        **Transactions (Part 1)**

        - **Transaction**: a group of statements that is saved all together or not at all.
        - **BEGIN / COMMIT / ROLLBACK**: start a transaction / save all its changes / undo all its changes.
        - **Autocommit**: every statement is its own transaction and is saved at once (psql's default).
        - **Constraint**: a rule on a table's data that the database enforces (`CHECK`, `NOT NULL`, `PRIMARY KEY`, `REFERENCES`); a change that breaks it fails with an error.
        - **Isolation level**: which moment of the data your queries see. **Read Committed** (PostgreSQL's default): each query its own moment. **Repeatable Read**: one moment for the whole transaction.
        - **ACID**: atomicity, consistency, isolation, durability: the four promises of a transaction (1.5).

        **Views (Part 2)**

        - **View**: a saved query with a name. You read it like a table; it runs its query each time, so it is always current and stores no rows.
        - **Snapshot**: the data as of one moment: what a materialized view stores.
        - **Materialized view**: a view whose result is stored like a table: fast to read, but only as current as its last `REFRESH MATERIALIZED VIEW`.
        - **Dependency**: one object built on another (a view on a table). PostgreSQL refuses to drop or change what others depend on.
        - **information_schema**: built-in views that describe the database itself: its tables, columns, and which views use which tables.
        - **Role**: a database user (or group). **Privilege**: a right, such as `SELECT` on a view. **GRANT** gives a privilege to a role; **SET ROLE** acts as another role.
        """),
    })
    return


@app.cell
def _():
    import os
    import shutil
    import subprocess

    import marimo as mo
    import psycopg

    from notebook_tools import diagrams
    from notebook_tools.errors import show_error
    from notebook_tools.tables import table_definitions
    from notebook_tools.transactions import psql_like

    HERE = mo.notebook_dir()                       # the lecture_10/ folder
    PG_DSN = os.environ.get("LECTURE10_DSN", "postgresql://postgres:postgres@localhost:5432/lecture10")
    DIAGRAMS = diagrams.render_all(HERE / "diagrams")
    return (
        DIAGRAMS,
        HERE,
        PG_DSN,
        mo,
        os,
        psql_like,
        psycopg,
        show_error,
        shutil,
        subprocess,
        table_definitions,
    )


@app.cell
def _(HERE, PG_DSN, os, subprocess):
    # Part 0: rebuild the lecture10 database
    _setup = subprocess.run(["bash", str(HERE / "setup.sh")], env={**os.environ, "LECTURE10_DSN": PG_DSN},
                            capture_output=True, text=True)
    print(_setup.stdout[-200:] or _setup.stderr[-400:])
    setup_done = _setup.returncode == 0
    setup_done
    return (setup_done,)


@app.cell
def _(PG_DSN, psql_like, psycopg, setup_done):
    # The two connections for the SQL cells:
    #   analyst:   the analyst's psql window on the shop's database (all PostgreSQL cells)
    #   colleague: a colleague's window, for the cells where someone else changes data at the same time
    # autocommit=True behaves like psql: every statement is saved at once, unless we type BEGIN.
    # psql_like: marimo would send COMMIT after every SQL cell; this way only the COMMIT or ROLLBACK we type counts.
    assert setup_done, "setup.sh failed: is PostgreSQL running, and LECTURE10_DSN right?"
    analyst = psql_like(psycopg.connect(PG_DSN, autocommit=True, application_name="analyst"))
    colleague = psql_like(psycopg.connect(PG_DSN, autocommit=True, application_name="colleague"))
    return analyst, colleague


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **How to read the SQL cells:** one statement per cell, run top to bottom. The first line says where it runs: **PostgreSQL (analyst)**, your own psql window on the shop's database; **PostgreSQL (colleague)**, someone else's window, used when another person changes data at the same time. The box above each cell says what it does and what to look for; the answer comes after the demo. A few statements fail **on purpose**: those cells are Python, `show_error(connection, SQL)`, which runs the SQL and shows the error in a red box, exactly as psql would print it. Cells that change data print the changed rows (`RETURNING`), where psql would print `INSERT 0 1` or `UPDATE 37`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The shop's tables.** Open one to see its columns and its rules (`PRIMARY KEY`, `REFERENCES`, `CHECK`, `NOT NULL`), as `steps/00-setup.sql` created them:
    """)
    return


@app.cell(hide_code=True)
def _(HERE, table_definitions):
    table_definitions(HERE / "steps" / "00-setup.sql")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: count the orders and the completed revenue

    `count(*)` counts every order; `sum(orderTotal) FILTER (WHERE status = 'completed')` adds up only the completed ones. Expect **600** orders and **157,078.41**: the numbers every demo starts from.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM orders
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. Safe changes: transactions

    ### 1.1 One sale = one transaction

    Customer 3 buys a ThinkPad X1 Carbon (product 1). One sale is **three writes**: the order header, the order line, one laptop less in stock. They must be saved **all or none**. `BEGIN` starts a transaction: nothing is final until `COMMIT`, and `ROLLBACK` undoes everything since `BEGIN`.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["transaction"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction

    From now on nothing is saved until `COMMIT`; `ROLLBACK` undoes everything since this `BEGIN`.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: write 1 of 3, the order header

    Order 1601, customer 3, 1,250.00. Pending: only the analyst's own connection can see it.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        INSERT INTO orders VALUES (1601, 3, 1, '2024-12-31', '18:00', 'in_store', 'card', 'completed', NULL, NULL, 1250.00)
        RETURNING orderID, orderTotal
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: write 2 of 3, the order line

    One ThinkPad at 1,250.00, also pending.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        INSERT INTO order_items VALUES (1601, 1, 1, 1250.00, 0, 1250.00)
        RETURNING *
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: write 3 of 3, take one off the stock (fails on purpose)

    The stock is **0**, and the table says `CHECK (stockQuantity >= 0)`: -1 is not allowed, so PostgreSQL refuses the `UPDATE`. The `DETAIL` shows the row it would have stored (stock **-1**). Inside a transaction, one error spoils the whole transaction: only `ROLLBACK` gets you out.

    ///
    """)
    return


@app.cell
def _(analyst, show_error):
    show_error(analyst, """
        -- PostgreSQL (analyst)
        UPDATE products SET stockQuantity = stockQuantity - 1 WHERE productID = 1
        RETURNING productName, stockQuantity
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Why?** `products_stockquantity_check` is the name PostgreSQL gave the `CHECK` on `stockQuantity`. The `DETAIL` row lists the columns in table order, so the 7th value, **-1**, is `stockQuantity`. Open the table:
    """)
    return


@app.cell(hide_code=True)
def _(HERE, table_definitions):
    table_definitions(HERE / "steps" / "00-setup.sql", ["products"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: end the failed transaction

    Undoes writes 1 and 2 as well.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: the revenue report again

    Is anything of the half sale left?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT count(*) AS orders, sum(orderTotal) FILTER (WHERE status = 'completed') AS completed_revenue
        FROM orders
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Still **600** orders and **157,078.41**: nothing of the half sale is left. All or nothing.

    ### 1.2 Habit: BEGIN → change → check → decide

    Task: raise **Audio** prices by 10%. Count the rows the `UPDATE` returns.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["safety_net"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction (the safety net)

    Every change from here on can still be undone.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: raise Audio prices by 10%, forgetting the WHERE

    No `WHERE`, so it changes **every** product. Count the rows `RETURNING` shows: **37**, not 4 (psql would print `UPDATE 37`). The ThinkPad is now 1,375.00.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        UPDATE products SET price = price * 1.10
        RETURNING productID, productName, category, price
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: undo the mistake

    All 37 prices go back. Nobody else ever saw them.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    37 rows changed when there are 4 Audio products: the `WHERE` was missing. `ROLLBACK`, and it never happened. With `WHERE category = 'Audio'` it changes 4 rows: check them, then `COMMIT`.

    **Habit:** before any `UPDATE` or `DELETE` on real data, type `BEGIN`. Read the row count, look at the result, then `COMMIT` or `ROLLBACK`.

    ### 1.3 A report of several queries

    The analyst runs a report in two queries: the total, then revenue per channel. Between them, a colleague saves an online sale of 1,100.00.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: report query 1, the total

    The analyst's first query: the completed revenue. Note the number.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT sum(orderTotal) AS completed_revenue FROM orders WHERE status = 'completed'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Colleague: a new online sale, saved at once

    Order 1601, online (no employee), 1,100.00. B is in autocommit, so it is committed immediately.

    ///
    """)
    return


@app.cell
def _(colleague, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (colleague)
        INSERT INTO orders VALUES (1601, 3, NULL, '2024-12-31', '20:00', 'online', 'card', 'completed', NULL, NULL, 1100.00)
        RETURNING orderID, orderTotal
        """,
        engine=colleague
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: report query 2, revenue per channel

    Do in-store + online add up to the total from query 1?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT channel, sum(orderTotal) AS revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY channel
        ORDER BY channel
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: clean up

    Removes the test sale: back to 600 orders.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst): clean up, back to 600 orders
        DELETE FROM orders WHERE orderID = 1601
        """,
        engine=analyst
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["report_moment"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    100,222.48 + 57,955.93 = **158,178.41**, but the total said **157,078.41**: by default (Read Committed) each query sees what was committed when *it* started.

    **Habit:** run a report of several queries as one transaction, `BEGIN ISOLATION LEVEL REPEATABLE READ; … COMMIT;`: all its queries see one moment, so the parts add up to the total (try it in two psql windows: `steps/02-two-windows.sql`).

    ### 1.4 Python opens a transaction for you

    psql saves each statement at once. A **default** psycopg connection does the opposite: "by default, any database operation will start a new transaction", and nothing is saved until `commit()` (SQLAlchemy, which pandas' `to_sql` uses, too). Ten Flip 6 speakers (product 27, 3 in stock) arrive; a Python script records them. These cells are **Python on purpose**: they are the script.
    """)
    return


@app.cell
def _(PG_DSN, psycopg):
    _script_conn = psycopg.connect(PG_DSN)                                    # the default: autocommit off
    _script_conn.execute("UPDATE products SET stockQuantity = stockQuantity + 10 WHERE productID = 27")
    _script_conn.close()                                                      # no commit() first
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: after close() without commit()

    Did the +10 arrive?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT stockQuantity FROM products WHERE productID = 27
        """,
        engine=analyst
    )
    return


@app.cell
def _(PG_DSN, psycopg):
    with psycopg.connect(PG_DSN) as _script_conn:                             # commits at the end of the block
        _script_conn.execute("UPDATE products SET stockQuantity = stockQuantity + 10 WHERE productID = 27")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: after the with block

    And now?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT stockQuantity FROM products WHERE productID = 27
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: clean up

    Back to 3 in stock.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst): clean up, 3 in stock again
        UPDATE products SET stockQuantity = 3 WHERE productID = 27
        """,
        engine=analyst
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["python_tx"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - Closing without `commit()` threw the restock away (still **3**), with no error. The `with` block committed it (**13**).
    - While such a transaction is open it holds the rows it changed: other people's queries **wait**. "My query hangs" usually means someone's notebook or SQL client left a transaction open.

    **Habit:** in Python, make changes inside `with psycopg.connect(...) as conn:` (or call `commit()`), and close connections you no longer need.

    ### 1.5 ACID: the four promises of a transaction

    The classic definitions (the acronym was coined in 1983 by Andreas Reuter and Theo Härder; wording from Wikipedia, *ACID*):

    - **Atomicity** "guarantees that each transaction is treated as a single "unit", which either succeeds completely or fails completely."
    - **Consistency** "ensures that a transaction can only bring the database from one consistent state to another, preserving database invariants" (the rules: constraints, cascades, triggers).
    - **Isolation** "ensures that concurrent execution of transactions leaves the database in the same state that would have been obtained if the transactions were executed sequentially."
    - **Durability** "guarantees that once a transaction has been committed, it will remain committed even in the case of a system failure (e.g., power outage or crash)."

    In plain words, and where this lecture showed it:

    | | the promise | seen in |
    |---|---|---|
    | **A**tomicity | all or nothing | 1.1, 1.2: `ROLLBACK` undid everything since `BEGIN` |
    | **C**onsistency | the declared rules still hold | 1.1: the `CHECK` on stock |
    | **I**solation | running at once, as if one after the other | 1.3: the problem (each query sees its own moment); `REPEATABLE READ` is the fix |
    | **D**urability | committed = kept, even after a crash | not demoed |
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["acid"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 2. Views: one definition of a number

    ### 2.1 Three analysts, three "revenue 2024"

    Three analysts are asked for "revenue 2024". Each writes a reasonable query:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    SELECT o.orderID,
           o.orderDate,
           date_trunc('month', o.orderDate)::date AS month,
           o.channel,
           c.city,
           c.firstName || ' ' || c.lastName       AS customer,
           o.orderTotal
    FROM orders o
    JOIN customers c USING (customerID)
    WHERE o.status = 'completed'/// details | Analyst: analyst 1: revenue = every order

    Adds up every order. Which statuses does that include?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT sum(orderTotal) AS revenue FROM orders
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: analyst 2: revenue = completed orders

    Only completed orders. Bigger or smaller than analyst 1's?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT sum(orderTotal) AS revenue FROM orders WHERE status = 'completed'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: analyst 3: completed orders, joined to employees

    Completed orders, joined to the employee who served them (to show names later). Does the join keep every order?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT sum(o.orderTotal) AS revenue
        FROM orders o JOIN employees e USING (employeeID)
        WHERE o.status = 'completed'
        """,
        engine=analyst
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["three_revenues"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Three numbers: **177,770.91** (all orders, with returned and cancelled), **157,078.41** (completed only) and **100,222.48** (an `INNER JOIN` that dropped every online order: nobody served them, Lecture 4). No errors. Which one goes to the manager? Write the definition **once**.

    ### 2.2 `CREATE VIEW`: write the definition once

    A **view** is a saved query with a name. You read it like a table; it stores the query, not the rows, so every read runs the query on the current data.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["layers"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: define "sales" once, as a view

    The agreed definition: completed orders, with the customer's city and name. Nothing is copied: PostgreSQL stores only the query.

    ///
    """)
    return


@app.cell(hide_code=True)
def _(analyst, mo):
    _df = mo.sql(
        f"""
        with temp_table as (
            SELECT o.orderID,
               o.orderDate,
               date_trunc('month', o.orderDate)::date AS month,
               o.channel,
               c.city,
               c.firstName || ' ' || c.lastName       AS customer,
               o.orderTotal
        FROM orders o
        JOIN customers c USING (customerID)
        WHERE o.status = 'completed'
        )

        select sum(ordertotal) from temp_table
        """,
        engine=analyst
    )
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        CREATE OR REPLACE VIEW sales AS
        SELECT o.orderID,
               o.orderDate,
               date_trunc('month', o.orderDate)::date AS month,
               o.channel,
               c.city,
               c.firstName || ' ' || c.lastName       AS customer,
               o.orderTotal
        FROM orders o
        JOIN customers c USING (customerID)
        WHERE o.status = 'completed'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(analyst, mo):
    _df = mo.sql(
        f"""
        select * from sales
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: use the view like a table

    How many sales, and how much revenue?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT count(*) AS orders, sum(orderTotal) AS revenue FROM sales
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: revenue per city, from the view

    Any report can now start `FROM sales`, with no `WHERE status` to forget.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT city, count(*) AS orders, sum(orderTotal) AS revenue
        FROM sales
        GROUP BY city
        ORDER BY revenue DESC
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **529** sales, **157,078.41**: the completed revenue, now with one name. Everyone who writes `FROM sales` gets the same number.

    ### 2.3 Views on views: raw → clean → report
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: a view on a view

    Monthly revenue, built on `sales`, not on `orders`: it inherits the definition of a sale.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        CREATE VIEW monthly_revenue AS
        SELECT month, count(*) AS orders, sum(orderTotal) AS revenue
        FROM sales
        GROUP BY month
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: the last three months

    December, November, October.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT * FROM monthly_revenue ORDER BY month DESC LIMIT 3
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    December 74 orders / 27,875.83, November 66 / 15,381.65, October 37 / 10,956.11. The chain **orders (raw) → sales (clean) → monthly_revenue (report)** comes back in Lecture 11, as the warehouse's layers and in dbt.

    ### 2.4 A view protects what it depends on

    Which views are built on `sales`? PostgreSQL keeps a list:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: which views are built on `sales`?

    `information_schema` describes the database itself. Before you change something, ask who depends on it.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT view_name, table_name
        FROM information_schema.view_table_usage
        WHERE table_name = 'sales'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    So what happens if someone tries to drop `sales`, or a column it uses?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: try to drop the view (fails on purpose)

    Read the `DETAIL` line: it names who depends on `sales`.

    ///
    """)
    return


@app.cell
def _(analyst, show_error):
    show_error(analyst, """
        -- PostgreSQL (analyst)
        DROP VIEW sales
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: try to drop a column the view uses (fails on purpose)

    `sales` uses `orders.channel`. Will PostgreSQL allow it?

    ///
    """)
    return


@app.cell
def _(analyst, show_error):
    show_error(analyst, """
        -- PostgreSQL (analyst)
        ALTER TABLE orders DROP COLUMN channel
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Both refused, and nothing is dropped: nobody can break your report by accident.

    **The way the HINT suggests: `DROP ... CASCADE`.** It drops the view **and everything built on it**. Inside a transaction, so we can look and then undo it. psql would print:

    ```text
    NOTICE:  drop cascades to view monthly_revenue
    DROP VIEW
    ```
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction (the safety net)

    So the `CASCADE` can be undone.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: drop the view, and everything built on it

    This time it works. What else went with it?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        DROP VIEW sales CASCADE
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: which views are left?

    Count them.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT table_name AS view_name
        FROM information_schema.views
        WHERE table_schema = 'public'
        ORDER BY view_name
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: undo the drop

    Both views come back.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **No views left**: `CASCADE` dropped `sales` and `monthly_revenue`, and anyone's report on `monthly_revenue` would now fail. `ALTER TABLE orders DROP COLUMN channel CASCADE` would do the same (psql: `drop cascades to 2 other objects`). **`CASCADE` is never the quick fix for this error:** read the `DETAIL` first.

    ### 2.5 Trap: `SELECT *` in a view is frozen

    A view on `products` with `SELECT *`; then the table gets a new column. Does the view show it? (All inside one transaction: in PostgreSQL even `CREATE` and `ALTER` can be rolled back.)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction

    Everything up to `ROLLBACK` is a try-out.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: a view with SELECT *

    Looks like it means "every column, always".

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        CREATE VIEW product_list AS SELECT * FROM products
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: add a column to the table

    Every product gets `warrantymonths = 24`.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ALTER TABLE products ADD COLUMN warrantyMonths INT DEFAULT 24
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: the table

    Look for the last column.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT * FROM products WHERE productID = 1
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: the view

    Same row, through the view. Same columns?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT * FROM product_list WHERE productID = 1
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: undo all three

    The view, the column: gone.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The table has `warrantymonths`, the view doesn't: the `*` became a fixed column list when the view was created. **Name the columns in a view.**

    ### 2.6 Materialized view: fast, but a snapshot

    A **materialized view** runs the query once and stores the result. We create one, make a sale, and compare it with the ordinary view. All inside one transaction, so `ROLLBACK` cleans up.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction

    The materialized view, the sale and the refresh will all be undone at the end.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: store the result of monthly_revenue

    The query runs now, once; its result is stored like a table.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        CREATE MATERIALIZED VIEW monthly_revenue_saved AS SELECT * FROM monthly_revenue
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: who stores rows on disk?

    `pg_class` lists every table and view; `pg_relation_size` is the space its rows take on disk (Lecture 7: 8 kB pages). Which of the four store any data?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT relname AS name,
               CASE relkind WHEN 'r' THEN 'table' WHEN 'v' THEN 'view' WHEN 'm' THEN 'materialized view' END AS kind,
               pg_relation_size(oid) AS bytes_on_disk
        FROM pg_class
        WHERE relname IN ('orders', 'sales', 'monthly_revenue', 'monthly_revenue_saved')
        ORDER BY bytes_on_disk DESC, name
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: a new December sale

    1,100.00, in December.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        INSERT INTO orders VALUES (1601, 3, NULL, '2024-12-31', '20:00', 'online', 'card', 'completed', NULL, NULL, 1100.00)
        RETURNING orderID, orderTotal
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: December: view vs materialized view

    Do they agree?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT 'view' AS source, revenue FROM monthly_revenue WHERE month = '2024-12-01'
        UNION ALL
        SELECT 'materialized', revenue FROM monthly_revenue_saved WHERE month = '2024-12-01'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: refresh the stored result

    Runs the query again and replaces the stored rows.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        REFRESH MATERIALIZED VIEW monthly_revenue_saved
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: compare again

    And now?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT 'view' AS source, revenue FROM monthly_revenue WHERE month = '2024-12-01'
        UNION ALL
        SELECT 'materialized', revenue FROM monthly_revenue_saved WHERE month = '2024-12-01'
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: undo it all

    The sale and the materialized view are gone; back to 600 orders.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **On disk:** the two views take **0 bytes**: they store only their query. The materialized view takes **8,192 bytes**, one 8 kB page holding its 12 rows, like a small table (`orders`: 65,536 bytes, 8 pages). That stored copy is why it is fast, and why it can be out of date:

    Before `REFRESH` the materialized view says **27,875.83** for December while the real number is **28,975.83**, with no warning; after `REFRESH` both say 28,975.83. Every stored result has this question: *as of when?*

    ### 2.7 Analysts get views, not tables

    A role (a database user) that may read the two views and nothing else. Again inside a transaction: `ROLLBACK` removes the role and puts us back as ourselves.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: start a transaction

    Roles belong to the whole server; this one won't outlive the transaction.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        BEGIN
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: create an analyst role

    A new database user, with no rights yet.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        CREATE ROLE course_analyst
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: let the analyst read the two views

    Only the views. Nothing on `orders` or `customers`.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        GRANT SELECT ON sales, monthly_revenue TO course_analyst
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: act as the analyst

    From now on PostgreSQL checks every query as if `course_analyst` had logged in.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SET ROLE course_analyst
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: (as course_analyst) read the view

    Does it work, although the view reads `orders` and `customers`?

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT count(*) FROM sales
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: (as course_analyst) what may I read?

    `has_table_privilege` answers without trying.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        SELECT current_user,
               has_table_privilege('sales', 'SELECT')  AS can_read_sales,
               has_table_privilege('orders', 'SELECT') AS can_read_orders
        """,
        engine=analyst
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst (as course_analyst): read the table directly (fails on purpose)

    What does PostgreSQL say?

    ///
    """)
    return


@app.cell
def _(analyst, show_error):
    show_error(analyst, """
        -- PostgreSQL (analyst)
        SELECT count(*) FROM orders
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    /// details | Analyst: end the transaction

    The error aborted the transaction (Part 1); `ROLLBACK` ends it, drops the role and makes us ourselves again.

    ///
    """)
    return


@app.cell
def _(analyst, mo):
    _df = mo.sql(
        f"""
        -- PostgreSQL (analyst)
        ROLLBACK
        """,
        engine=analyst
    )
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["view_access"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The analyst reads `sales` (529) but gets `permission denied for table orders`: a view reads its tables with its **owner's** rights. Companies give analysts exactly this: the agreed views, read-only.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---
    ## 3. The one idea to leave the room with

    | Where | What protects the number |
    |---|---|
    | changing data | a transaction: all or nothing; check before `COMMIT` |
    | a report of several queries | one `REPEATABLE READ` transaction |
    | defining a number | a view, written once; views on views: raw → clean → report |
    | a stored result (materialized view) | know **as of when** it was refreshed |

    > **A number is only as good as the way it got there.** Change data in transactions, define numbers once in views, and ask of every stored result: as of when?

    **Next, Lecture 11:** the data leaves the shop's database: a copy for analysis, a warehouse, a lake and a lakehouse, the cloud, and data tests.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["summary"])
    return


if __name__ == "__main__":
    app.run()
