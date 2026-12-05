def extract(mongo_db, start, end, channels):
    # TODO step 2: run queries/extract/order_lines.json with a $match stage added at the end
    # that keeps start <= orderDate < end and channel in channels (pass the values as data,
    # never by building the query as text). Save the result as results/raw/order_lines.parquet
    # and return it (a polars DataFrame).
    raise NotImplementedError("step 2: extract")
