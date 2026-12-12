# Lecture 10 — Q&A Rehearsal: Numbers you can trust, transactions and views

*Questions students are likely to ask, with a short answer for each. Numbers are from the runs of 2026-12-10 and 2026-12-11 (PostgreSQL 14 and 18, DuckDB 2.0.1); sources are in the notes.*

---

### Transactions and views (Parts 1–2)

**1. I'm an analyst, I only read data. Why do I need transactions?**
Three reasons from today: you will fix data sometimes (`BEGIN` first, 1.2); your query can hang because someone else left a transaction open (1.4); and a report of several queries can disagree with itself unless it runs in one transaction (1.3).

**2. I typed `BEGIN` and now nothing works: "current transaction is aborted".**
A statement in your transaction failed. PostgreSQL ignores everything until you end the transaction. Type `ROLLBACK` and start again.

**3. What if I forget to `COMMIT`?**
Nobody else sees your change, and the rows you changed stay locked, so others wait (1.4). If you close the connection, the change is thrown away. Always end with `COMMIT` or `ROLLBACK`.

**4. Can I undo a `DELETE` after `COMMIT`?**
In PostgreSQL, not with SQL: that's why the habit is check-before-commit. You'd need a backup. A lakehouse can (time travel, Lecture 11, 3.4); a plain database can't.

**5. Does `SELECT` need a transaction?**
One query is already its own transaction. Several queries that must agree (a report) belong in one `REPEATABLE READ` transaction (1.3).

**6. Why doesn't PostgreSQL use Repeatable Read always?**
Read Committed is the default. Under Repeatable Read a *writing* transaction can fail when someone else changed the same rows, and must be retried (PostgreSQL docs, 13.2 Transaction Isolation). For a read-only report that risk doesn't apply, so use it there.

**7. I updated a table from Python and the change is gone. Why?**
Python libraries (psycopg, SQLAlchemy) open a transaction for you and don't commit unless you say so. Closing the connection without `commit()` throws the change away (1.4). Use a `with` block or call `commit()`.

**8. My query hangs. How do I find out who is holding it?**
Usually someone left a transaction open: a notebook, a script, a SQL client in manual commit (1.4). `pg_stat_activity` lists the sessions; the suspect is the one `idle in transaction`. As an ordinary user you see full details only for your own sessions (other rows show `<insufficient privilege>`), so ask your DBA: the role `pg_read_all_stats` shows everything.

**9. What's the difference between a view and a table?**
A table stores rows. A view stores a query and runs it every time you read it, so it's always current and takes no space (2.2).

**10. Is a view slower than a table?**
It runs its query each time, so it takes as long as that query. If that's too slow for a dashboard, use a materialized view, and refresh it.

**11. When should I refresh a materialized view?**
As often as the dashboard needs to be current: after each load, every hour, every night. Show the time of the last refresh next to the number.

**12. Why did the view miss the new column?**
`SELECT *` was turned into a fixed column list when the view was created (2.5). Recreate the view; better, name the columns.

**13. Why could the analyst read `sales` but not `orders`?**
A view reads its tables with its owner's rights. Giving analysts views, not tables, is the usual way to share exactly the agreed data (2.7).

**14. What is ACID, and which part matters to me? (1.5)**
The four promises of a transaction: Atomicity (all or nothing), Consistency (the rules still hold), Isolation (running at once, as if one after the other), Durability (committed = kept). An analyst relies most on A (a half-saved change never reaches the report, 1.1) and I (a report of several queries should see one moment: 1.3 shows what goes wrong without it).
