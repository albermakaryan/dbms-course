import marimo

__generated_with = "0.25.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # MongoDB Atlas, hands-on

    Fill in `.env` next to this notebook first (see `README.md`).
    The notebook works in one database, `shop_demo`, and **empties it at the start**.

    | Relational (PostgreSQL) | MongoDB |
    |---|---|
    | database | database |
    | table | collection |
    | row | document |
    | column | field |
    | primary key | `_id` |
    | `JOIN` | embedded document, or `$lookup` |
    | `GROUP BY` | aggregation pipeline |
    """)
    return


@app.cell
def _():
    import csv
    import json
    import os
    import random
    import time
    from datetime import datetime, timedelta, timezone
    from pprint import pprint

    import gridfs
    import marimo as mo
    from dotenv import load_dotenv
    from pymongo import MongoClient
    from pymongo.errors import DuplicateKeyError, OperationFailure, WriteError
    from pymongo.operations import SearchIndexModel

    HERE = mo.notebook_dir()          # the folder of this notebook
    load_dotenv(HERE / ".env")
    return (
        DuplicateKeyError,
        HERE,
        MongoClient,
        OperationFailure,
        SearchIndexModel,
        WriteError,
        csv,
        datetime,
        gridfs,
        json,
        mo,
        os,
        pprint,
        random,
        time,
        timedelta,
        timezone,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 1. Connect
    """)
    return


@app.cell
def _(MongoClient, os):
    client = MongoClient(
        os.environ["MONGODB_URI"],
        username=os.environ["MONGODB_USERNAME"],
        password=os.environ["MONGODB_PASSWORD"],
    )
    print(client.admin.command("ping"))
    print("server version:", client.server_info()["version"])
    print("databases:", client.list_database_names())
    return (client,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Start from nothing

    Delete everything this notebook made last time: first the search indexes (Atlas deletes them
    in the background, so we wait until they are gone), then the whole database.
    """)
    return


@app.cell
def _(OperationFailure, client, os, time):
    DB_NAME = os.environ.get("MONGODB_DB") or "shop_demo"
    db = client[DB_NAME]

    # 1. search indexes
    for coll_name in db.list_collection_names():
        try:
            for index in db[coll_name].list_search_indexes():
                db[coll_name].drop_search_index(index["name"])
                print("deleting search index", index["name"], "on", coll_name)
            while list(db[coll_name].list_search_indexes()):
                time.sleep(2)
        except OperationFailure:
            pass                       # collections that can't have search indexes

    # 2. the database, with all its collections, documents and indexes
    client.drop_database(DB_NAME)

    print("database:   ", DB_NAME)
    print("collections:", db.list_collection_names())
    print("databases on the cluster:", client.list_database_names())
    return DB_NAME, db


@app.cell
def _(db):
    # The collections we will fill. Nothing is created yet: a collection
    # appears in the database only when its first document is inserted.
    orders = db.orders
    products = db.products
    customers = db.customers
    reviews = db.reviews
    print("collections:", db.list_collection_names())
    return customers, orders, products, reviews


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 2. Create documents

    No `CREATE TABLE`: a collection appears with its first document. MongoDB adds `_id` if you don't give one.
    """)
    return


@app.cell
def _(datetime, pprint, reviews, timezone):
    result = reviews.insert_one({
        "product": "MacBook Air 13",
        "stars": 5,
        "text": "Light, quiet, the battery lasts all day.",
        "tags": ["battery", "weight"],                            # an array
        "author": {"name": "Anna Sargsyan", "city": "Yerevan"},   # a document inside a document
        "createdAt": datetime.now(timezone.utc),
    })
    print("inserted _id:", result.inserted_id)
    pprint(reviews.find_one({"_id": result.inserted_id}))
    return


@app.cell
def _(pprint, reviews):
    # Documents in one collection don't need the same fields
    reviews.insert_many([
        {"product": "iPhone 15", "stars": 4, "text": "Good camera."},
        {"product": "AirPods Pro", "stars": 2, "text": "They fall out when I run.", "tags": ["fit"]},
    ])
    for _doc in reviews.find():
        pprint(_doc)
    return


@app.cell
def _(HERE, json, orders):
    # From a JSON file: a list of 86 orders
    with open(HERE / "data" / "orders_sample.json") as _f:
        order_docs = json.load(_f)
    print(len(orders.insert_many(order_docs).inserted_ids), "orders inserted")
    return


