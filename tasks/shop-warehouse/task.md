# Practice: a small data warehouse

The shop gives you one file with all its sales of 2024: `data/sales.parquet`. Build a small DuckDB data warehouse from it.

One row of the file is one product in one order. An order with three products has three rows.

Columns: `orderID`, `orderDate`, `channel`, `status`, `customerName`, `city`, `productName`, `category`, `quantity`, `lineTotal`

## 1. raw: the data as it came

A table `raw.sales` with everything from the file, unchanged, plus a column `loaded_at` that says when the data was loaded.

## 2. staging: the data cleaned

A view `staging.stg_sales`, built on `raw.sales`, with only the columns you need and clear names: `order_id`, `order_date`, `status`, `city`, `category`, `quantity`, `line_total`. All rows stay.

## 3. marts: the data ready for the owner

Three views:

- **`marts.fct_sales`**: the sales. Only `completed` orders count as a sale. Built on `staging.stg_sales`.
- **`marts.revenue_by_city`**: for each city, the number of orders and the revenue. Built on `marts.fct_sales`.
- **`marts.revenue_by_month`**: for each month, the number of orders and the revenue. Built on `marts.fct_sales`.

## Check

- The total revenue is **157,078.41**, in `fct_sales` and in both reports.
- The orders in each report add up to **529**.
- Building the warehouse a second time gives the same numbers.

## Hand in

One SQL file, `warehouse.sql`, that builds the whole warehouse.
