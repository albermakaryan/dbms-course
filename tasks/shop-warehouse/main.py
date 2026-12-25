"""Runs warehouse.sql on the file warehouse.duckdb, then shows the reports."""
import duckdb

warehouse = duckdb.connect("warehouse.duckdb")          # created if it doesn't exist
with open("warehouse.sql", encoding="utf-8") as file:
    warehouse.execute(file.read())

print(warehouse.sql("SELECT sum(line_total) AS revenue FROM marts.fct_sales"))
print(warehouse.sql("SELECT * FROM marts.revenue_by_city ORDER BY revenue DESC"))
print(warehouse.sql("SELECT * FROM marts.revenue_by_month ORDER BY month"))
