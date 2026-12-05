# Lecture 9 — Q&A Rehearsal: Introduction to MongoDB, for analysts

*Questions students are likely to ask, with a short answer for each. Numbers are from the notebook run of 2026-12-04 (MongoDB 8.0.39 on a free Atlas cluster, DuckDB 2.0.1); sources are in the notes.*

---

**1. Is MongoDB "better" than PostgreSQL?**
No, different. It stores a whole thing (an order with its lines) in one document and checks nothing unless you ask. PostgreSQL splits it into tables and checks every write. Relational stays the default; MongoDB fits when the data really is document-shaped.

**2. Why should an analyst learn MongoDB at all?**
Because companies store app data in it, and sooner or later someone asks you for numbers from it. You won't design it; you'll query what's there, so the lecture is mostly about reading and aggregating, and about the traps.

**3. What does "NoSQL" mean? Does MongoDB have no query language?**
It has one: filters and pipelines. "NoSQL" is a label for databases that aren't relational tables queried with SQL. MongoDB's queries are documents themselves: `{"price": {"$gt": 700}}`.

**4. Is a document just JSON?**
It looks like JSON; it's stored as BSON, which has more types: dates, `ObjectId`, integers vs doubles. In a file, Extended JSON keeps those types: `{"$date": "2024-12-02T13:56:31Z"}`.

**5. The docs write `db.orders.find({ price: { $gt: 700 } })`. Why does ours look different?**
That's mongosh, MongoDB's JavaScript shell. Python is the same query with quotes around keys and operators, `True`/`None` instead of `true`/`null`, and snake_case names (`count_documents`). Part 2 has the table.

**6. What happens if I misspell a field name?**
No error, just no results: `{"categroy": "Laptops"}` → 0. SQL says `column "categroy" not found`. Look at a document first, and check counts against numbers you know.

**7. Why did MongoDB find 25 orders over 1,000 and SQL 39?**
The website saved its totals as text (`'599.00'`). A comparison like `$gt` only compares values of the same type ("type bracketing"), so the text totals are skipped, silently. `$type` shows it: online `orderTotal` is `string`.

**8. Why was the online revenue 0?**
Same cause: `$sum` ignores non-numbers. 164 completed online orders worth 56,855.93 summed to 0. The cleaning view (`$toDouble`) fixes it.

**9. Why not just fix the data instead of making a view?**
As an analyst you usually can't write to the production database. A view fixes it for every query you run, without changing the data. The real fix (a validator, and the website writing numbers) belongs to the developers.

**10. What is the difference between `null` and a missing field?**
`{"employee": null}` can be stored, or the field can be absent. `{"employee": None}` finds both (181), `{"$exists": False}` only absent ones (164), `{"$type": "null"}` only stored nulls (17: the website writes them since its December update). SQL has one answer: 181.

**11. How do I do a `JOIN`?**
First check whether the data is already inside the document (customer, lines). If not, `$lookup` + `$unwind` is an INNER JOIN; add `preserveNullAndEmptyArrays: True` for a LEFT JOIN. Join on ids (`productID`), not names.

**12. Why did grouping by `$items.product` give lists?**
`items` is a list, so `$items.product` is a list of names per order, and `$group` groups by the whole list. `$unwind` first: one document per line.

**13. Can MongoDB do window functions like in Lecture 6?**
Yes: `$setWindowFields`. `sortBy` is the `ORDER BY` in `OVER`, `window: {"documents": ["unbounded", "current"]}` is a running total, `$shift` is `lag`/`lead`.

**14. How do I get the result into pandas?**
`pd.DataFrame(list(cursor))` for flat results, `pd.json_normalize(...)` for nested ones: `customer.city` becomes a column; `record_path="items"` gives one row per order line. For big data, PyMongoArrow.

**15. Revenue by city disagreed with SQL after Anna moved. Which is right?**
Both, for different questions. The `customer.city` in an order is a copy from the day of the order; `customers` has today's city. Know which one your query reads, and ask the data's owners which fields are copies.

**16. Who decides what is embedded?**
The developers, based on what the application reads together. That's why the data doesn't always fit an analyst's question: the category isn't in the order, so it takes a `$lookup`.

**17. Does MongoDB have transactions? Types? Indexes?**
Yes to all, briefly (Part 7): one document is always all-or-nothing, several need a transaction; types only with a validator; indexes work like PostgreSQL's (`COLLSCAN` ≈ `Seq Scan`, `IXSCAN` ≈ `Index Scan`).

**18. Why does the SQL run in DuckDB, not PostgreSQL?**
To need only one server (Atlas) in class. The SQL is written as you'd type it in PostgreSQL; DuckDB is the engine from Lecture 8.

**19. Is Atlas free? What are the limits?**
The free cluster: 0.5 GB of data, 100 operations per second, 500 connections, 50 stages per pipeline. Enough for a course.

**20. When would a company choose MongoDB?**
Product catalogues where each category has different attributes, app data that is naturally nested, events and logs whose shape changes. For accounting, reporting across many related tables, or strict rules, PostgreSQL.