@app.cell
def _(HERE, csv, products):
    # From a CSV file. A CSV holds only text, so convert the types before inserting.
    product_docs = []
    with open(HERE / "data" / "products.csv") as _f:
        for _row in csv.DictReader(_f):
            product_docs.append({
                "_id": int(_row["productID"]),          # our own primary key
                "productName": _row["productName"],
                "category": _row["category"],
                "brand": _row["brand"],
                "price": float(_row["price"]),
                "cost": float(_row["cost"]),
                "stockQuantity": int(_row["stockQuantity"]),
                "isActive": _row["isActive"] == "true",
            })
    products.insert_many(product_docs)
    print(products.count_documents({}), "products inserted")
    print(products.find_one({"_id": 7}))
    return


@app.cell
def _(HERE, csv, customers, datetime, timezone):
    customer_docs = []
    with open(HERE / "data" / "customers.csv") as _f:
        for _row in csv.DictReader(_f):
            customer_docs.append({
                "_id": int(_row["customerID"]),
                "firstName": _row["firstName"],
                "lastName": _row["lastName"],
                "email": _row["email"],
                "city": _row["city"],
                "birthDate": datetime.fromisoformat(_row["birthDate"]).replace(tzinfo=timezone.utc),
                "moneySpent": float(_row["moneySpent"]),
            })
    customers.insert_many(customer_docs)
    print(customers.count_documents({}), "customers inserted")
    return


