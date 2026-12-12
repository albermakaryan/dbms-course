# Task: from the shop's app database to a file

The shop's app keeps its orders in MongoDB. The analytics team wants them as a file: **one row per order line**, in Parquet, so they can analyse it with whatever they use. Before you extract anything, check in MongoDB that the data is what you think it is; after it, answer the team's first questions from the file. Try everything in the notebook first, then write it as a script that can run as part of a pipeline.

**Tools: your choice.** What's needed: MongoDB pipelines for the checks and the extract (pymongo), a Parquet file, and a pipeline that runs with one command (`python main.py`). Everything else is up to you: polars, pandas or DuckDB for the file and the analytics; Jupyter, VS Code or any editor. The layout below is a suggestion that `main.py` already follows; change it if you prefer another, as long as the steps and the results are there.

```
mongodb-atlas/
  task.md                      this file
  README.md                    setup: Atlas cluster, Python packages, .env
  requirements.txt             the packages the examples use (pip install -r requirements.txt)
  .env                         MONGODB_USERNAME, MONGODB_PASSWORD, MONGODB_URI, MONGODB_DB (from .env.example)
  explore.ipynb                Jupyter notebook: its first cells check .env and fill your database; working examples
  setup/                       check_setup.py, load_data.py (ready to use, called by explore.ipynb)
  data/                        the shop's data: orders.json, products.csv, customers.csv, newsletter_signups.csv
  main.py                      the pipeline: the filters, then calls steps 1–4 (ready to use)
  scripts/                     one file per function, called by main.py
    connect.py                 connect(): log in, return your database
    run_checks.py              step 1: run_checks(mongo_db)
    extract.py                 step 2: extract(mongo_db, start, end, channels)
    reconcile.py               step 3: reconcile(mongo_db, order_lines, start, end, channels)
    analyse.py                 step 4: analyse()
  queries/
    checks/                    step 1: one pipeline per question
      1_orders_by_channel_status.json
      2_field_types.json
      3_date_range.json
      4_duplicate_customers.json
    extract/
      order_lines.json         step 2: the extract pipeline
    analytics/                 step 4: one query per question (DuckDB SQL), each reading results/raw/order_lines.parquet
      monthly_revenue.sql
      channels.sql
      employees.sql
      top_products.sql
  results/
    raw/
      order_lines.parquet      written in step 2
    analytics/                 written in step 4, one file per query
      monthly_revenue.csv
      channels.csv
      employees.csv
      top_products.csv
```

**The data.** Everyone fills their own database: the setup cells of `explore.ipynb` do it (README, step 5). It loads `data/` into `orders` (600 orders of 2024, each with a copy of its customer and its lines in `items`), `products` (37) and `customers` (38). It has the quirks you met in Lecture 9.

**Code.** Write each function in its file in `scripts/` (`connect` too: read `.env` with python-dotenv, then pymongo; `setup/load_data.py` shows one way). `main.py` is ready: it imports them and runs them in order.

**Query files.** Each file in `queries/checks/` and `queries/extract/` holds a question, the collection to read and a pipeline, in JSON (MongoDB Extended JSON: every key in double quotes; a date is `{"$date": "2024-07-01T00:00:00Z"}`):
```json
{
  "question": "How many orders are there per channel and status?",
  "collection": "orders",
  "pipeline": [
    {"$group": {"_id": "$channel", "orders": {"$sum": 1}}}
  ]
}
```
Read a file in Python with `bson.json_util.loads(...)` (it turns `{"$date": ...}` into a date). Try pipelines in `explore.ipynb`: it has a working example of each stage you need. Then copy them into the files.

**Filters.** At the top of `main.py`, as variables, never written in the query files. `main.py` passes them to `extract` and `reconcile` as `start`, `end`, `channels`:
```python
START = datetime(2024, 1, 1, tzinfo=timezone.utc)     # orderDate >= START
END = datetime(2025, 1, 1, tzinfo=timezone.utc)       # orderDate < END
CHANNELS = ["in_store", "online"]                     # which channels to extract
```

**1. Check.** Write the four pipelines in `queries/checks/`, answering each file's question. `scripts/run_checks.py` runs each one and prints the question and the result. Look at the results: what will the extract and the reconcile have to handle? (Check 4 is about `customers`, which the extract doesn't read: it's a data-quality finding to report to the team, not something to fix here.)

**2. Extract.** `queries/extract/order_lines.json` returns one flat document per order line, without `_id`, with these fields: `orderID`, `orderDate` (a real date), `channel`, `status`, `customerID`, `customerName`, `city`, `employee` (`null` for online orders), `productID`, `product`, `category` (from `products`), `quantity`, `unitPrice`, `discountPct`, `lineTotal`. `scripts/extract.py` adds one `$match` stage at the end of the pipeline that keeps `start <= orderDate < end` and `channel` in `channels`: build it as a Python dict with the variables' values, never by putting them into a query as text. It saves the result as **`results/raw/order_lines.parquet`** (for example polars: `pl.DataFrame(rows)`, then `.write_parquet(...)`; pandas: `pd.DataFrame(rows).to_parquet(...)`, which needs pyarrow).

**3. Reconcile.** With the same filters, `scripts/reconcile.py` asks MongoDB, from the orders themselves, how many lines they have (the size of `items`) and what their `orderTotal`s add up to, and stops with an error if the file doesn't have as many lines with the same `lineTotal` sum. With the filters above: **965 lines, 177,770.91**. A reconcile only shows that the file matches what MongoDB says for the same filters: a mistake made in both (e.g. comparing text dates on both sides) passes it. That's why the expected numbers are given here.

**4. Analytics.** Revenue means **completed orders only**: cancelled and returned orders earned nothing (the extract keeps them, with their `status`). Answer each request below from `results/raw/order_lines.parquet` (MongoDB isn't needed any more) and save the answer as the `.csv` of the same name in `results/analytics/`. The suggested way: one DuckDB SQL query per request in `queries/analytics/`, run by `scripts/analyse.py`. polars or pandas code in `scripts/analyse.py` works too.

- **`monthly_revenue`:** "How much did we earn each month, from how many orders, and how did each month change compared with the month before, in %?"
- **`channels`:** "For each channel: how many orders, how much revenue, the average order value, and its share of all revenue in %? Biggest first."
- **`employees`:** "In the shop (`in_store` orders): how many orders did each employee handle and how much revenue did they bring? Best first. Online orders have no employee: leave them out."
- **`top_products`:** "Which are the 3 best-earning products in each category? If products earn exactly the same, don't drop any of them."

One line is one order *line*, not one order: count orders as distinct `orderID`s (SQL: `count(DISTINCT orderID)`). With the filters above, the channels' revenues add up to 157,078.41 (completed orders) of the 177,770.91 in the file.

Run it all from this folder with `python main.py`. Change the filters and run it again: the reconcile must still pass. For example October–December, `["online"]`: 90 lines, lineTotal 19,187.87.
