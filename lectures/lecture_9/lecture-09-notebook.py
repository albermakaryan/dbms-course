import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lecture 9 — Introduction to MongoDB, for analysts

    You know SQL and PostgreSQL. This notebook shows MongoDB **next to SQL**: the same shop data, the same question, asked both ways. The focus is reading and analysing data, the work an analyst does; writing data is covered briefly at the end.

    - **SQL** runs in DuckDB inside this notebook (Lecture 8), on the shop's tables (`data/*.csv`, all of 2024). The SQL is the same as you'd type in PostgreSQL.
    - **MongoDB** runs on a free MongoDB Atlas cluster. Fill in `.env` first (see `lecture-09-demo.md`). The notebook uses one database, `shop_demo`, and **empties it at the start**.

    | Relational (PostgreSQL) | MongoDB |
    |---|---|
    | database | database |
    | table | **collection** |
    | row | **document** |
    | column | **field** |
    | primary key | `_id` |
    | foreign key + `JOIN` | embedded document, or `$lookup` |
    | `WHERE` | filter: `find({...})` |
    | `GROUP BY` | aggregation pipeline: `$group` |
    | `CREATE VIEW` | a view: a collection defined by a pipeline |
    | `CREATE TABLE` with types | nothing (a validator, if you add one) |

    <small>Source: MongoDB manual, SQL to MongoDB Mapping Chart, https://www.mongodb.com/docs/manual/reference/sql-comparison/</small>
    """)
    return


@app.cell
def _():
    import csv
    import os
    from datetime import datetime, timezone
    from pprint import pprint

    import duckdb
    import marimo as mo
    import pandas as pd
    from bson import json_util
    from bson.decimal128 import Decimal128
    from dotenv import load_dotenv
    from pymongo import MongoClient
    from pymongo.errors import WriteError

    from notebook_tools import diagrams

    HERE = mo.notebook_dir()                       # the lecture_9/ folder
    load_dotenv(HERE / ".env")
    DIAGRAMS = diagrams.render_all(HERE / "diagrams")
    return (
        DIAGRAMS,
        Decimal128,
        HERE,
        MongoClient,
        WriteError,
        csv,
        datetime,
        duckdb,
        json_util,
        mo,
        os,
        pd,
        pprint,
        timezone,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 0. The two sides

    **SQL side:** five tables loaded from the CSV files, money as `DECIMAL(10,2)` like PostgreSQL's `numeric(10,2)`.
    """)
    return


@app.cell
def _(HERE, duckdb):
    duck_db = duckdb.connect()                     # SQL, in memory
    _money = "DECIMAL(10,2)"
    _column_types = {
        "customers": {"moneySpent": _money},
        "employees": {"salary": _money},
        "products": {"price": _money, "cost": _money},
        "orders": {"orderTotal": _money},
        "order_items": {"unitPrice": _money, "lineTotal": _money},
    }
    for _table, _types in _column_types.items():
        duck_db.execute(f"CREATE TABLE {_table} AS SELECT * FROM read_csv(?, types = {_types})",
                        [str(HERE / "data" / f"{_table}.csv")])
        print(f"{_table:12}", duck_db.execute(f"SELECT count(*) FROM {_table}").fetchall()[0][0], "rows")
    return (duck_db,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **MongoDB side:** connect, then delete the database a previous run made, so the class sees MongoDB start from nothing.
    """)
    return


@app.cell
def _(MongoClient, os):
    mongo_client = MongoClient(
        os.environ["MONGODB_URI"],
        username=os.environ["MONGODB_USERNAME"],
        password=os.environ["MONGODB_PASSWORD"],
    )
    print(mongo_client.admin.command("ping"))
    print("server version:", mongo_client.server_info()["version"])
    print("databases:", mongo_client.list_database_names())
    return (mongo_client,)


@app.cell
def _(mongo_client, os):
    MONGO_DB_NAME = os.environ.get("MONGODB_DB") or "shop_demo"
    mongo_client.drop_database(MONGO_DB_NAME)          # the database, with everything in it
    mongo_db = mongo_client[MONGO_DB_NAME]

    print("database:   ", MONGO_DB_NAME)
    print("collections:", mongo_db.list_collection_names())
    return (mongo_db,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. One order: four tables, or one document
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["document"])
    return


@app.cell
def _(duck_db):
    # SQL: the order lives in four tables; reading it back takes JOINs
    print(duck_db.sql("""
        SELECT o.orderID,
               c.firstName || ' ' || c.lastName AS customer, c.city,
               e.firstName || ' ' || e.lastName AS employee,
               p.productName, oi.quantity, oi.lineTotal, o.orderTotal
        FROM orders o
        JOIN customers c        ON c.customerID = o.customerID
        LEFT JOIN employees e   ON e.employeeID = o.employeeID
        JOIN order_items oi     ON oi.orderID = o.orderID
        JOIN products p         ON p.productID = oi.productID
        WHERE o.orderID = 1516
    """))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load the shop's data into MongoDB

    There is no `CREATE TABLE`: a collection appears with its first document.

    - `orders`: from `data/orders.json`, already shaped as documents (each order with a copy of its customer and its lines inside). The file is Extended JSON, the format `mongoexport` writes; `json_util` reads `{"$date": ...}` back as a real date.
    - `products`, `customers`: from the CSV files. **A CSV holds only text**: convert the types in Python before inserting, the job `CREATE TABLE` column types do in SQL.
    """)
    return


