"""The pipeline: runs steps 1–4, each one written in its own file in scripts/."""
from datetime import datetime, timezone

from scripts.analyse import analyse
from scripts.connect import connect
from scripts.extract import extract
from scripts.reconcile import reconcile
from scripts.run_checks import run_checks

# Filters: change them here, never in the query files.
START = datetime(2024, 1, 1, tzinfo=timezone.utc)     # orderDate >= START
END = datetime(2025, 1, 1, tzinfo=timezone.utc)       # orderDate < END
CHANNELS = ["in_store", "online"]                     # which channels to extract


if __name__ == "__main__":
    mongo_db = connect()
    run_checks(mongo_db)                                          # step 1
    order_lines = extract(mongo_db, START, END, CHANNELS)         # step 2
    reconcile(mongo_db, order_lines, START, END, CHANNELS)        # step 3
    analyse()                                                     # step 4