@app.cell
def _(DuplicateKeyError, products):
    # _id is unique, like a primary key (error on purpose)
    try:
        products.insert_one({"_id": 7, "productName": "MacBook Air 13 (again)"})
    except DuplicateKeyError as e:
        print("ERROR:", e.details["errmsg"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Read: `find(filter, projection)`
    """)
    return


@app.cell
def _(orders, pprint):
    # SELECT * FROM orders WHERE orderID = 1516
    pprint(orders.find_one({"orderID": 1516}))
    return


@app.cell
def _(products):
    # SELECT productName, price FROM products
    # WHERE category = 'Laptops' AND price > 700 ORDER BY price DESC
    for _doc in products.find({"category": "Laptops", "price": {"$gt": 700}},
                           {"_id": 0, "productName": 1, "price": 1}).sort("price", -1):
        print(_doc)
    return


@app.cell
def _(products):
    # WHERE brand IN ('Apple', 'Samsung') OR stockQuantity = 0
    for _doc in products.find({"$or": [{"brand": {"$in": ["Apple", "Samsung"]}}, {"stockQuantity": 0}]},
                           {"_id": 0, "productName": 1, "brand": 1, "stockQuantity": 1}):
        print(_doc)
    return


@app.cell
def _(orders):
    # A dot reaches inside a document: WHERE customer.city = 'Gyumri'
    for _doc in orders.find({"customer.city": "Gyumri"},
                         {"_id": 0, "orderID": 1, "customer.name": 1, "orderTotal": 1}).limit(5):
        print(_doc)
    return


@app.cell
def _(orders):
    # Inside an array: orders with a line for "AirPods Pro"
    for _doc in orders.find({"items.product": "AirPods Pro"}, {"_id": 0, "orderID": 1, "items.product": 1}):
        print(_doc)
    return


@app.cell
def _(orders):
    # Fields that are missing, and fields with a different type
    print("no employee field:   ", orders.count_documents({"employee": {"$exists": False}}))
    print("orderTotal is text:  ", orders.count_documents({"orderTotal": {"$type": "string"}}))
    print("orderTotal is number:", orders.count_documents({"orderTotal": {"$type": "double"}}))
    return


@app.cell
def _(customers):
    # WHERE email ILIKE '%mail.ru'
    for _doc in customers.find({"email": {"$regex": "mail\\.ru$", "$options": "i"}},
                            {"_id": 0, "firstName": 1, "email": 1}):
        print(_doc)
    return


@app.cell
def _(customers):
    # ORDER BY moneySpent DESC LIMIT 5 OFFSET 5
    for _doc in customers.find({}, {"_id": 0, "firstName": 1, "lastName": 1, "moneySpent": 1}).sort(
        "moneySpent", -1
    ).skip(5).limit(5):
        print(_doc)
    return


@app.cell
def _(customers, orders):
    # SELECT DISTINCT ...
    print(customers.distinct("city"))
    print(orders.distinct("status"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4. Update and delete
    """)
    return


@app.cell
def _(products):
    # UPDATE products SET price = 1050 WHERE _id = 7
    r = products.update_one({"_id": 7}, {"$set": {"price": 1050.0, "onSale": True}})
    print("matched:", r.matched_count, "modified:", r.modified_count)

    products.update_one({"_id": 7}, {"$inc": {"stockQuantity": -1}})     # stock - 1
    products.update_one({"_id": 7}, {"$push": {"colors": "silver"}})     # add to an array
    print(products.find_one({"_id": 7}))
    return


@app.cell
def _(products):
    # UPDATE ... WHERE stockQuantity = 0   (many documents)
    r_many = products.update_many({"stockQuantity": 0}, {"$set": {"isActive": False}})
    print("update_many modified:", r_many.modified_count)

    # upsert: update if it exists, insert if not
    r_up = products.update_one({"_id": 99}, {"$set": {"productName": "Gift Card", "price": 50.0}}, upsert=True)
    print("upserted _id:", r_up.upserted_id)
    print(products.find_one({"_id": 99}))
    return


@app.cell
def _(products, reviews):
    # DELETE
    print("deleted:", products.delete_one({"_id": 99}).deleted_count)
    print("deleted:", reviews.delete_many({"stars": {"$lt": 3}}).deleted_count)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 5. Aggregation pipeline

    A list of stages: `$match` (WHERE) → `$group` (GROUP BY) → `$sort` (ORDER BY) → `$project` (SELECT list).
    """)
    return


@app.cell
def _(orders):
    # SELECT channel, count(*), sum(orderTotal) FROM orders WHERE status = 'completed' GROUP BY channel
    for _doc in orders.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$channel",
                    "orders": {"$sum": 1},
                    "revenue": {"$sum": "$orderTotal"}}},
    ]):
        print(_doc)
    return


@app.cell
def _(orders):
    # The online revenue is 0: those totals are text, and $sum skips text.
    # Fix: convert to a number first.
    for _doc in orders.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$channel",
                    "orders": {"$sum": 1},
                    "revenue": {"$sum": {"$toDecimal": "$orderTotal"}}}},
    ]):
        print(_doc)
    return


@app.cell
def _(orders):
    # $unwind: one document per order line. Top 5 products by revenue.
    for _doc in orders.aggregate([
        {"$unwind": "$items"},
        {"$group": {"_id": "$items.product", "units": {"$sum": "$items.quantity"},
                    "revenue": {"$sum": "$items.lineTotal"}}},
        {"$sort": {"revenue": -1}},
        {"$limit": 5},
    ]):
        print(_doc)
    return


@app.cell
def _(orders):
    # $lookup = LEFT JOIN: order lines → product category and brand
    for _doc in orders.aggregate([
        {"$match": {"orderID": 1516}},
        {"$unwind": "$items"},
        {"$lookup": {"from": "products", "localField": "items.product",
                     "foreignField": "productName", "as": "product"}},
        {"$project": {"_id": 0, "orderID": 1, "item": "$items.product",
                      "category": {"$first": "$product.category"}, "brand": {"$first": "$product.brand"}}},
    ]):
        print(_doc)
    return


@app.cell
def _(db, orders):
    # $out: save the result as a new collection (CREATE TABLE ... AS SELECT)
    orders.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$customer.name", "orders": {"$sum": 1},
                    "spent": {"$sum": {"$toDecimal": "$orderTotal"}}}},
        {"$sort": {"spent": -1}},
        {"$out": "customer_totals"},
    ])
    for _doc in db.customer_totals.find().limit(3):
        print(_doc)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 6. Indexes
    """)
    return


@app.cell
def _(orders):
    # Without an index: COLLSCAN (reads everything). With one: IXSCAN.
    print(orders.find({"orderID": 1516}).explain()["queryPlanner"]["winningPlan"])
    orders.create_index("orderID")
    print(orders.find({"orderID": 1516}).explain()["queryPlanner"]["winningPlan"])
    return


@app.cell
def _(DuplicateKeyError, customers):
    # A unique index = a UNIQUE constraint (error on purpose)
    customers.create_index("email", unique=True)
    try:
        customers.insert_one({"firstName": "Copy", "email": "anna.sargsyan@gmail.com"})
    except DuplicateKeyError as e:
        print("ERROR:", e.details["errmsg"])
    return