@app.cell
def _(HERE, csv, datetime, json_util, mongo_db, timezone):
    print("collections before:", mongo_db.list_collection_names())

    mongo_orders = mongo_db.orders
    order_documents = json_util.loads((HERE / "data" / "orders.json").read_text())
    mongo_orders.insert_many(order_documents)

    mongo_products = mongo_db.products
    with open(HERE / "data" / "products.csv") as _csv_file:
        mongo_products.insert_many([{
            "_id": int(_row["productID"]),                 # our own primary key
            "productName": _row["productName"],
            "category": _row["category"],
            "brand": _row["brand"],
            "price": float(_row["price"]),
            "cost": float(_row["cost"]),
            "stockQuantity": int(_row["stockQuantity"]),
            "isActive": _row["isActive"] == "true",
        } for _row in csv.DictReader(_csv_file)])

    mongo_customers = mongo_db.customers
    with open(HERE / "data" / "customers.csv") as _csv_file:
        mongo_customers.insert_many([{
            "_id": int(_row["customerID"]),
            "firstName": _row["firstName"],
            "lastName": _row["lastName"],
            "email": _row["email"],
            "city": _row["city"],
            "birthDate": datetime.fromisoformat(_row["birthDate"]).replace(tzinfo=timezone.utc),
        } for _row in csv.DictReader(_csv_file)])

    print("collections after: ", sorted(mongo_db.list_collection_names()))
    for _name in ["orders", "products", "customers"]:
        print(f"{_name:10}", mongo_db[_name].count_documents({}), "documents")
    return mongo_customers, mongo_orders, mongo_products


