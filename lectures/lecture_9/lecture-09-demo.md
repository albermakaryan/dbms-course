# Lecture 9 — Demo run sheet (instructor)

Everything runs in one notebook: `lecture-09-notebook.py`. MongoDB is a free Atlas cluster; the SQL side runs in DuckDB inside the notebook, so no local server is needed.

## Once: the Atlas cluster and `.env`

1. https://cloud.mongodb.com → a cluster on the **Free** tier.
2. *Database Access* → a database user (name + password).
3. *Network Access* → *Add Current IP Address*. **In a new classroom, add that network's IP too**, or the connection times out.
4. *Connect* → *Drivers* → copy the `mongodb+srv://…` string.
5. From `lectures/lecture_9/`:
   ```bash
   cp .env.example .env      # then fill MONGODB_USERNAME, MONGODB_PASSWORD, MONGODB_URI
   ```
   `.env` is in `.gitignore`.

## Before class (2 minutes)

```bash
cd ~/Desktop/teaching/dbms-course/lectures/lecture_9
uv run marimo edit lecture-09-notebook.py
```

Open the URL it prints (not an old browser tab). Check: no red cells; Trap 3 shows `MongoDB big_orders: 25`; 4.1 shows `online ... 'revenue': 0`, then 56855.93.

## In class

The notebook deletes `shop_demo` at the start and prints `collections: []`. To show creation live, re-run the notebook from the top.

| Part | Point at |
|---|---|
| 0 | SQL: 5 tables, 600 orders. MongoDB: `collections: []` |
| 1 | the 4-table `JOIN` for order 1516 vs one document; `collections before: []` → `after: [...]` |
| 2 | filters as documents; Gyumri 210 and AirPods 28 with a dot, no `JOIN`; the mongosh ↔ Python table |
| 3 | the five traps: typo 0 vs 4; SQL 181 vs MongoDB **181 / 164 / 17**; **39 vs 25**; `$type` table; **86 vs 69**; the view fixes both (39, 86) |
| 4.1 | online revenue **0** on `orders`, 56,855.93 on `orders_clean` |
| 4.2–4.4 | `$size` / `$sum` on a list; `$dateTrunc` 12 months = SQL; compound `_id` + `$match` after `$group` = `HAVING` |
| 4.5 | the list-as-key pitfall: a four-product list as one "product", 200 groups for 37 products; then `$unwind` |
| 4.6 | `$lookup` on `productID` + `$unwind` = INNER JOIN; categories = SQL |
| 4.7–4.8 | `$facet` with `$sortByCount` + `$bucket`; `$setWindowFields` = Lecture 6's `OVER` |
| 5 | `json_normalize` → pivot; `record_path="items"` rebuilds `order_items` |
| 6 | Anna moves: Gyumri 53,650.74 (today) vs 46,999.14 (copy in the orders) |
| 7 | the table; the validator refusing `"599.00"` |
| 8 | exercises: an empty list prints the SQL answer; key in the notes |

## If something goes wrong

- **The notebook looks like an old version:** the terminal may be in a moved folder (its prompt shows the old path). Run `cd "$PWD"`, or `./clean.sh` from the repo root, which lists marimo servers and terminals running in old folders.
- **Connection timeout:** your IP isn't in *Network Access*.
- **`KeyError: 'MONGODB_URI'`:** `.env` isn't filled in (or not in `lectures/lecture_9/`).
- **`collection already exists` (orders_clean):** a cell was re-run without the reset; re-run from the reset cell.
