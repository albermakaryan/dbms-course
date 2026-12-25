# Lecture 11 — Q&A Rehearsal: from one database to a data platform

*Questions students are likely to ask, with a short answer for each. Numbers are from the runs of 2026-12-11 and 2026-12-12 (PostgreSQL 18, DuckDB 2.0.1). Lecture 10 has its own file for transactions and views.*

---



**1. OLTP, OLAP: do I have to choose?**
A company has both: the shop's database (OLTP) and a warehouse or lakehouse for analysis (OLAP), with a copy in between. As an analyst, you work on the OLAP side.

**2. Warehouse, lake, lakehouse: which one is "right"?**
Warehouse: tables, SQL, managed for you. Lake: cheap files, any format, no transactions. Lakehouse: the lake's files with tables and transactions on top. Many companies have more than one. For an analyst they all end up as SQL on tables.

**3. Why is a load that ran twice not caught by the lake?**
Because a lake is just a folder. Reading `*.parquet` reads every file there; nothing knows that two files are the same load, and the second one has a random name that gives no hint (3.2: 184,954.24 instead of 157,078.41). A careful job replaces the month's folder instead of appending, so it can run twice (3.2 shows it: 600 orders, 0 duplicates), but readers during the rewrite see half a month, and a failed rewrite leaves it broken. A table format (Iceberg, Delta Lake, DuckLake) makes the reload one transaction; a data test catches the duplicates.

**4. Is DuckLake what companies use?**
Rarely. It's a simple format (1.0 in April 2026) that runs on a laptop and is easy to look inside, used here to show the idea. At work it is Apache Iceberg (read by Snowflake, BigQuery, AWS, Databricks) or Delta Lake on Databricks; the idea is the same: Parquet files plus a catalog.

**5. Why does `SELECT * … LIMIT 10` cost money in BigQuery?**
BigQuery bills the bytes of the columns a query reads, and `LIMIT` doesn't reduce them (except on clustered tables). Name the columns; use the table preview to look at the data.

**6. Do I need to learn dbt?**
Not for this course. Know the idea: transformations are SQL `SELECT`s in files (views), run in layers raw → staging → marts, with tests. If you can write views, you can read a dbt project.

**7. What is a data test, really?**
A query that returns the rows that break a rule: duplicate ids, missing values, unknown statuses, a total that doesn't match the source. 0 rows = pass; for a reconciliation, a difference of 0 = pass (Part 5).

**8. Which tools should I learn: Snowflake, BigQuery, Power BI…?**
Whatever your company uses. The tool names change; SQL, views, transactions and "check the total" stay.

**9. Why copy the data at all? Readers don't block writers in PostgreSQL, and `REPEATABLE READ` keeps a report stable.**
True, and that's not why companies copy. The reasons: heavy reports take CPU and disk from the shop (load); analysis joins many sources (the shop, MongoDB, files, APIs); the copy can keep history the shop overwrites; analysis wants a star schema in column storage; and analysts don't get access to production (Part 1).

**10. The incremental load ran, but the warehouse still shows the returned order as completed. Why?**
It copies only orders whose id is new (`NOT IN`); order 1542 isn't new, it changed. The warehouse keeps 157,078.41 while the shop says 155,208.41, with no error (2.3). Fixes: a full reload, a `MERGE` of the rows changed since the last load (the shop needs an `updated_at` column; deleted orders are still missed), or change data capture.

**11. Why doesn't staging filter to completed orders?**
In dbt's convention staging is one cleaned view per source table: names and types, no joins, no business rules. "Completed only" is a business rule; it lives once, in the mart (`fct_sales`), so another mart can use the same clean rows with another rule (2.2).