@app.cell
def _(mongo_orders, pprint):
    # The order from Part 1: one document, no JOIN
    pprint(mongo_orders.find_one({"orderID": 1516}, {"_id": 0}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Read: `WHERE` → a filter document

    `find(filter, projection)` = `SELECT projection FROM collection WHERE filter`.

    | SQL | MongoDB filter |
    |---|---|
    | `price = 1100` | `{"price": 1100}` |
    | `price > 700` · `>=` · `<` · `<=` · `<>` | `{"price": {"$gt": 700}}` · `$gte` · `$lt` · `$lte` · `$ne` |
    | `brand IN ('Apple', 'Samsung')` | `{"brand": {"$in": ["Apple", "Samsung"]}}` |
    | `a AND b` | `{"a": ..., "b": ...}` (both conditions in one filter) |
    | `a OR b` | `{"$or": [a, b]}` |
    | `SELECT productName, price` | projection `{"productName": 1, "price": 1, "_id": 0}` |
    | `ORDER BY price DESC LIMIT 5 OFFSET 5` | `.sort("price", -1).skip(5).limit(5)` |
    | `email LIKE '%mail.ru'` | `{"email": {"$regex": "mail\\.ru$"}}` |
    | `SELECT count(*) ... WHERE` | `count_documents(filter)` |

    **The same query in the syntax you'll see online.** MongoDB's documentation, Compass and Stack Overflow answers use **mongosh** (JavaScript). Python needs quotes around every key and `$`-operator, and uses `True`/`None`:

    | mongosh (docs, Compass) | Python (pymongo, this notebook) |
    |---|---|
    | `db.products.find({ price: { $gt: 700 } })` | `mongo_db.products.find({"price": {"$gt": 700}})` |
    | `.sort({ price: -1 })` | `.sort("price", -1)` |
    | `{ isActive: true, employee: null }` | `{"isActive": True, "employee": None}` |
    | `db.orders.countDocuments({...})` | `mongo_db.orders.count_documents({...})` |
    | `ISODate("2024-12-01")` | `datetime(2024, 12, 1)` |
    """)
    return


@app.cell
def _(duck_db, mongo_products):
    # WHERE with AND, a projection, ORDER BY
    print(duck_db.sql("""
        SELECT productName, price FROM products
        WHERE category = 'Laptops' AND price > 700
        ORDER BY price DESC
    """))
    for _document in mongo_products.find({"category": "Laptops", "price": {"$gt": 700}},
                                         {"_id": 0, "productName": 1, "price": 1}).sort("price", -1):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Inside a document: no `JOIN`

    A dot reaches into an embedded document (`customer.city`) or into every element of a list (`items.product`). In SQL the same question needs a `JOIN`.
    """)
    return


@app.cell
def _(duck_db, mongo_orders):
    # How many orders came from customers in Gyumri? How many contain AirPods Pro?
    print(duck_db.sql("""
        SELECT count(*) AS gyumri_orders
        FROM orders o JOIN customers c ON c.customerID = o.customerID
        WHERE c.city = 'Gyumri'
    """))
    print("MongoDB gyumri_orders:", mongo_orders.count_documents({"customer.city": "Gyumri"}))

    print(duck_db.sql("""
        SELECT count(DISTINCT oi.orderID) AS airpods_orders
        FROM order_items oi JOIN products p ON p.productID = oi.productID
        WHERE p.productName = 'AirPods Pro'
    """))
    print("MongoDB airpods_orders:", mongo_orders.count_documents({"items.product": "AirPods Pro"}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Traps: wrong answers with no error

    SQL checks every query against the table definitions and every value against its column type. MongoDB has no definitions, so the mistakes below **give a number, not an error**. For an analyst these are the dangerous ones: the report looks fine.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Trap 1: a typo in a field name

    A filter on a field that doesn't exist is a valid question ("documents where `categroy` is 'Laptops'"), and the answer is **none**.
    """)
    return


@app.cell
def _(duck_db, mongo_products):
    try:
        duck_db.sql("SELECT count(*) FROM products WHERE categroy = 'Laptops'")      # typo, on purpose
    except Exception as _sql_error:
        print("SQL ERROR:", str(_sql_error).splitlines()[0])
    print("MongoDB:  ", mongo_products.count_documents({"categroy": "Laptops"}), "documents, no error")
    print("correct:  ", mongo_products.count_documents({"category": "Laptops"}), "documents")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Trap 2: `NULL` vs a missing field

    In SQL every row has every column; "no value" is `NULL`. In MongoDB a field can be `null` **or simply not there**. Online orders have no salesperson: the table has `employeeID` = `NULL` for all of them. In MongoDB it depends on the website's version: until 1 December it left the `employee` field out; since its update it writes `"employee": null`. Three filters, three answers:
    """)
    return


@app.cell
def _(duck_db, mongo_orders):
    print(duck_db.sql("SELECT count(*) AS no_employee FROM orders WHERE employeeID IS NULL"))
    print("{'employee': None}               →", mongo_orders.count_documents({"employee": None}),
          " (null or missing)")
    print("{'employee': {'$exists': False}} →", mongo_orders.count_documents({"employee": {"$exists": False}}),
          " (missing only)")
    print("{'employee': {'$type': 'null'}}  →", mongo_orders.count_documents({"employee": {"$type": "null"}}),
          " (null only)")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Trap 3: numbers stored as text

    Orders over 1,000: SQL and MongoDB should agree.
    """)
    return


@app.cell
def _(duck_db, mongo_orders):
    print(duck_db.sql("SELECT count(*) AS big_orders FROM orders WHERE orderTotal > 1000"))
    print("MongoDB big_orders:", mongo_orders.count_documents({"orderTotal": {"$gt": 1000}}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    MongoDB found fewer. Look at **the types** in the field, per channel, with `$type`:
    """)
    return


@app.cell
def _(mongo_orders):
    # Same field, two types: the website saved its totals (and dates) as text
    for _document in mongo_orders.aggregate([
        {"$group": {"_id": {"channel": "$channel",
                            "orderTotal": {"$type": "$orderTotal"},
                            "orderDate": {"$type": "$orderDate"}},
                    "orders": {"$sum": 1}}},
        {"$sort": {"_id.channel": 1}},
    ]):
        print(_document)
    print(mongo_orders.find_one({"channel": "online"}, {"_id": 0, "orderID": 1, "orderDate": 1, "orderTotal": 1}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The till writes numbers; the website writes text (`'599.00'`). A comparison like `$gt: 1000` only matches values **of the same type**, so the text totals never match: no error, just missing orders. In SQL the `DECIMAL(10,2)` column would never have let the text in.

    ### Trap 4: dates stored as text

    The same website wrote its dates as text. Orders in December:
    """)
    return


@app.cell
def _(datetime, duck_db, mongo_orders, timezone):
    print(duck_db.sql("SELECT count(*) AS december_orders FROM orders "
                      "WHERE orderDate >= DATE '2024-12-01' AND orderDate < DATE '2025-01-01'"))
    _december = {"orderDate": {"$gte": datetime(2024, 12, 1, tzinfo=timezone.utc),
                               "$lt": datetime(2025, 1, 1, tzinfo=timezone.utc)}}
    print("MongoDB december_orders:", mongo_orders.count_documents(_december), "(the online ones are missing)")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### The fix: a cleaning view (`CREATE VIEW`)

    Convert once, in a **view**, and query the view from now on, exactly as you'd do in SQL with `CREATE VIEW orders_clean AS SELECT ..., CAST(orderTotal AS numeric), CAST(orderDate AS date) ...`. A MongoDB view is a collection defined by a pipeline; it stores nothing.

    `$toDouble` turns `'599.00'` into `599.0`, `$toDate` turns `'2024-12-02'` into a date; values that already have the right type pass through unchanged.
    """)
    return


@app.cell
def _(datetime, mongo_db, timezone):
    mongo_db.create_collection("orders_clean", viewOn="orders", pipeline=[
        {"$addFields": {"orderTotal": {"$toDouble": "$orderTotal"},
                        "orderDate": {"$toDate": "$orderDate"}}},
    ])
    mongo_orders_clean = mongo_db.orders_clean

    print("big_orders:     ", mongo_orders_clean.count_documents({"orderTotal": {"$gt": 1000}}))
    print("december_orders:", mongo_orders_clean.count_documents(
        {"orderDate": {"$gte": datetime(2024, 12, 1, tzinfo=timezone.utc),
                       "$lt": datetime(2025, 1, 1, tzinfo=timezone.utc)}}))
    return (mongo_orders_clean,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **How to protect yourself:** before you trust a number, check the types with `$type`, and compare a count or a total with one you know (the finance report, the SQL database). Trap 5 (copies that go stale) comes in Part 6.

    ## 4. `GROUP BY` → the aggregation pipeline

    A pipeline is a list of stages; each stage's output is the next one's input. The stages map onto the clauses of a `SELECT`:
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["pipeline"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    | SQL | pipeline stage |
    |---|---|
    | `WHERE` | `$match` (before `$group`) |
    | `GROUP BY a, b` + `count(*)`, `sum(x)`, `avg(x)` | `$group` with `_id: {"a": "$a", "b": "$b"}` + `$sum: 1`, `$sum: "$x"`, `$avg` |
    | `HAVING` | `$match` (after `$group`) |
    | `SELECT x, a * b AS c` | `$project` (keep only these) · `$addFields` (keep everything, add these) |
    | `ORDER BY` · `LIMIT` | `$sort` · `$limit` |
    | `date_trunc('month', d)` | `$dateTrunc: {"date": "$d", "unit": "month"}` |
    | `JOIN` | `$lookup` (+ `$unwind`) |
    | `GROUP BY x ORDER BY count(*) DESC` | `$sortByCount` |
    | `CASE WHEN x < 100 THEN ... END` + `GROUP BY` | `$bucket` |
    | several queries at once | `$facet` |
    | `sum(x) OVER (ORDER BY ...)`, `lag(x)` (Lecture 6) | `$setWindowFields` |

    <small>Source: MongoDB manual, SQL to Aggregation Mapping Chart, https://www.mongodb.com/docs/manual/reference/sql-aggregation-comparison/</small>

    ### 4.1 Revenue per channel, and Trap 3 again
    """)
    return


@app.cell
def _(duck_db, mongo_orders):
    # Completed orders per channel, on the raw collection
    print(duck_db.sql("""
        SELECT channel, count(*) AS orders, sum(orderTotal) AS revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY channel
        ORDER BY channel
    """))
    for _document in mongo_orders.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$channel", "orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}},
        {"$sort": {"_id": 1}},
    ]):
        print(_document)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["mixed"])
    return


@app.cell
def _(mongo_orders_clean):
    # The same pipeline on the cleaning view; $round for 2 decimals
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$channel", "orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"_id": 1}},
    ]):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.2 Computed columns: `$project` / `$addFields`

    An order's lines are a list inside it, so "lines per order" and "units per order" need no `JOIN` and no `GROUP BY`: `$size` counts a list, `$sum` adds up a list.
    """)
    return


@app.cell
def _(duck_db, mongo_orders_clean):
    print(duck_db.sql("""
        SELECT orderID, count(*) AS lines, sum(quantity) AS units, sum(lineTotal) AS total
        FROM order_items
        GROUP BY orderID
        ORDER BY units DESC, orderID
        LIMIT 3
    """))
    for _document in mongo_orders_clean.aggregate([
        {"$project": {"_id": 0, "orderID": 1,
                      "lines": {"$size": "$items"},
                      "units": {"$sum": "$items.quantity"},
                      "total": "$orderTotal"}},
        {"$sort": {"units": -1, "orderID": 1}},
        {"$limit": 3},
    ]):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.3 Group by month: `$dateTrunc`

    Monthly revenue of completed orders. This only works on the cleaning view: on the raw collection the online dates are text.
    """)
    return


@app.cell
def _(duck_db, mongo_orders_clean):
    print(duck_db.sql("""
        SELECT date_trunc('month', orderDate) AS month, count(*) AS orders, sum(orderTotal) AS revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY month
        ORDER BY month
    """))
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": {"$dateTrunc": {"date": "$orderDate", "unit": "month"}},
                    "orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"_id": 1}},
    ]):
        print(_document["_id"].date(), _document["orders"], _document["revenue"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.4 Group by two keys, then `HAVING`

    A compound `_id` is `GROUP BY customerID, name`. A `$match` **after** `$group` filters the groups, like `HAVING`.
    """)
    return


@app.cell
def _(duck_db, mongo_orders_clean):
    print(duck_db.sql("""
        SELECT c.customerID, c.firstName || ' ' || c.lastName AS name,
               count(*) AS orders, sum(o.orderTotal) AS revenue
        FROM orders o JOIN customers c ON c.customerID = o.customerID
        WHERE o.status = 'completed'
        GROUP BY c.customerID, name
        HAVING count(*) >= 30
        ORDER BY orders DESC
    """))
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},                                   # WHERE
        {"$group": {"_id": {"customerID": "$customer.customerID", "name": "$customer.name"},
                    "orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}},
        {"$match": {"orders": {"$gte": 30}}},                                  # HAVING
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"orders": -1}},
    ]):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.5 Grouping on a list: `$unwind` first

    Top products by units sold. A tempting first try groups on `$items.product` directly, but `items` is a list, so each group is **a whole list of products**, not a product. An order with four lines lands in a group of its own, keyed by its four-product list (sorted here by the list's length, to make it visible):
    """)
    return


@app.cell
def _(mongo_orders):
    # Wrong: no $unwind, so _id is the order's whole list of products
    for _document in mongo_orders.aggregate([
        {"$group": {"_id": "$items.product", "orders": {"$sum": 1}}},
        {"$sort": {"orders": -1}},
        {"$addFields": {"products_in_key": {"$size": "$_id"}}},
        {"$sort": {"products_in_key": -1, "orders": -1, "_id": 1}},
        {"$limit": 3},
    ]):
        print(_document)
    print("groups:", len(list(mongo_orders.aggregate([{"$group": {"_id": "$items.product"}}]))),
          "  (37 products, but one group per different list)")
    return


@app.cell
def _(duck_db, mongo_orders):
    # Right: $unwind makes one document per order line, like the order_items table
    print(duck_db.sql("""
        SELECT p.productName AS product, sum(oi.quantity) AS units, sum(oi.lineTotal) AS revenue
        FROM order_items oi JOIN products p ON p.productID = oi.productID
        GROUP BY p.productName
        ORDER BY units DESC, product
        LIMIT 5
    """))
    for _document in mongo_orders.aggregate([
        {"$unwind": "$items"},
        {"$group": {"_id": "$items.product", "units": {"$sum": "$items.quantity"},
                    "revenue": {"$sum": "$items.lineTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"units": -1, "_id": 1}},
        {"$limit": 5},
    ]):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.6 `JOIN` → `$lookup` + `$unwind`

    The order lines hold `productID` and the product's name, but **not its category**: that is in `products`. `$lookup` adds the matching products as a list (`product`); `$unwind` on that list turns it into one document per match, which drops lines with no match: an **INNER JOIN**. Add `"preserveNullAndEmptyArrays": True` to keep them: a **LEFT JOIN**.
    """)
    return


