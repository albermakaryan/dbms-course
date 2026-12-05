import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell
def _():
    from datetime import datetime, timezone
    from pathlib import Path
    from pprint import pprint

    import duckdb
    import marimo as mo
    import polars as pl
    from bson import json_util

    from setup.load_data import SetupError, connect, read_settings, reset_and_load

    HERE = Path(__file__).resolve().parent
    return (
        HERE,
        SetupError,
        connect,
        datetime,
        duckdb,
        json_util,
        mo,
        pl,
        pprint,
        read_settings,
        reset_and_load,
        timezone,
    )


@app.cell
def _(SetupError, connect, mo, read_settings, reset_and_load):
    # Setup: check .env and the login, then fill your database with the shop's data (data/).
    # Re-run this cell whenever you want the data fresh.
    try:
        settings = read_settings()
        mongo_client = connect(settings)
        print(f"✓ logged in as {settings['MONGODB_USERNAME']}, MongoDB {mongo_client.server_info()['version']}")
        mongo_db = reset_and_load(mongo_client, settings["MONGODB_DB"])
    except SetupError as setup_error:
        mo.stop(True, mo.md(f"**✗ Setup problem:** {setup_error}"))
    print(f"✓ database '{mongo_db.name}' loaded: "
          + ", ".join(f"{name} {mongo_db[name].count_documents({})}" for name in ["orders", "products", "customers"]))
    return (mongo_db,)


@app.cell
def _(mo):
    mo.md(r"""
    # Explore the shop's data

    Every cell below works: run it, change it, copy what you need into `queries/` and `scripts/`.
    `as_table(...)` turns an aggregation's result into a polars table.
    """)
    return


@app.cell
def _(pl):
    def as_table(documents):
        """An aggregation's result (a list of documents) as a polars table."""
        return pl.DataFrame(list(documents), infer_schema_length=None)

    return (as_table,)


@app.cell
def _(mo):
    mo.md(r"""
    ## 1. One document: what does an order look like?
    """)
    return


@app.cell
def _(mongo_db, pprint):
    # one in-store order and one online order: compare their fields and the types of their values
    pprint(mongo_db.orders.find_one({"channel": "in_store"}))
    print()
    pprint(mongo_db.orders.find_one({"channel": "online"}))
    return


@app.cell
def _(mongo_db):
    # count_documents takes a filter, like WHERE
    print("all orders:             ", mongo_db.orders.count_documents({}))
    print("online:                 ", mongo_db.orders.count_documents({"channel": "online"}))
    print("online and completed:   ", mongo_db.orders.count_documents({"channel": "online", "status": "completed"}))
    print("bought something > 1000:", mongo_db.orders.count_documents({"items.lineTotal": {"$gt": 1000}}))
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 2. Group: `$group` is GROUP BY

    Revenue per payment method, summed twice: from `orderTotal` as it is stored, and after `$toDouble`.
    Why are the two columns different?
    """)
    return


@app.cell
def _(as_table, mongo_db):
    as_table(mongo_db.orders.aggregate([
        {"$group": {
            "_id": "$paymentMethod",
            "orders": {"$sum": 1},
            "revenue_as_stored": {"$sum": "$orderTotal"},
            "revenue_toDouble": {"$sum": {"$toDouble": "$orderTotal"}},
        }},
        {"$sort": {"revenue_toDouble": -1}},
    ]))
    return


@app.cell
def _(as_table, mongo_db):
    # $type: which BSON type a field has ("missing" = the field isn't there at all)
    as_table(mongo_db.orders.aggregate([
        {"$group": {"_id": {"channel": "$channel", "employee_type": {"$type": "$employee"}},
                    "orders": {"$sum": 1}}},
        {"$sort": {"_id.channel": 1, "orders": -1}},
    ]))
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 3. Order lines: `$unwind` makes one document per element of `items`
    """)
    return


@app.cell
def _(as_table, mongo_db):
    # the 5 products sold most often (in units), over all orders
    as_table(mongo_db.orders.aggregate([
        {"$unwind": "$items"},
        {"$group": {"_id": "$items.product",
                    "units": {"$sum": "$items.quantity"},
                    "order_lines": {"$sum": 1},
                    "revenue": {"$sum": "$items.lineTotal"}}},
        {"$sort": {"units": -1}},
        {"$limit": 5},
    ]))
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 4. Join: `$lookup` brings documents from another collection

    `$lookup` always returns a list (`as`), even for one match: `$unwind` it to get one document.
    `$project` picks and renames fields, like the SELECT list.
    """)
    return


@app.cell
def _(as_table, mongo_db):
    # the first 5 orders, each with its customer's e-mail address from customers
    as_table(mongo_db.orders.aggregate([
        {"$sort": {"orderID": 1}},
        {"$limit": 5},
        {"$lookup": {"from": "customers", "localField": "customer.customerID",
                     "foreignField": "_id", "as": "customer_doc"}},
        {"$unwind": "$customer_doc"},
        {"$project": {"_id": 0, "orderID": 1, "customer": "$customer.name", "email": "$customer_doc.email"}},
    ]))
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 5. Filters from Python: values as data

    The dates are Python `datetime`s and the channels a Python list, put into the `$match` dict as values:
    the pipeline is never built as text. This is how `scripts/extract.py` filters.
    Only `in_store` orders come back: where are December's online orders? (Look at `orderDate` in section 1.)
    """)
    return


@app.cell
def _(datetime, mongo_db, timezone):
    december = {"$match": {
        "orderDate": {"$gte": datetime(2024, 12, 1, tzinfo=timezone.utc),
                      "$lt": datetime(2025, 1, 1, tzinfo=timezone.utc)},
        "channel": {"$in": ["in_store", "online"]},
    }}
    for _document in mongo_db.orders.aggregate([
        december,
        {"$group": {"_id": "$channel", "orders": {"$sum": 1}}},
    ]):
        print(_document)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 6. Run a query file from `queries/`

    The same code works in `scripts/run_checks.py`. A file whose pipeline is still `[]` returns every document:
    only the first 5 are printed.
    """)
    return


@app.cell
def _(HERE, json_util, mongo_db):
    query = json_util.loads((HERE / "queries" / "checks" / "1_orders_by_channel_status.json").read_text(encoding="utf-8"))
    print(query["question"], "->", query["collection"], query["pipeline"])
    for _number, _document in enumerate(mongo_db[query["collection"]].aggregate(query["pipeline"])):
        if _number == 5:
            break
        print(_document)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## 7. After the extract: DuckDB on the Parquet file

    Runs once `uv run python main.py` has written `results/raw/order_lines.parquet`. The file name is passed as a parameter (`$parquet_file`), like the filters in section 5.
    """)
    return


@app.cell
def _(HERE, duckdb, mo, pl):
    parquet_file = HERE / "results" / "raw" / "order_lines.parquet"
    mo.stop(not parquet_file.exists(),
            mo.md("No `results/raw/order_lines.parquet` yet: run `uv run python main.py` first (step 2)."))
    duckdb_connection = duckdb.connect()
    answer = duckdb_connection.sql("""
        SELECT status,
               count(*)                 AS order_lines,
               count(DISTINCT orderID)  AS orders,
               round(sum(lineTotal), 2) AS revenue
        FROM read_parquet($parquet_file)
        GROUP BY status
        ORDER BY revenue DESC
    """, params={"parquet_file": str(parquet_file)})
    pl.DataFrame(answer.fetchall(), schema=answer.columns, orient="row")
    return


@app.cell
def _():
    return


@app.cell
def _():
    return


@app.cell
def _():
    return


@app.cell
def _():
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