@app.cell
def _(datetime, db, timezone):
    # A TTL index: MongoDB deletes each document 1 hour after createdAt
    sessions = db.sessions
    sessions.create_index("createdAt", expireAfterSeconds=3600)
    sessions.insert_one({"user": "anna", "cart": ["MacBook Air 13"], "createdAt": datetime.now(timezone.utc)})
    print(sessions.index_information())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 7. Schema validation: rules, like column types
    """)
    return


@app.cell
def _(WriteError, db):
    checked = db.create_collection("checked_products", validator={"$jsonSchema": {
        "required": ["productName", "price"],
        "properties": {
            "productName": {"bsonType": "string"},
            "price": {"bsonType": "double", "minimum": 0},
        },
    }})
    checked.insert_one({"productName": "K380", "price": 39.99})
    print("accepted: price 39.99")

    for bad in [{"productName": "K380", "price": "39.99"},      # text
                {"productName": "K380", "price": -5.0},         # negative
                {"productName": "K380"}]:                       # no price
        try:
            checked.insert_one(dict(bad))
        except WriteError as e:
            print("ERROR:", e.details["errmsg"], bad)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 8. Transactions: all or nothing
    """)
    return


@app.cell
def _(client, db):
    accounts = db.accounts
    accounts.insert_many([{"_id": "Yerevan", "balance": 500}, {"_id": "Gyumri", "balance": 100}])

    def transfer(amount, crash_halfway):
        def steps(session):
            accounts.update_one({"_id": "Yerevan"}, {"$inc": {"balance": -amount}}, session=session)
            if crash_halfway:
                raise RuntimeError("crash between the two updates")
            accounts.update_one({"_id": "Gyumri"}, {"$inc": {"balance": amount}}, session=session)

        with client.start_session() as session:
            session.with_transaction(steps)        # BEGIN ... COMMIT, or ROLLBACK on an error

    try:
        transfer(200, crash_halfway=True)
    except RuntimeError as e:
        print("ERROR:", e)
    print("after the failed transfer:", list(accounts.find()))

    transfer(200, crash_halfway=False)
    print("after a good transfer:    ", list(accounts.find()))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 9. Change streams: be told when data changes
    """)
    return


@app.cell
def _(pprint, reviews):
    with reviews.watch() as stream:
        reviews.insert_one({"product": "iPad 10th gen", "stars": 4, "text": "Great for notes."})
        event = stream.next()          # waits for the next change
    pprint(event)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 10. Time series collection
    """)
    return


@app.cell
def _(datetime, db, random, timedelta, timezone):
    visits = db.create_collection("visits", timeseries={"timeField": "ts", "metaField": "branch"})
    rng = random.Random(9)
    start = datetime(2024, 12, 2, 10, tzinfo=timezone.utc)
    visits.insert_many([{"ts": start + timedelta(days=d, hours=h), "branch": b, "people": rng.randint(2, 40)}
                        for d in range(7) for h in range(10) for b in ("Yerevan", "Gyumri")])

    # visitors per branch per day
    for _doc in visits.aggregate([
        {"$group": {"_id": {"branch": "$branch", "day": {"$dateTrunc": {"date": "$ts", "unit": "day"}}},
                    "people": {"$sum": "$people"}}},
        {"$sort": {"_id.day": 1, "_id.branch": 1}},
        {"$limit": 4},
    ]):
        print(_doc)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 11. Files: GridFS
    """)
    return


@app.cell
def _(HERE, db, gridfs):
    fs = gridfs.GridFS(db)
    with open(HERE / "data" / "products.csv", "rb") as _f:
        file_id = fs.put(_f, filename="products.csv")
    stored = fs.get(file_id)
    print(stored.filename, stored.length, "bytes")
    print(stored.readline())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 12. Atlas Search (Atlas only)

    A search index finds words even with typos. Building it takes up to a minute.
    """)
    return


@app.cell
def _(OperationFailure, SearchIndexModel, products, time):
    def create_search_index(collection, model):
        # The free tier allows 3 search indexes. Indexes of a dropped database are deleted
        # in the background, so right after a re-run they may still count: wait and retry.
        for _ in range(30):
            try:
                return collection.create_search_index(model)
            except OperationFailure as e:
                if "maximum number" not in str(e):
                    raise
                print("waiting: old search indexes are still being deleted ...")
                time.sleep(10)
        raise RuntimeError("no free search index slot after 5 minutes")

    create_search_index(products, SearchIndexModel(name="products_search", definition={
        "mappings": {"dynamic": False, "fields": {"productName": {"type": "string"},
                                                  "brand": {"type": "string"}}}}))
    while not list(products.list_search_indexes("products_search"))[0].get("queryable"):
        time.sleep(3)
    print("products_search is ready")
    return (create_search_index,)