@app.cell
def _(duck_db, mongo_orders):
    print(duck_db.sql("""
        SELECT p.category, sum(oi.quantity) AS units, sum(oi.lineTotal) AS revenue
        FROM order_items oi JOIN products p ON p.productID = oi.productID
        GROUP BY p.category
        ORDER BY revenue DESC
    """))
    for _document in mongo_orders.aggregate([
        {"$unwind": "$items"},
        {"$lookup": {"from": "products", "localField": "items.productID",
                     "foreignField": "_id", "as": "product"}},
        {"$unwind": "$product"},                                     # INNER JOIN
        {"$group": {"_id": "$product.category", "units": {"$sum": "$items.quantity"},
                    "revenue": {"$sum": "$items.lineTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"revenue": -1}},
    ]):
        print(_document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.7 `$sortByCount`, `$bucket`, `$facet`

    - `$sortByCount` = `GROUP BY x` + `count(*)` + `ORDER BY count DESC`, in one stage.
    - `$bucket` = a `CASE` that puts each value into a range, then `GROUP BY` that range.
    - `$facet` runs several pipelines on the same input and returns all their results at once (SQL: several queries).
    """)
    return


@app.cell
def _(duck_db):
    print(duck_db.sql("""
        SELECT paymentMethod, count(*) AS orders FROM orders
        GROUP BY paymentMethod ORDER BY orders DESC
    """))
    print(duck_db.sql("""
        SELECT CASE WHEN orderTotal < 100  THEN '0-100'
                    WHEN orderTotal < 500  THEN '100-500'
                    WHEN orderTotal < 1000 THEN '500-1000'
                    ELSE '1000+' END AS size,
               count(*) AS orders, sum(orderTotal) AS revenue
        FROM orders
        GROUP BY size ORDER BY min(orderTotal)
    """))
    return


@app.cell
def _(mongo_orders_clean, pprint):
    pprint(list(mongo_orders_clean.aggregate([
        {"$facet": {
            "by_payment": [{"$sortByCount": "$paymentMethod"}],
            "by_size": [
                {"$bucket": {"groupBy": "$orderTotal", "boundaries": [0, 100, 500, 1000, 10_000],
                             "output": {"orders": {"$sum": 1}, "revenue": {"$sum": "$orderTotal"}}}},
                {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
            ],
        }},
    ]))[0])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4.8 Window functions: `$setWindowFields` (Lecture 6)

    Monthly revenue with a running total and the previous month's revenue: in SQL `sum() OVER (ORDER BY month)` and `lag()`. In MongoDB the window is a stage: `sortBy` is the `ORDER BY` inside `OVER`, `window.documents: ["unbounded", "current"]` is `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, and `$shift` is `lag`/`lead`.
    """)
    return


@app.cell
def _(duck_db, mongo_orders_clean):
    print(duck_db.sql("""
        WITH monthly AS (
            SELECT date_trunc('month', orderDate) AS month, sum(orderTotal) AS revenue
            FROM orders WHERE status = 'completed' GROUP BY month
        )
        SELECT month, revenue,
               sum(revenue) OVER (ORDER BY month) AS running_total,
               lag(revenue) OVER (ORDER BY month) AS previous_month
        FROM monthly
        ORDER BY month
        LIMIT 4
    """))
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": {"$dateTrunc": {"date": "$orderDate", "unit": "month"}},
                    "revenue": {"$sum": "$orderTotal"}}},
        {"$setWindowFields": {
            "sortBy": {"_id": 1},
            "output": {
                "running_total": {"$sum": "$revenue", "window": {"documents": ["unbounded", "current"]}},
                "previous_month": {"$shift": {"output": "$revenue", "by": -1}},
            },
        }},
        {"$project": {"_id": 0, "month": "$_id",
                      "revenue": {"$round": ["$revenue", 2]},
                      "running_total": {"$round": ["$running_total", 2]},
                      "previous_month": {"$round": ["$previous_month", 2]}}},
        {"$sort": {"month": 1}},
        {"$limit": 4},
    ]):
        print(_document["month"].date(), _document["revenue"], _document["running_total"],
              _document["previous_month"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 5. Into pandas

    The analysis usually ends in a DataFrame. A cursor is a list of dicts, so `pd.DataFrame(list(cursor))` works; nested fields need **`pd.json_normalize`**, which flattens them into columns with a dot in the name (`customer.city`, `_id.channel`).
    """)
    return


@app.cell
def _(mongo_orders_clean, pd):
    # Monthly revenue per channel → a DataFrame → months × channels
    monthly_by_channel = pd.json_normalize(list(mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": {"month": {"$dateTrunc": {"date": "$orderDate", "unit": "month"}},
                            "channel": "$channel"},
                    "revenue": {"$sum": "$orderTotal"}}},
        {"$sort": {"_id.month": 1, "_id.channel": 1}},
    ])))
    print(monthly_by_channel.head(3), "\n")
    print(monthly_by_channel.pivot_table(index="_id.month", columns="_id.channel", values="revenue")
          .round(2).sort_index())
    return


@app.cell
def _(mongo_orders, pd):
    # One row per order line: record_path opens the list, meta copies fields from the order
    order_lines = pd.json_normalize(
        list(mongo_orders.find({"orderID": {"$in": [1515, 1516]}}, {"_id": 0})),
        record_path="items",
        meta=["orderID", "channel", ["customer", "city"]],
    )
    print(order_lines.to_string())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    For big results, **PyMongoArrow** (`pip install pymongoarrow`) reads a query straight into a DataFrame or an Arrow table, with column types you set: `aggregate_pandas_all(collection, pipeline)`.

    ## 6. Modeling: the data you're given

    In SQL the data is normalised: each thing in its own table, linked by keys. A MongoDB database is shaped around **what the application reads**: an order is read with its lines and its customer, so they are embedded; a product is shared by many orders, so it is referenced.
    """)
    return


@app.cell
def _(DIAGRAMS, mo):
    mo.image(DIAGRAMS["embed"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    So as an analyst you get documents built for someone else's questions. Two consequences:

    1. Anything the app didn't embed takes a `$lookup` (the product's category in 4.6).
    2. **Trap 5: an embedded copy is a snapshot.** `customer.city` in an order is the city at the time of the order; nothing updates it when the customer moves. In SQL there's one copy, in `customers`.

    Anna Sargsyan (customer 1) moves from Yerevan to Gyumri. Revenue per city, asked three ways:
    """)
    return


@app.cell
def _(duck_db, mongo_customers):
    duck_db.execute("UPDATE customers SET city = 'Gyumri' WHERE customerID = 1").fetchall()
    _update_result = mongo_customers.update_one({"_id": 1}, {"$set": {"city": "Gyumri"}})
    print("customers updated in MongoDB:", _update_result.modified_count)
    customer_moved = True
    return (customer_moved,)


@app.cell
def _(customer_moved, duck_db, mongo_orders_clean):
    _ = customer_moved
    print(duck_db.sql("""
        SELECT c.city, sum(o.orderTotal) AS revenue
        FROM orders o JOIN customers c ON c.customerID = o.customerID
        WHERE o.status = 'completed' AND c.city IN ('Yerevan', 'Gyumri')
        GROUP BY c.city ORDER BY c.city
    """))
    print("MongoDB, the copy in each order (city at the time of the order):")
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed", "customer.city": {"$in": ["Yerevan", "Gyumri"]}}},
        {"$group": {"_id": "$customer.city", "revenue": {"$sum": "$orderTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"_id": 1}},
    ]):
        print("  ", _document)
    print("MongoDB, $lookup to customers (city today, like SQL):")
    for _document in mongo_orders_clean.aggregate([
        {"$match": {"status": "completed"}},
        {"$lookup": {"from": "customers", "localField": "customer.customerID",
                     "foreignField": "_id", "as": "current"}},
        {"$unwind": "$current"},
        {"$match": {"current.city": {"$in": ["Yerevan", "Gyumri"]}}},
        {"$group": {"_id": "$current.city", "revenue": {"$sum": "$orderTotal"}}},
        {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}},
        {"$sort": {"_id": 1}},
    ]):
        print("  ", _document)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Neither number is wrong: they answer different questions ("where were our customers when they bought?" vs "where do our customers live now?"). The trap is not knowing which one your query answers. Ask the owners of the data which fields are copies.

    ## 7. The rest, in short

    You'll rarely write to a production database as an analyst, but you'll meet these words:

    | Topic | SQL | MongoDB |
    |---|---|---|
    | insert | `INSERT INTO t VALUES (...)` | `insert_one({...})` · `insert_many([...])` |
    | update | `UPDATE t SET price = 1050 WHERE id = 7` | `update_one({"_id": 7}, {"$set": {"price": 1050}})` · `update_many` |
    | insert or update | `INSERT ... ON CONFLICT DO UPDATE` | `update_one(..., upsert=True)` |
    | delete | `DELETE FROM t WHERE ...` | `delete_one` · `delete_many` |
    | types and rules | `CREATE TABLE` column types, `NOT NULL`, `CHECK` | optional `$jsonSchema` **validator**: would have refused the text totals of Trap 3 |
    | index | `CREATE INDEX`; `EXPLAIN` shows `Seq Scan` / `Index Scan` | `create_index`; `explain()` shows `COLLSCAN` / `IXSCAN` |
    | transaction | `BEGIN ... COMMIT` | one document is always all-or-nothing; several need a session with `with_transaction` |
    | full-text search | `LIKE`, `tsvector` | Atlas Search (`$search`): relevance ranking, typo tolerance |
    """)
    return


@app.cell
def _(WriteError, mongo_db):
    # The validator, once: the rule the website's text totals would have broken
    mongo_checked_orders = mongo_db.create_collection("checked_orders", validator={"$jsonSchema": {
        "required": ["orderID", "orderTotal"],
        "properties": {"orderTotal": {"bsonType": "double", "minimum": 0}},
    }})
    mongo_checked_orders.insert_one({"orderID": 1, "orderTotal": 599.0})
    try:
        mongo_checked_orders.insert_one({"orderID": 2, "orderTotal": "599.00"})      # on purpose
    except WriteError as _write_error:
        print("MongoDB ERROR:", _write_error.details["errmsg"])
    print("documents in checked_orders:", mongo_checked_orders.count_documents({}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 8. Your turn

    Translate each SQL query into a pipeline. Write it in the cell's list and run the cell: the check compares your result with the SQL answer (order of rows doesn't matter; numbers to 2 decimals). Put the group key in `_id` and the other fields in the SQL's column order. Watch for the traps.

    **You may change the collection argument** of `check_exercise` (`mongo_orders`, `mongo_orders_clean`, `mongo_products`, ...): pick the one the question needs.
    """)
    return


@app.cell
def _(Decimal128, duck_db, pprint):
    def check_exercise(sql, collection, pipeline):
        """Run the SQL and the pipeline; compare the rows."""
        def normalise(values):
            row = []
            for value in values:
                if isinstance(value, Decimal128):              # from $toDecimal
                    value = value.to_decimal()
                if isinstance(value, dict):                    # a compound _id: its values
                    row.extend(normalise(value.values()))
                elif isinstance(value, (int, float)) or type(value).__name__ == "Decimal":
                    row.append(round(float(value), 2))
                else:
                    row.append(str(value))
            return tuple(row)

        sql_rows = sorted(normalise(row) for row in duck_db.execute(sql).fetchall())
        if not pipeline:
            print("SQL answer:")
            pprint(sql_rows)
            print("→ write your pipeline in the list above, then run the cell")
            return
        mongo_rows = sorted(normalise(doc.values()) for doc in collection.aggregate(pipeline))
        if mongo_rows == sql_rows:
            print("✓ same as SQL:", len(sql_rows), "rows")
        else:
            print("✗ not the same yet")
            print("SQL:    ", sql_rows)
            print("MongoDB:", mongo_rows)
    return (check_exercise,)


@app.cell
def _(check_exercise, mongo_orders):
    # Exercise 1: cancelled orders per payment method
    exercise_1 = [
        # your stages here
    ]
    check_exercise("""
        SELECT paymentMethod, count(*) AS orders
        FROM orders WHERE status = 'cancelled'
        GROUP BY paymentMethod
    """, mongo_orders, exercise_1)
    return


@app.cell
def _(check_exercise, mongo_orders):
    # Exercise 2: the average completed order per channel, rounded to 2 decimals
    exercise_2 = [
        # your stages here (which collection?)
    ]
    check_exercise("""
        SELECT channel, round(avg(orderTotal), 2) AS avg_order
        FROM orders WHERE status = 'completed'
        GROUP BY channel
    """, mongo_orders, exercise_2)
    return


@app.cell
def _(check_exercise, mongo_orders):
    # Exercise 3: products with more than 70 units sold (all orders)
    exercise_3 = [
        # your stages here
    ]
    check_exercise("""
        SELECT p.productName, sum(oi.quantity) AS units
        FROM order_items oi JOIN products p ON p.productID = oi.productID
        GROUP BY p.productName
        HAVING sum(oi.quantity) > 70
    """, mongo_orders, exercise_3)
    return


@app.cell
def _(check_exercise, mongo_orders):
    # Exercise 4: revenue per category of completed orders in Q4 (October to December)
    exercise_4 = [
        # your stages here (which collection?)
    ]
    check_exercise("""
        SELECT p.category, sum(oi.lineTotal) AS revenue
        FROM orders o
        JOIN order_items oi ON oi.orderID = o.orderID
        JOIN products p     ON p.productID = oi.productID
        WHERE o.status = 'completed' AND o.orderDate >= DATE '2024-10-01'
        GROUP BY p.category
    """, mongo_orders, exercise_4)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 9. When to use which

    | | PostgreSQL | MongoDB |
    |---|---|---|
    | data shape | rows in related tables | documents with their parts inside |
    | schema | fixed, checked on every write | flexible; checked only if you add a validator |
    | reading one "thing" | `JOIN`s | one document |
    | questions across many things | strong: any `JOIN`, any `GROUP BY` | the pipeline; `$lookup` when data is split |
    | a typo, a wrong type, a stale copy | an error, or impossible | no error: wrong or empty results |
    | growing bigger | a bigger server, mostly | more servers (sharding) |

    > **Relational is the default.** Choose MongoDB when your data really is document-shaped and changes shape often. When you analyse MongoDB data, add the checks SQL gave you for free: look at the types (`$type`), clean them in a view, and compare your totals with numbers you know.
    """)
    return


if __name__ == "__main__":
    app.run()
