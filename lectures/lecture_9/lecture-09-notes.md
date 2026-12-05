# Lecture 9 — Introduction to MongoDB, for analysts: Class Notes

*Scope: what a document database is and why MongoDB exists; its building blocks next to PostgreSQL's; reading with `find`; the traps that give wrong numbers without an error; the aggregation pipeline against SQL (`GROUP BY`, `HAVING`, computed columns, dates, `JOIN`, `CASE`, window functions); results into pandas; the data model seen as "the data you're given"; writes, validators, indexes and transactions in one table; when to choose which. The audience are business students who will **analyse** data, so most of the time goes on aggregation. Every Demo number below is from a real run of `lecture-09-notebook.py` on 2026-12-04: MongoDB 8.0.39 on a free Atlas cluster, pymongo 4.20.2, pandas 3.0.6, DuckDB 2.0.1 for the SQL side.*

**One sentence to carry through the lecture:**

> **MongoDB stores a whole thing in one document and checks nothing unless you ask. As an analyst, put the checks back yourself: look at the types, clean them in a view, and compare your totals with numbers you know.**

The students know PostgreSQL and SQL. Everything is introduced as "the same idea, said differently": every notebook cell runs the SQL query and then the MongoDB one, on the same data.

**Suggested time split (90 min):** what and why 10 · reading 10 · traps 15 · aggregation 30 · pandas 5 · modeling 10 · the rest + when to use 5 · exercises 5 (then at home).

---

## Part 0 — Setup