@app.cell
def _(create_search_index, products):
    # "macbok ar": two typos
    _ = create_search_index           # (runs after the index is ready)
    for _doc in products.aggregate([
        {"$search": {"index": "products_search",
                     "text": {"query": "macbok ar", "path": ["productName", "brand"], "fuzzy": {"maxEdits": 1}}}},
        {"$project": {"_id": 0, "productName": 1, "score": {"$meta": "searchScore"}}},
    ]):
        print(_doc)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 13. Atlas Vector Search (Atlas only)

    The 3-number vectors from Lecture 9 (pgvector): `[for work, for fun, easy to carry]`.
    """)
    return


@app.cell
def _(SearchIndexModel, create_search_index, db, time):
    product_vectors = db.product_vectors
    product_vectors.insert_many([
        {"_id": 1, "productName": "ThinkPad X1 Carbon", "embedding": [0.9, 0.2, 0.8]},
        {"_id": 7, "productName": "MacBook Air 13", "embedding": [0.8, 0.4, 0.9]},
        {"_id": 8, "productName": "Aspire 5", "embedding": [0.7, 0.3, 0.5]},
        {"_id": 10, "productName": "iPhone 15", "embedding": [0.3, 0.7, 0.9]},
        {"_id": 14, "productName": "iPad 10th gen", "embedding": [0.4, 0.8, 0.8]},
        {"_id": 4, "productName": "UltraSharp 27", "embedding": [0.9, 0.3, 0.0]},
        {"_id": 16, "productName": "Odyssey G5 32", "embedding": [0.2, 0.9, 0.0]},
        {"_id": 6, "productName": "WH-1000XM5", "embedding": [0.3, 0.8, 0.6]},
        {"_id": 25, "productName": "AirPods Pro", "embedding": [0.1, 0.9, 1.0]},
        {"_id": 3, "productName": "MX Keys", "embedding": [0.9, 0.1, 0.3]},
        {"_id": 19, "productName": "Huntsman Mini", "embedding": [0.2, 1.0, 0.3]},
        {"_id": 35, "productName": "Ergonomic Chair Pro", "embedding": [0.8, 0.2, 0.0]},
    ])
    create_search_index(product_vectors, SearchIndexModel(name="vectors", type="vectorSearch", definition={
        "fields": [{"type": "vector", "path": "embedding", "numDimensions": 3, "similarity": "euclidean"}]}))
    while not list(product_vectors.list_search_indexes("vectors"))[0].get("queryable"):
        time.sleep(3)
    print("vectors is ready")
    return (product_vectors,)


@app.cell
def _(product_vectors):
    # Nearest to the MacBook Air 13. Higher score = closer.
    for _doc in product_vectors.aggregate([
        {"$vectorSearch": {"index": "vectors", "path": "embedding", "queryVector": [0.8, 0.4, 0.9],
                           "numCandidates": 12, "limit": 4}},
        {"$project": {"_id": 0, "productName": 1, "score": {"$meta": "vectorSearchScore"}}},
    ]):
        print(_doc)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 14. Not on the free tier: `$where` (server-side JavaScript)
    """)
    return


@app.cell
def _(OperationFailure, products):
    try:
        print(list(products.find({"$where": "this.price > this.cost * 1.5"})))
    except OperationFailure as e:
        print("ERROR:", e.details["errmsg"])

    # The same condition without JavaScript: $expr compares two fields
    for _doc in products.find({"$expr": {"$gt": ["$price", {"$multiply": ["$cost", 1.5]}]}},
                           {"_id": 0, "productName": 1, "price": 1, "cost": 1}).limit(3):
        print(_doc)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 15. What's in the database
    """)
    return


@app.cell
def _(db):
    # system.buckets.visits: where the time series collection really keeps its data
    for name in sorted(db.list_collection_names()):
        print(f"{name:20} {db[name].estimated_document_count():5} documents")

    # To delete the demo database (and its two search indexes):
    # client.drop_database(DB_NAME)
    return


if __name__ == "__main__":
    app.run()
