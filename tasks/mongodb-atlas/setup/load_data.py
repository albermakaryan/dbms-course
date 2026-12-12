"""Load the shop's data into your Atlas cluster. explore.ipynb calls this in its first cell;
from a terminal, in the assignment folder:   python -m setup.load_data

Run it once before you start, and again whenever you want the data fresh.
It checks your .env, connects, DELETES the database MONGODB_DB and loads data/ into it.
If something is wrong it prints one line saying what to fix (README, step 7).
"""
import csv
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import certifi
from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError

HERE = Path(__file__).resolve().parent.parent          # the assignment folder
SETTINGS = ["MONGODB_USERNAME", "MONGODB_PASSWORD", "MONGODB_URI", "MONGODB_DB"]
PROTECTED_DATABASES = {"admin", "local", "config"}


class SetupError(Exception):
    """A problem with .env or the connection, with the fix in its message."""


# ---------------------------------------------------------------- settings and connection
def read_settings():
    """Read the four settings from .env (next to this file). Raise SetupError with the fix."""
    env_file = HERE / ".env"
    if not env_file.exists():
        hint = " (Is it saved as .env.txt? Rename it to .env)" if (HERE / ".env.txt").exists() else ""
        raise SetupError("There is no .env file in the assignment folder. Copy .env.example to .env "
                         f"and fill in the four values (README, step 4).{hint}")
    load_dotenv(env_file, override=True)
    settings = {name: (os.environ.get(name) or "").strip() for name in SETTINGS}
    empty = [name for name, value in settings.items() if not value]
    if empty:
        raise SetupError(f"Fill in {', '.join(empty)} in .env (README, step 4).")
    if "<" in settings["MONGODB_URI"] or ">" in settings["MONGODB_URI"]:
        raise SetupError("MONGODB_URI still has a placeholder like <db_password> in it. "
                         "Remove the 'user:password@' part; the login comes from MONGODB_USERNAME and MONGODB_PASSWORD.")
    if not settings["MONGODB_URI"].startswith(("mongodb+srv://", "mongodb://")):
        raise SetupError("MONGODB_URI must start with mongodb+srv://  (copy it from Atlas: Connect > Drivers).")
    database = settings["MONGODB_DB"]
    if database in PROTECTED_DATABASES or database.startswith("sample_"):
        raise SetupError(f"MONGODB_DB={database} is a database Atlas uses itself. Use a name of your own, "
                         "for example shop_assignment: load_data.py deletes and refills that database.")
    return settings


def connect(settings, timeout_ms=10_000):
    """Connect and ping. Return the MongoClient, or raise SetupError with the fix."""
    # the login comes from the two settings, so drop any user:password@ from the URI
    uri = re.sub(r"^(mongodb(?:\+srv)?://)[^@/]*@", r"\1", settings["MONGODB_URI"])
    try:
        # certifi's certificates: Atlas uses TLS, and some Pythons (python.org on macOS) can't find the system's
        tls_options = {"tlsCAFile": certifi.where()} if uri.startswith("mongodb+srv://") else {}
        mongo_client = MongoClient(uri, username=settings["MONGODB_USERNAME"],
                                   password=settings["MONGODB_PASSWORD"],
                                   serverSelectionTimeoutMS=timeout_ms, **tls_options)
        mongo_client.admin.command("ping")
        return mongo_client
    except ConfigurationError as error:
        raise SetupError(f"MONGODB_URI looks wrong ({error}). Copy it again from Atlas: Connect > Drivers.") from None
    except OperationFailure as error:
        if error.code in (18, 8000) or "auth" in str(error).lower():
            raise SetupError("Authentication failed. MONGODB_USERNAME and MONGODB_PASSWORD must be the "
                             "database user you created in Atlas (README, step 2.2), not the e-mail and password you log in "
                             "to cloud.mongodb.com with.") from None
        raise SetupError(f"MongoDB refused the connection: {error}") from None
    except ServerSelectionTimeoutError:
        raise SetupError(f"No answer from the cluster within {timeout_ms // 1000} s. Most likely this network's "
                         "IP address isn't allowed: Atlas > Network Access > Add Current IP Address. "
                         "Home and university have different addresses; add both.") from None



# ---------------------------------------------------------------- the data
def reset_and_load(mongo_client, database_name, data_dir=HERE / "data"):
    """Delete the assignment's database and load the shop's data into it. Return the database."""
    if database_name in PROTECTED_DATABASES or database_name.startswith("sample_"):
        raise SetupError(f"Refusing to delete the database {database_name}.")
    mongo_client.drop_database(database_name)
    mongo_db = mongo_client[database_name]

    # orders: Extended JSON, with real dates where the file has {"$date": ...}
    mongo_db.orders.insert_many(json_util.loads((data_dir / "orders.json").read_text(encoding="utf-8")))

    with open(data_dir / "products.csv", newline="", encoding="utf-8") as csv_file:
        mongo_db.products.insert_many([{
            "_id": int(row["productID"]),
            "productName": row["productName"],
            "category": row["category"],
            "brand": row["brand"],
            "price": float(row["price"]),
            "cost": float(row["cost"]),
            "stockQuantity": int(row["stockQuantity"]),
            "isActive": row["isActive"] == "true",
        } for row in csv.DictReader(csv_file)])

    def as_date(text):
        return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)

    with open(data_dir / "customers.csv", newline="", encoding="utf-8") as csv_file:
        mongo_db.customers.insert_many([{
            "_id": int(row["customerID"]),
            "firstName": row["firstName"],
            "lastName": row["lastName"],
            "email": row["email"],
            "city": row["city"],
            "birthDate": as_date(row["birthDate"]),
            "signupDate": as_date(row["signupDate"]),
        } for row in csv.DictReader(csv_file)])

    # marketing's newsletter sign-ups, imported into the same collection (MongoDB makes the _id)
    with open(data_dir / "newsletter_signups.csv", newline="", encoding="utf-8") as csv_file:
        mongo_db.customers.insert_many([{
            "firstName": row["firstName"],
            "lastName": row["lastName"],
            "email": row["email"],
            "city": row["city"],
            "signupDate": as_date(row["signupDate"]),
        } for row in csv.DictReader(csv_file)])
    return mongo_db


if __name__ == "__main__":
    try:
        settings = read_settings()
        mongo_client = connect(settings)
        mongo_db = reset_and_load(mongo_client, settings["MONGODB_DB"])
    except SetupError as setup_error:
        print(f"PROBLEM: {setup_error}")
        sys.exit(1)
    print(f"OK: connected to MongoDB {mongo_client.server_info()['version']} as {settings['MONGODB_USERNAME']}")
    print(f"OK: database '{mongo_db.name}' loaded: "
          + ", ".join(f"{name} {mongo_db[name].count_documents({})}" for name in ["orders", "products", "customers"]))