**MongoDB side: a free MongoDB Atlas cluster** (the instructor's; students can make their own the same way):

1. https://cloud.mongodb.com → create a cluster, **Free** tier.
2. *Database Access* → add a database user (user name, password).
3. *Network Access* → *Add Current IP Address* (without it the connection times out).
4. *Connect* → *Drivers* → copy the `mongodb+srv://…` connection string.
5. In `lecture_9/`: `cp .env.example .env`, fill in `MONGODB_USERNAME`, `MONGODB_PASSWORD`, `MONGODB_URI` (`.env` is in `.gitignore`).

Then `uv run marimo edit lectures/lecture_9/lecture-09-notebook.py`. The notebook works in one database, **`shop_demo`**: at the start it deletes it and prints `collections: []`, so every run, and every class, starts from nothing. A full run takes well under a minute.

**SQL side: DuckDB inside the notebook** (Lecture 8). It loads `data/*.csv` (the shop from Lectures 1–8, all of 2024: 600 orders, 965 order lines), money as `DECIMAL(10,2)`. The SQL is what you'd type in PostgreSQL; DuckDB is used only so the lecture needs one server, not two.

**The MongoDB data.** `data/orders.json` is the same 600 orders as documents, written by `steps/00-make-json.py` from the CSVs (same bytes every run). It is MongoDB Extended JSON: "JSON can only directly represent a subset of the types supported by BSON." "To preserve type information, MongoDB adds the following extensions to the JSON format", for example `{"$date": "2024-12-02T13:56:31Z"}`.[^ejson] pymongo's `bson.json_util` reads it back as real dates. `products` and `customers` are loaded from the CSVs in the notebook.

**The story in the data.** Two programs write orders: the till in the shops (`in_store`, 419 orders) writes numbers and dates; the website (`online`, 181 orders) writes `orderTotal` and `orderDate` **as text** (`"599.00"`, `"2024-12-02"`). Online orders have no salesperson: until a website update on 1 December the `employee` field is left out (164 orders); from then on the website writes `"employee": null` (17 orders). Nothing stops any of it. That's Traps 2, 3 and 4.

---

## Part 1 — What MongoDB is, and why it exists

### 1.1 A document database

MongoDB is "Classified as a NoSQL database product"; it "uses JSON-like documents (called BSON) with optional schemas".[^wiki] First released on 11 February 2009, developed by MongoDB Inc.[^wiki]

"A record in MongoDB is a document, which is a data structure composed of field and value pairs."[^intro] A value can be a number, a text, a date, a list, or another document: "The value of a field can be any of the BSON data types, including other documents, arrays, and arrays of documents."[^mongodoc] BSON is "a binary representation of JSON documents".[^mongodoc]

```js
{ orderID: 1516, orderDate: ISODate('2024-12-02T13:56:31Z'), channel: 'in_store',
  paymentMethod: 'card', status: 'completed',
  customer: { customerID: 3, name: 'Mariam Hakobyan', city: 'Yerevan' },
  employee: 'Nare Ghazaryan',
  items: [ { productID: 1,  product: 'ThinkPad X1 Carbon', quantity: 1, unitPrice: 1250,  discountPct: 0, lineTotal: 1250 },
           { productID: 18, product: 'K380',               quantity: 1, unitPrice: 39.99, discountPct: 0, lineTotal: 39.99 } ],
  orderTotal: 1289.99 }
```

That is one order, with a copy of its customer and its lines **inside** it. In our PostgreSQL schema the same order is spread over four tables: `orders`, `customers`, `employees`, `order_items` (notebook diagram *One order: a document, or four tables*).

### 1.2 Why: three problems it answers

1. **Programs think in objects, tables are flat.** A program holds an order as one nested object. Saving it in SQL means splitting it into rows of several tables; reading it back means `JOIN`s. MongoDB's own list of advantages: "Documents correspond to native data types in many programming languages." "Embedded documents and arrays reduce need for expensive joins that can slow down performance."[^intro]
2. **The shape changes.** A new field in SQL means `ALTER TABLE` for every row. In MongoDB, "Dynamic schemas support polymorphism, which allows varied structures among documents in the same collection."[^intro] "The flexible schema lets you evolve your data model without downtime, iterate quickly, and easily handle non-uniform data."[^intro]
3. **More data than one server.** "Vertical Scaling increases the capacity of a single server by using a more powerful CPU, adding more RAM, or expanding storage." "Horizontal Scaling involves dividing the system dataset and load over multiple servers". MongoDB does the second with *sharding*: "Sharding is a method for distributing data across multiple machines."[^sharding]

All three are reasons **for the application's developers**. The analyst inherits the result: data shaped for the app, with no types checked. Parts 3 and 6 are about what that means for your numbers.

### 1.3 The words, next to PostgreSQL's

| Relational (PostgreSQL) | MongoDB | In this lecture |
|---|---|---|
| database | database | `shop_demo` |
| table | **collection** | `orders`, `products`, `customers` |
| row | **document** | one order |
| column | **field** | `orderTotal`, `customer.city` |
| primary key | **`_id`**, "automatically set" | `_id: 7` for product 7 |
| foreign key + `JOIN` | **embedded document**, or `$lookup` | `customer: {...}` inside an order |
| `WHERE` | filter document: `find({...})`, `$match` | Part 2 |
| `GROUP BY` | **aggregation pipeline**, `$group` | Part 4 |
| `CREATE VIEW` | **view** | `orders_clean`, Part 3 |
| index | index | Part 7 |

The mapping is MongoDB's own ("SQL to MongoDB Mapping Chart").[^mongosql]

**Limits worth knowing.** "The maximum BSON document size is 16 mebibytes." "MongoDB supports no more than 100 levels of nesting for BSON documents."[^limits] On a free Atlas cluster: 0.5 GB of data, 100 operations per second, 500 connections, at most 50 stages in a pipeline.[^m0]

**Demo: creating the collections.** `collections before: []` → three `insert_many` → `collections after: ['customers', 'orders', 'products']`: orders 600, products 37, customers 30. No `CREATE` anywhere. **A CSV holds only text**: the notebook converts each product and customer field (`float(...)`, `int(...)`, `== "true"`, dates) before inserting, the job `CREATE TABLE` column types do in SQL. Order 1516 then comes back with one `find_one`, no `JOIN`.

---

## Part 2 — Read: `WHERE` becomes a filter document

`find(filter, projection)` = `SELECT projection FROM collection WHERE filter`.

| SQL | MongoDB |
|---|---|
| `price = 1100` | `{"price": 1100}` |
| `price > 700` · `>=` · `<` · `<=` · `<>` | `{"price": {"$gt": 700}}` · `$gte` · `$lt` · `$lte` · `$ne` |
| `brand IN ('Apple', 'Samsung')` / `NOT IN` | `{"brand": {"$in": [...]}}` / `$nin` |
| `a AND b` | `{"a": ..., "b": ...}` (both in one filter), or `{"$and": [a, b]}` |
| `a OR b` | `{"$or": [a, b]}` |
| `SELECT productName, price` | projection `{"productName": 1, "price": 1, "_id": 0}` |
| `ORDER BY price DESC LIMIT 5 OFFSET 5` | `.sort("price", -1).skip(5).limit(5)` |
| `email LIKE '%mail.ru'` | `{"email": {"$regex": "mail\\.ru$"}}` |
| `count(*) ... WHERE` | `count_documents({...})` |
| `SELECT DISTINCT city` | `distinct("city")` |

The operator names are MongoDB's query predicates: comparison `$eq $gt $gte $in $lt $lte $ne $nin`, logical `$and $nor $not $or`.[^operators]

**Demo:** laptops over 700, by price: ThinkPad X1 Carbon 1250, MacBook Air 13 1100, ZenBook 14 890, the same on both sides.

### 2.1 Inside a document: a dot instead of a `JOIN`

`"customer.city"` reaches into the embedded customer; `"items.product"` into every element of the `items` list. SQL needs a `JOIN` for each.

**Demo:** orders from Gyumri: **210** (SQL `orders JOIN customers`; MongoDB `{"customer.city": "Gyumri"}`). Orders with AirPods Pro: **28** (SQL `order_items JOIN products`; MongoDB `{"items.product": "AirPods Pro"}`).

### 2.2 The syntax you'll see elsewhere: mongosh

The MongoDB documentation, Compass and Stack Overflow show queries in **mongosh**: "The MongoDB Shell, `mongosh`, is a JavaScript and Node.js REPL environment for interacting with MongoDB deployments".[^mongosh] Python needs quotes around every key and operator.

| mongosh (docs, Compass) | Python (pymongo) |
|---|---|
| `db.products.find({ price: { $gt: 700 } })` | `mongo_db.products.find({"price": {"$gt": 700}})` |
| `.sort({ price: -1 })` | `.sort("price", -1)` |
| `true`, `false`, `null` | `True`, `False`, `None` |
| `db.orders.countDocuments({...})` | `mongo_db.orders.count_documents({...})` (snake_case) |
| `ISODate("2024-12-01")` | `datetime(2024, 12, 1)` |
| `db.orders.aggregate([ { $match: {...} } ])` | `mongo_db.orders.aggregate([{"$match": {...}}])` |

---

## Part 3 — Traps: wrong answers with no error

SQL checks every query against the table definitions and every value against its column type. MongoDB has no definitions, so these mistakes **give a number, not an error**. For an analyst they are the dangerous ones: the report looks fine.

| # | Trap | SQL | MongoDB | Demo |
|---|---|---|---|---|
| 1 | typo in a field name | `Binder Error` | 0 documents | `{"categroy": "Laptops"}` → 0 (correct: 4) |
| 2 | `NULL` vs missing | only `NULL` | `null` **or** no field | SQL 181; MongoDB 181 / 164 / 17 |
| 3 | numbers stored as text | impossible (`DECIMAL`) | comparisons and `$sum` skip the text | orders > 1000: SQL **39**, MongoDB **25** |
| 4 | dates stored as text | impossible (`DATE`) | a date range skips the text | December orders: SQL **86**, MongoDB **69** |
| 5 | an embedded copy goes stale | one copy | the copy in each order | Part 6 |

### Trap 1: a typo

A filter on a field that doesn't exist is a valid question, and nothing has the field.

```text
SQL ERROR: Binder Error: Referenced column "categroy" not found in FROM clause!
MongoDB:   0 documents, no error
correct:   4 documents
```

**Protect yourself:** look at a document first (`find_one`); check counts against a number you know.

### Trap 2: `NULL` vs a missing field

In SQL every row has every column; "no value" is `NULL`. In MongoDB a field can be `null` **or not there at all**. Online orders have no salesperson: the table has `employeeID` `NULL` for all 181. In MongoDB, 164 (before the website update) have **no `employee` field**, 17 (after it) have `"employee": null`.

- `{"employee": None}` "matches documents that contain the item field with a null value or do not contain the item field".[^nullq]
- `{"employee": {"$exists": False}}` "matches documents that do not contain the item field".[^nullq]

- `{"employee": {"$type": "null"}}` matches only the stored `null`s ("Returns a string that specifies the BSON type of the argument"[^mongotype]; `"null"` is a BSON type).

**Demo:** SQL `WHERE employeeID IS NULL` → **181**. MongoDB: `None` → **181** (null or missing), `$exists: False` → **164** (missing only), `$type: "null"` → **17** (null only). An analyst who counts "orders without a salesperson" with `$exists: False` misses the 17 newest ones.

### Trap 3: numbers stored as text

**Demo:** orders over 1,000: SQL **39**, MongoDB **25**. Why: "Inequality comparison operators use type bracketing: a comparison on a given BSON type filters out values of a different type."[^gt] The text totals are never compared with 1000.

`$type` ("Returns a string that specifies the BSON type of the argument"[^mongotype]) shows it, grouped per channel:

```text
{'_id': {'channel': 'in_store', 'orderTotal': 'double', 'orderDate': 'date'},   'orders': 419}
{'_id': {'channel': 'online',   'orderTotal': 'string', 'orderDate': 'string'}, 'orders': 181}
```

### Trap 4: dates stored as text

**Demo:** orders in December (`$gte` 1 Dec, `$lt` 1 Jan, as `datetime`): SQL **86**, MongoDB **69**: the 17 online ones are text, filtered out by the same type bracketing.

### The fix: a cleaning view

Clean once, in a view, and analyse the view, exactly like `CREATE VIEW orders_clean AS SELECT ..., CAST(orderTotal AS numeric) ...` in SQL. "A MongoDB view is a read-only queryable object whose contents are defined by an aggregation pipeline"; "MongoDB does not persist the view contents to disk. A view's content is computed on-demand when a client queries the view."[^views]

```python
mongo_db.create_collection("orders_clean", viewOn="orders", pipeline=[
    {"$addFields": {"orderTotal": {"$toDouble": "$orderTotal"},
                    "orderDate": {"$toDate": "$orderDate"}}},
])
```

`$toDouble` "Converts a value to a double."[^todouble] `$toDate` "Converts a value to a date."; "The string must be a valid date string, such as" `"2018-03-20"`.[^todate] **Demo:** on the view, orders over 1,000 → **39**, December orders → **86**, as in SQL.

The rest of the lecture analyses `orders_clean`. (Fixing the data itself is the developers' job: a validator, Part 7.)

---

## Part 4 — `GROUP BY` becomes the aggregation pipeline

"An aggregation pipeline consists of one or more stages that process documents." "Each stage performs an operation on the input documents."[^agg] "The aggregation pipeline maps to many common SQL aggregation operations."[^sqlagg]

| SQL | Pipeline stage |
|---|---|
| `FROM orders` | `mongo_db.orders.aggregate([...])` |
| `WHERE` | `$match` (before `$group`) |
| `GROUP BY a, b` + `count(*)`, `sum(x)`, `avg(x)` | `$group`, `_id: {"a": "$a", "b": "$b"}`, `{"$sum": 1}`, `{"$sum": "$x"}`, `{"$avg": "$x"}` |
| `HAVING` | `$match` (after `$group`) |
| `SELECT x, a * b AS c` | `$project` (keeps only what you list) · `$addFields` (keeps everything, adds) |
| `ORDER BY` / `LIMIT` | `$sort` / `$limit` |
| `date_trunc('month', d)` | `{"$dateTrunc": {"date": "$d", "unit": "month"}}` |
| `JOIN` | `$lookup` (+ `$unwind`) |
| `GROUP BY x ORDER BY count(*) DESC` | `$sortByCount` |
| `CASE` ranges + `GROUP BY` | `$bucket` |
| several queries at once | `$facet` |
| window functions (Lecture 6) | `$setWindowFields` |
| `CREATE VIEW` | `create_collection(name, viewOn=..., pipeline=[...])` |

The core rows (WHERE → `$match`, GROUP BY → `$group`, HAVING → `$match`, SELECT → `$project`, ORDER BY → `$sort`, LIMIT → `$limit`, SUM()/COUNT() → `$sum`, join → `$lookup`) are MongoDB's "SQL to Aggregation Mapping Chart".[^sqlagg] SQL clauses run in a fixed order whatever order you write them; **pipeline stages run in the order you list them** (diagram *SQL clauses → pipeline stages*).

### 4.1 Revenue per channel, and Trap 3 again

| completed orders | in_store | online |
|---|---|---|
| SQL `sum(orderTotal)` | 365, **100,222.48** | 164, **56,855.93** |
| MongoDB `$sum` on `orders` | 365, **100,222.48** | 164, **0** |
| MongoDB `$sum` on `orders_clean` | 365, **100,222.48** | 164, **56,855.93** |

"When you use $sum on a field that contains both numeric and non-numeric values, $sum ignores the non-numeric values and returns the sum of the numeric values."[^mongosum] The counts agree; only a total compared with a known number catches it (diagram *Numbers and text in one field*). Money is summed as doubles in MongoDB, so the notebook rounds with `{"$round": ["$revenue", 2]}`.

### 4.2 Computed columns: `$project` / `$addFields`

Lines and units per order: SQL `GROUP BY orderID` over `order_items`; MongoDB needs neither a `JOIN` nor a `GROUP BY`, because the lines are a list inside the order: `{"$size": "$items"}`, `{"$sum": "$items.quantity"}`. **Demo:** top 3 by units, same on both sides: 1384 (4 lines, 8 units, 137.09), 1526 (4, 7, 344.80), 1056 (4, 6, 69.94).

### 4.3 Group by month: `$dateTrunc`

`$dateTrunc` "Truncates a date."[^datetrunc] `{"$group": {"_id": {"$dateTrunc": {"date": "$orderDate", "unit": "month"}}, ...}}` = `GROUP BY date_trunc('month', orderDate)`. Only on `orders_clean`: on the raw collection the online dates are text. **Demo:** 12 months, identical to SQL, from January 35 orders / 9,902.54 to December 74 / 27,875.83.

### 4.4 Two keys, then `HAVING`

A compound `_id: {"customerID": "$customer.customerID", "name": "$customer.name"}` = `GROUP BY customerID, name`; a `$match` **after** `$group` = `HAVING`. **Demo:** customers with at least 30 completed orders: Armen Gevorgyan 44 (10,028.09), Davit Petrosyan 43 (8,838.85), Aram Vardanyan 38 (14,625.38), Karen Khachatryan 35 (7,994.26), Artur Baghdasaryan 33 (11,235.95). Same in SQL.

### 4.5 Grouping on a list: `$unwind` first

`$unwind` "Deconstructs an array field from the input documents to output a document for *each* element."[^unwind] After it, there is one document per order line, like the `order_items` table.

**The pitfall:** `{"$group": {"_id": "$items.product"}}` without `$unwind` groups by **the whole list**: **200** groups for 37 products, one per different list. Sorted by the key's length, the first group is `['USB-C Hub 7-in-1', 'USB Flash 128GB', 'HDMI 2.1 Cable 2m', 'M185']` with 2 orders: a "product" that is four products. (The biggest groups are one-product lists such as `['USB-C Cable 1m']`, 22 orders: orders that contain *only* that product, not the product's sales.)

**Demo (with `$unwind`):** top 5 products by units, same as SQL: USB-C Cable 1m 169, HDMI 2.1 Cable 2m 120, USB Flash 128GB 115, M185 80, Lightning Cable 72. (USB-C Hub 7-in-1 also has 72: both sides sort ties by name, `ORDER BY units DESC, product` / `{"units": -1, "_id": 1}`, or the 5th row changes between runs.)

### 4.6 `JOIN` → `$lookup` + `$unwind`

`$lookup` "Performs a left outer join to a collection in the *same* database"; it "adds a new array field to each input document."[^lookup] `$unwind` on that array then drops documents with no match ("If `false`, if `path` is null, missing, or an empty array, `$unwind` does not output a document." "The default value is `false`."[^unwind]), so:

| SQL | MongoDB |
|---|---|
| `JOIN products p ON p.productID = oi.productID` | `$lookup` + `$unwind: "$product"` |
| `LEFT JOIN products ...` | `$lookup` + `$unwind: {"path": "$product", "preserveNullAndEmptyArrays": True}` |

The join is on `items.productID` → `products._id`: an id, as in SQL. (Joining on a product **name** would work today and break when a product is renamed.)

**Demo:** revenue per category, all orders, same as SQL: Laptops 58,028.50, Phones 29,296.05, Audio 22,325.25, … Networking 2,280.75 (12 categories).

### 4.7 `$sortByCount`, `$bucket`, `$facet`

- `$sortByCount` "Groups incoming documents based on the value of a specified expression"; "The documents are sorted by `count` in descending order."[^sortbycount]
- `$bucket` "Categorizes incoming documents into groups, called buckets, based on a specified expression and bucket boundaries".[^bucket] SQL: a `CASE` with ranges, then `GROUP BY`. `boundaries: [0, 100, 500, 1000, 10000]` → buckets labelled by their lower bound.
- `$facet` "Processes multiple aggregation pipelines within a single stage on the same set of input documents."[^facet]

**Demo:** one `$facet` with both: payment methods card 341, cash 193, transfer 66; order sizes 0–100: 250 orders (12,159.42), 100–500: 243 (61,957.17), 500–1000: 67 (48,210.66), 1000+: 40 (55,443.66). SQL gives the same in two queries. (40 here vs 39 in Trap 3: one order is exactly 1,000.00, which `>= 1000` counts and `> 1000` doesn't.)

### 4.8 Window functions: `$setWindowFields`

`$setWindowFields` "Performs operations on a specified span of documents in a collection, known as a *window*".[^windows] `sortBy` is the `ORDER BY` inside `OVER (...)`; `window: {"documents": ["unbounded", "current"]}` is `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` ("A window where the lower and upper boundaries are specified relative to the position of the current document"; "The `"unbounded"` string for the first or last document position in the partition."[^windows]). `$shift` = `lag`/`lead`: it "Returns the value from an expression applied to a document in a specified position relative to the current document".[^shift]

**Demo:** monthly revenue, running total, previous month, same as SQL: Jan 9,902.54 / 9,902.54 / null; Feb 6,907.59 / 16,810.13 / 9,902.54; Mar 6,682.49 / 23,492.62 / 6,907.59; Apr 14,855.21 / 38,347.83 / 6,682.49.

---

## Part 5 — Into pandas

`list(cursor)` is a list of dicts; `pd.DataFrame(...)` works for flat results. Nested fields need `pd.json_normalize`: "Normalize semi-structured JSON data into a flat table." `record_path`: "Path in each object to list of records." `meta`: "Fields to use as metadata for each record in resulting table."[^jsonnorm] Nested names become dotted columns: `_id.month`, `customer.city`.

**Demo 1:** monthly revenue per channel (compound `_id`) → `json_normalize` → `pivot_table(index="_id.month", columns="_id.channel")`: 12 × 2, e.g. December in_store 20,686.07, online 7,189.76.

**Demo 2:** orders 1515 and 1516 with `record_path="items"`, `meta=["orderID", "channel", ["customer", "city"]]` → one row per order line (3 rows), the order's fields copied onto each: the `order_items` table rebuilt.

**PyMongoArrow** (`pip install pymongoarrow`; not installed in the course environment): "Applications using PyMongoArrow APIs that return query result-sets as `pandas.DataFrame` instances"; it "relies on a data schema to marshall query result sets into tabular form", e.g. `aggregate_pandas_all()`.[^arrow] Worth it for large results and fixed column types.

---

## Part 6 — Modeling: the data you're given

In SQL you normalise (Lecture 4): each thing in its own table; the design follows the data. A MongoDB design follows **how the application reads it**: "When developing a data model, analyze all of your application's read and write operations".[^best] "A core principle of data modeling in MongoDB is that data that's accessed together should be stored together."[^model]

| | Embed | Reference |
|---|---|---|
| what | the related data inside the document | an id, the data in another collection |
| when | read together; belongs to one parent; a bounded list (an order's lines) | used on its own; shared by many; changes often (a product) |
| gives | one read, no `JOIN`; "The ability to update related data in a single atomic write operation"[^embed] | one copy of the data |
| costs | copies: "frequently-accessed data is duplicated"[^embed] | `$lookup` to read it back |

**What it means for the analyst:**

1. The documents answer the **app's** questions, not yours. Anything not embedded takes a `$lookup` (the category in 4.6).
2. **Trap 5: an embedded copy is a snapshot.** "If you duplicate data in your schema, you need to decide how to keep your data consistent across multiple collections."[^best] Often nobody does: `customer.city` in an order is the city on the day of the order.

**Demo:** Anna Sargsyan (customer 1, completed orders worth 6,651.60) moves from Yerevan to Gyumri; `customers` is updated on both sides. Completed revenue per city:

| | Gyumri | Yerevan |
|---|---|---|
| SQL (`JOIN customers`: city today) | 53,650.74 | 81,567.48 |
| MongoDB, `customer.city` in the orders (city then) | **46,999.14** | **88,219.08** |
| MongoDB, `$lookup` to `customers` (city today) | 53,650.74 | 81,567.48 |

Neither is wrong; they answer different questions ("where were customers when they bought" vs "where do they live now"). The trap is not knowing which one your query answers. Ask the data's owners which fields are copies.

---

## Part 7 — The rest, in short

| Topic | SQL | MongoDB |
|---|---|---|
| insert | `INSERT` | `insert_one` / `insert_many` |
| update | `UPDATE ... SET` | `update_one` / `update_many(filter, {"$set": ...})`; also `$inc`, `$push`, `$unset` |
| insert or update | `INSERT ... ON CONFLICT DO UPDATE` | `update_one(..., upsert=True)` |
| delete | `DELETE` | `delete_one` / `delete_many` |
| types and rules | column types, `NOT NULL`, `CHECK` | optional `$jsonSchema` validator |
| index | `CREATE INDEX`; `EXPLAIN`: `Seq Scan` / `Index Scan` | `create_index`; `explain()`: `COLLSCAN` / `IXSCAN` |
| transaction | `BEGIN ... COMMIT` | one document is always atomic; several: `session.with_transaction(...)` |
| full-text search | `LIKE`, `tsvector` | Atlas Search (`$search`) |

**Validator.** "By default, documents in a collection don't need the same fields or data types." "Schema validation lets you create validation rules for your fields, such as allowed data types and value ranges."[^mongoschema] **Demo:** `checked_orders` with `orderTotal: {"bsonType": "double", "minimum": 0}` accepts `599.0` and refuses `"599.00"`: `MongoDB ERROR: Document failed validation`. A validator on `orders` would have stopped Traps 3 and 4 at the source.

**Transactions.** "In MongoDB, an operation on a single document is atomic."[^tx] An order with its lines inside needs no transaction; changes to several documents do, and "a distributed transaction incurs a greater performance cost over single document writes".[^tx]

---

## Part 8 — Exercises (in the notebook)

Each exercise cell shows the SQL and its answer; the student writes a pipeline in the list, and `check_exercise` compares the rows (order ignored, numbers to 2 decimals, `Decimal128` from `$toDecimal` accepted). An empty list prints the SQL answer and "write your pipeline". Students may change the collection argument (`mongo_orders` → `mongo_orders_clean`); exercises 2 and 4 say "which collection?".

1. Cancelled orders per payment method.
2. The average completed order per channel, rounded to 2 decimals. (Trap 3.)
3. Products with more than 70 units sold. (`$unwind`, `HAVING`.)
4. Revenue per category of completed orders in Q4. (Trap 4, `$lookup`.)

## Exercise key (instructor only)

All four were run against `shop_demo` with the notebook's checker on 2026-12-04: `✓ same as SQL`.

1. **card 13, cash 13, transfer 1.** On `mongo_orders`:
   `[{"$match": {"status": "cancelled"}}, {"$group": {"_id": "$paymentMethod", "orders": {"$sum": 1}}}]`
2. **in_store 274.58, online 346.68.** Must use `mongo_db.orders_clean` (change the cell's collection):
   `[{"$match": {"status": "completed"}}, {"$group": {"_id": "$channel", "avg_order": {"$avg": "$orderTotal"}}}, {"$addFields": {"avg_order": {"$round": ["$avg_order", 2]}}}]`
   On `orders`, online's `$avg` is `None`: every value was text and skipped, so there's nothing to average. Also accepted: staying on `orders` with `{"$avg": {"$toDecimal": "$orderTotal"}}` (checked: ✓).
3. **6 products:** USB-C Cable 1m 169, HDMI 2.1 Cable 2m 120, USB Flash 128GB 115, M185 80, Lightning Cable 72, USB-C Hub 7-in-1 72.
   `[{"$unwind": "$items"}, {"$group": {"_id": "$items.product", "units": {"$sum": "$items.quantity"}}}, {"$match": {"units": {"$gt": 70}}}]`
4. **12 categories,** e.g. Laptops 20,172.50, Phones 8,011.35, Monitors 5,157.20, Audio 4,565.00. On `orders_clean`:
   `[{"$match": {"status": "completed", "orderDate": {"$gte": datetime(2024, 10, 1, tzinfo=timezone.utc)}}}, {"$unwind": "$items"}, {"$lookup": {"from": "products", "localField": "items.productID", "foreignField": "_id", "as": "product"}}, {"$unwind": "$product"}, {"$group": {"_id": "$product.category", "revenue": {"$sum": "$items.lineTotal"}}}, {"$addFields": {"revenue": {"$round": ["$revenue", 2]}}}]`
   On `orders`, the date filter silently drops the online orders: Laptops 11,960.00 instead of 20,172.50.

---

## Part 9 — When to use which (the one idea to leave the room with)

| | PostgreSQL | MongoDB |
|---|---|---|
| data shape | rows in related tables | documents with their parts inside |
| schema | fixed, checked on every write | flexible; checked only with a validator |
| reading one "thing" | `JOIN`s | one document |
| questions across many things | any `JOIN`, any `GROUP BY` | the pipeline; `$lookup` when data is split |
| a typo, a wrong type, a stale copy | an error, or impossible | no error: a wrong or empty result (Part 3) |
| growing bigger | mostly a bigger server | more servers (sharding) |

Good fits for MongoDB: data that is naturally a document (an order with its lines, a product catalogue where each category has different attributes, events from an app), whose shape changes often, read one document at a time. Poor fits: data with many relationships queried in many directions, reporting and accounting where every rule must hold.

> **Relational is the default. When you analyse MongoDB data, add back the checks SQL gave you for free: look at the types, clean them in a view, and compare your totals with numbers you already know.**

---

## Open questions / TODO

- **The SQL side is DuckDB, not PostgreSQL**, to keep one server. The queries are written to run unchanged in PostgreSQL, but they were run only in DuckDB.
- **PyMongoArrow** is only mentioned; adding it to `pyproject.toml` would allow a demo.
- **The old Lecture 9** (transactions, Redis, MongoDB, pgvector, graph) is in `backup/lecture_9-transactions-beyond-relational/` (not in git).
- **`tasks/mongodb-atlas/`** holds a longer, developer-oriented MongoDB notebook (writes, transactions, change streams, time series, GridFS, Atlas Search and Vector Search); its future is undecided.

[^wiki]: Wikipedia, *MongoDB*: "Classified as a NoSQL database product, MongoDB uses JSON-like documents (called BSON) with optional schemas."; infobox: Developer MongoDB Inc., release February 11, 2009. https://en.wikipedia.org/wiki/MongoDB
[^intro]: MongoDB manual, *Introduction to MongoDB*: "A record in MongoDB is a document, which is a data structure composed of field and value pairs."; "Documents correspond to native data types in many programming languages."; "Embedded documents and arrays reduce need for expensive joins that can slow down performance."; "Dynamic schemas support polymorphism, which allows varied structures among documents in the same collection."; "The flexible schema lets you evolve your data model without downtime, iterate quickly, and easily handle non-uniform data." https://www.mongodb.com/docs/manual/introduction/
[^mongodoc]: MongoDB manual, *Documents*: "MongoDB stores data records as BSON documents"; BSON is "a binary representation of JSON documents"; "The value of a field can be any of the BSON data types, including other documents, arrays, and arrays of documents." https://www.mongodb.com/docs/manual/core/document/
[^sharding]: MongoDB manual, *Sharding*: "Sharding is a method for distributing data across multiple machines."; "Vertical Scaling increases the capacity of a single server by using a more powerful CPU, adding more RAM, or expanding storage."; "Horizontal Scaling involves dividing the system dataset and load over multiple servers, adding more servers to increase capacity as required." https://www.mongodb.com/docs/manual/sharding/
[^mongosql]: MongoDB manual, *SQL to MongoDB Mapping Chart*: database → database; table → collection; row → document or BSON document; column → field; index → index; table joins → $lookup, embedded documents; primary key: "In MongoDB, the primary key is automatically set to the _id field."; aggregation (e.g. group by) → aggregation pipeline. https://www.mongodb.com/docs/manual/reference/sql-comparison/
[^limits]: MongoDB manual, *MongoDB Limits and Thresholds*: "The maximum BSON document size is 16 mebibytes."; "MongoDB supports no more than 100 levels of nesting for BSON documents. Each object or array adds a level." https://www.mongodb.com/docs/manual/reference/limits/
[^m0]: Atlas docs, *Atlas Free Cluster Limits*: "Free clusters: 0.5 GB"; "Free clusters: 100 operations per second"; "Free clusters can only have a maximum of 500 connections."; "Aggregation pipelines on Free clusters can have a maximum of 50 stages." https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/
[^ejson]: MongoDB manual, *MongoDB Extended JSON (v2)*: "JSON can only directly represent a subset of the types supported by BSON."; "To preserve type information, MongoDB adds the following extensions to the JSON format."; relaxed date form `{"$date":"2019-08-11T17:54:14.692Z"}`. https://www.mongodb.com/docs/manual/reference/mongodb-extended-json/
[^mongosh]: MongoDB Shell docs: "The MongoDB Shell, `mongosh`, is a JavaScript and Node.js REPL environment for interacting with MongoDB deployments". https://www.mongodb.com/docs/mongodb-shell/
[^operators]: MongoDB manual, *Query Predicates*: comparison `$eq`, `$gt`, `$gte`, `$in`, `$lt`, `$lte`, `$ne`, `$nin`; logical `$and`, `$nor`, `$not`, `$or`. https://www.mongodb.com/docs/manual/reference/operator/query/
[^nullq]: MongoDB manual, *Query for Null or Missing Fields* (PyMongo): "The { item : None } query matches documents that contain the item field with a null value or do not contain the item field."; "The { item : { $exists: False } } query matches documents that do not contain the item field". https://www.mongodb.com/docs/manual/tutorial/query-for-null-fields/
[^gt]: MongoDB manual, *$gt*: "Inequality comparison operators use type bracketing: a comparison on a given BSON type filters out values of a different type." https://www.mongodb.com/docs/manual/reference/operator/query/gt/
[^mongotype]: MongoDB manual, *$type (aggregation)*: "Returns a string that specifies the BSON type of the argument." https://www.mongodb.com/docs/manual/reference/operator/aggregation/type/
[^views]: MongoDB manual, *Views*: "A MongoDB view is a read-only queryable object whose contents are defined by an aggregation pipeline"; "MongoDB does not persist the view contents to disk. A view's content is computed on-demand when a client queries the view." https://www.mongodb.com/docs/manual/core/views/
[^todouble]: MongoDB manual, *$toDouble*: "Converts a value to a double."; "If the value is null or missing, $toDouble returns null." https://www.mongodb.com/docs/manual/reference/operator/aggregation/toDouble/
[^todate]: MongoDB manual, *$toDate*: "Converts a value to a date."; "The string must be a valid date string, such as:" "2018-03-20". https://www.mongodb.com/docs/manual/reference/operator/aggregation/toDate/
[^agg]: MongoDB manual, *Aggregation Pipeline*: "An aggregation pipeline consists of one or more stages that process documents."; "Each stage performs an operation on the input documents." https://www.mongodb.com/docs/manual/core/aggregation-pipeline/
[^sqlagg]: MongoDB manual, *SQL to Aggregation Mapping Chart*: "The aggregation pipeline maps to many common SQL aggregation operations."; table rows WHERE → $match, GROUP BY → $group, HAVING → $match, SELECT → $project, ORDER BY → $sort, LIMIT → $limit, SUM() → $sum, COUNT() → $sum and $sortByCount, join → $lookup. https://www.mongodb.com/docs/manual/reference/sql-aggregation-comparison/
[^mongosum]: MongoDB manual, *$sum (aggregation accumulator)*: "When you use $sum on a field that contains both numeric and non-numeric values, $sum ignores the non-numeric values and returns the sum of the numeric values." https://www.mongodb.com/docs/manual/reference/operator/aggregation/sum/
[^datetrunc]: MongoDB manual, *$dateTrunc*: "Truncates a date." https://www.mongodb.com/docs/manual/reference/operator/aggregation/dateTrunc/
[^unwind]: MongoDB manual, *$unwind*: "Deconstructs an array field from the input documents to output a document for each element."; preserveNullAndEmptyArrays: "If false, if path is null, missing, or an empty array, $unwind does not output a document."; "The default value is false." https://www.mongodb.com/docs/manual/reference/operator/aggregation/unwind/
[^lookup]: MongoDB manual, *$lookup*: "Performs a left outer join to a collection in the same database"; "The $lookup stage adds a new array field to each input document." https://www.mongodb.com/docs/manual/reference/operator/aggregation/lookup/
[^sortbycount]: MongoDB manual, *$sortByCount*: "Groups incoming documents based on the value of a specified expression,"; "The documents are sorted by count in descending order." https://www.mongodb.com/docs/manual/reference/operator/aggregation/sortByCount/
[^bucket]: MongoDB manual, *$bucket*: "Categorizes incoming documents into groups, called buckets, based on a specified expression and bucket boundaries and outputs a document per each bucket." https://www.mongodb.com/docs/manual/reference/operator/aggregation/bucket/
[^facet]: MongoDB manual, *$facet*: "Processes multiple aggregation pipelines within a single stage on the same set of input documents." https://www.mongodb.com/docs/manual/reference/operator/aggregation/facet/
[^windows]: MongoDB manual, *$setWindowFields*: "Performs operations on a specified span of documents in a collection, known as a window"; documents window: "A window where the lower and upper boundaries are specified relative to the position of the current document read from the collection."; "The "unbounded" string for the first or last document position in the partition." https://www.mongodb.com/docs/manual/reference/operator/aggregation/setWindowFields/
[^shift]: MongoDB manual, *$shift*: "Returns the value from an expression applied to a document in a specified position relative to the current document". https://www.mongodb.com/docs/manual/reference/operator/aggregation/shift/
[^jsonnorm]: pandas docs, *pandas.json_normalize*: "Normalize semi-structured JSON data into a flat table."; record_path: "Path in each object to list of records."; meta: "Fields to use as metadata for each record in resulting table." https://pandas.pydata.org/docs/reference/api/pandas.json_normalize.html
[^arrow]: PyMongoArrow docs, *Get Started*: "PyMongoArrow relies on a data schema to marshall query result sets into tabular form."; "Applications using PyMongoArrow APIs that return query result-sets as pandas.DataFrame instances"; example of "the aggregate_pandas_all() method". https://www.mongodb.com/docs/languages/python/pymongo-arrow-driver/current/get-started/
[^best]: MongoDB manual, *Data Modeling Best Practices*: "When developing a data model, analyze all of your application's read and write operations"; "If you duplicate data in your schema, you need to decide how to keep your data consistent across multiple collections." https://www.mongodb.com/docs/manual/data-modeling/best-practices/
[^model]: MongoDB manual, *Data Modeling*: "A core principle of data modeling in MongoDB is that data that's accessed together should be stored together." https://www.mongodb.com/docs/manual/data-modeling/
[^embed]: MongoDB manual, *Embedded Data*: embedding benefits include "Better performance for read operations" and "The ability to update related data in a single atomic write operation"; "Embedded data models are often considered denormalized"; "frequently-accessed data is duplicated in multiple collections." https://www.mongodb.com/docs/manual/data-modeling/embedding/
[^mongoschema]: MongoDB manual, *Schema Validation*: "MongoDB uses a flexible schema model. By default, documents in a collection don't need the same fields or data types."; "Schema validation lets you create validation rules for your fields, such as allowed data types and value ranges." https://www.mongodb.com/docs/manual/core/schema-validation/
[^tx]: MongoDB manual, *Transactions*: "In MongoDB, an operation on a single document is atomic."; "In most cases, a distributed transaction incurs a greater performance cost over single document writes, and the availability of distributed transactions should not be a replacement for effective schema design." https://www.mongodb.com/docs/manual/core/transactions/
