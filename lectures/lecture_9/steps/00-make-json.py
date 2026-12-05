"""Lecture 9: write data/orders.json (the orders the notebook loads into MongoDB).

    python steps/00-make-json.py        (from the lecture_9/ folder)

The shop's 600 orders of 2024 as documents, the way a document database keeps
them: one document per order, with a copy of the customer and the order lines
inside it. The file is MongoDB Extended JSON (what `mongoexport` writes):
a date is written {"$date": "..."}; pymongo's `bson.json_util` reads it back
as a real date.

Two programs write orders in this story:
  * the till in the shops (channel "in_store") writes numbers and real dates;
  * the website (channel "online") writes orderTotal and orderDate as text:
    "449.00", "2024-12-02". Online orders have no salesperson: until the
    website update of 1 December 2024 they have no "employee" field at all;
    from then on the website writes "employee": null.
Nothing stops it: a document database has no table definition to check
against. Those are two of the lecture's traps.

Only the Python standard library; reads data/*.csv. Same output every run.
"""
import csv
import json
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
WEBSITE_UPDATE = "2024-12-01"   # from this day the website writes "employee": null


def read(name):
    with open(DATA / f"{name}.csv", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


customers = {row["customerID"]: row for row in read("customers")}
employees = {row["employeeID"]: row for row in read("employees")}
products = {row["productID"]: row for row in read("products")}
lines_by_order = {}
for row in read("order_items"):
    lines_by_order.setdefault(row["orderID"], []).append(row)


def money(text):
    """A money value as a JSON number: 211.65 (Decimal -> float prints the same digits)."""
    return float(Decimal(text))


order_documents = []
for order in read("orders"):
    customer = customers[order["customerID"]]
    is_online = order["channel"] == "online"
    order_document = {
        "orderID": int(order["orderID"]),
        # the website writes the date as text; the till writes a real date and time
        "orderDate": order["orderDate"] if is_online
                     else {"$date": f'{order["orderDate"]}T{order["orderTime"]}Z'},
        "channel": order["channel"],
        "paymentMethod": order["paymentMethod"],
        "status": order["status"],
        "customer": {"customerID": int(customer["customerID"]),
                     "name": f'{customer["firstName"]} {customer["lastName"]}',
                     "city": customer["city"]},
    }
    if order["employeeID"]:
        employee = employees[order["employeeID"]]
        order_document["employee"] = f'{employee["firstName"]} {employee["lastName"]}'
    elif order["orderDate"] >= WEBSITE_UPDATE:  # the updated website writes employee: null
        order_document["employee"] = None
    # before the update, online orders have no employee field at all
    order_document["items"] = [{"productID": int(line["productID"]),
                                "product": products[line["productID"]]["productName"],
                                "quantity": int(line["quantity"]),
                                "unitPrice": money(line["unitPrice"]),
                                "discountPct": int(line["discountPct"]),
                                "lineTotal": money(line["lineTotal"])}
                               for line in lines_by_order[order["orderID"]]]
    # the website writes the total as text
    order_document["orderTotal"] = order["orderTotal"] if is_online else money(order["orderTotal"])
    order_documents.append(order_document)

out = DATA / "orders.json"
out.write_text(json.dumps(order_documents, indent=2, ensure_ascii=False) + "\n")
n_text = sum(isinstance(doc["orderTotal"], str) for doc in order_documents)
n_null = sum("employee" in doc and doc["employee"] is None for doc in order_documents)
n_missing = sum("employee" not in doc for doc in order_documents)
print(f"{out.name}: {len(order_documents)} orders, {n_text} with orderTotal and orderDate as text, "
      f"employee null in {n_null}, missing in {n_missing}")
