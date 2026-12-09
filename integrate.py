"""ETL: integrate the legacy CRM and the product CSV into central.db.

Steps
  1. Build the target schema (schema.sql).
  2. Extract customers from the legacy CRM database, clean and validate them, load.
  3. Extract products from the CSV file, clean and validate them, load.
  4. Extract orders, resolve source keys to new IDs, validate, load.
Every fix or rejection is written to integration_log.

Run:  python3 integrate.py
"""
import csv
import os
import re
import sqlite3
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources")
CENTRAL_DB = os.path.join(HERE, "central.db")
CRM_DB = os.path.join(SRC, "legacy_crm.db")
PRODUCTS_CSV = os.path.join(SRC, "products.csv")
ORDERS_CSV = os.path.join(SRC, "orders.csv")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def log(con, source, key, issue, action):
    con.execute(
        "INSERT INTO integration_log (source, record_key, issue, action) VALUES (?,?,?,?)",
        (source, key, issue, action),
    )


def clean_text(value):
    """Trim and collapse whitespace; empty strings become None."""
    if value is None:
        return None
    value = " ".join(str(value).split())
    return value or None


def normalize_phone(raw):
    """Return a Kenyan number as +254XXXXXXXXX, or None if it can't be parsed."""
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("254") and len(digits) == 12:
        return "+" + digits
    if digits.startswith("0") and len(digits) == 10:
        return "+254" + digits[1:]
    return None


def parse_price(raw):
    """Accept '1500', '2750.00', 'KES 3,200'. Return float or None."""
    if raw is None:
        return None
    cleaned = re.sub(r"(?i)kes|ksh|,|\s", "", raw)
    try:
        price = float(cleaned)
    except ValueError:
        return None
    return price if price >= 0 else None


def parse_date(raw):
    """Accept ISO (YYYY-MM-DD) or DD/MM/YYYY. Return ISO string or None."""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw.strip(), fmt).strftime("%Y-%m-%d")
        except (ValueError, AttributeError):
            continue
    return None


# --------------------------------------------------------------------------- #
# 1. Schema
# --------------------------------------------------------------------------- #
def build_schema():
    if os.path.exists(CENTRAL_DB):
        os.remove(CENTRAL_DB)
    con = sqlite3.connect(CENTRAL_DB)
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    con.execute("PRAGMA foreign_keys = ON")
    return con


# --------------------------------------------------------------------------- #
# 2. Customers (relational source)
# --------------------------------------------------------------------------- #
def load_customers(con):
    src = sqlite3.connect(CRM_DB)
    rows = src.execute(
        "SELECT cust_no, full_name, street, city, postcode, phone, email FROM crm_customers"
    ).fetchall()
    src.close()

    seen_keys, seen_emails, loaded = set(), set(), 0
    for cust_no, full_name, street, city, postcode, phone, email in rows:
        key = clean_text(cust_no)
        if not key:
            log(con, "crm", None, "missing customer number", "rejected")
            continue
        if key in seen_keys:
            log(con, "crm", key, "duplicate customer number", "rejected")
            continue

        name = clean_text(full_name)
        if not name:
            log(con, "crm", key, "missing customer name", "rejected")
            continue
        parts = name.title().split(" ", 1)
        first, last = parts[0], parts[1] if len(parts) > 1 else parts[0]
        if name != name.title() or full_name != name:
            log(con, "crm", key, "name had extra spaces or wrong case", "fixed")

        email_clean = (clean_text(email) or "").lower() or None
        if email_clean and not EMAIL_RE.match(email_clean):
            log(con, "crm", key, f"invalid email '{email_clean}' set to NULL", "fixed")
            email_clean = None
        elif email_clean and email_clean in seen_emails:
            log(con, "crm", key, f"email '{email_clean}' already used by another customer; set to NULL", "fixed")
            email_clean = None
        elif email and email_clean != email:
            log(con, "crm", key, "email lower-cased", "fixed")

        phone_clean = normalize_phone(phone)
        if phone and not phone_clean:
            log(con, "crm", key, f"unparseable phone '{phone}' set to NULL", "fixed")
        elif not phone:
            log(con, "crm", key, "missing phone; loaded without it", "flagged")

        con.execute(
            """INSERT INTO customers
               (source_customer_no, first_name, last_name, email, phone, street, city, postal_code)
               VALUES (?,?,?,?,?,?,?,?)""",
            (key, first, last, email_clean, phone_clean,
             clean_text(street), clean_text(city), clean_text(postcode)),
        )
        seen_keys.add(key)
        if email_clean:
            seen_emails.add(email_clean)
        loaded += 1
    return len(rows), loaded


# --------------------------------------------------------------------------- #
# 3. Products (CSV / API source)
# --------------------------------------------------------------------------- #
def load_products(con):
    with open(PRODUCTS_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        key = clean_text(row.get("product_code"))
        name = clean_text(row.get("product_name"))
        if not key or not name:
            log(con, "products", key, "missing product code or name", "rejected")
            continue

        price = parse_price(row.get("unit_price"))
        if price is None:
            log(con, "products", key, f"missing or invalid price '{row.get('unit_price')}'", "rejected")
            continue
        if row.get("unit_price", "").strip() not in (str(int(price)), f"{price:.2f}", str(price)):
            log(con, "products", key, f"price '{row['unit_price']}' converted to {price}", "fixed")

        try:
            stock = int(row.get("qty_in_stock") or 0)
        except ValueError:
            stock = 0
            log(con, "products", key, "invalid stock quantity set to 0", "fixed")
        if stock < 0:
            log(con, "products", key, f"negative stock {stock} set to 0", "fixed")
            stock = 0

        if name != row.get("product_name"):
            log(con, "products", key, "product name trimmed", "fixed")

        # Upsert: a later row for the same code is treated as the newer version.
        existing = con.execute(
            "SELECT 1 FROM products WHERE source_product_code = ?", (key,)
        ).fetchone()
        if existing:
            log(con, "products", key, "duplicate product code; newer row kept", "fixed")
        con.execute(
            """INSERT INTO products (source_product_code, product_name, unit_price, stock_quantity)
               VALUES (?,?,?,?)
               ON CONFLICT(source_product_code) DO UPDATE SET
                   product_name   = excluded.product_name,
                   unit_price     = excluded.unit_price,
                   stock_quantity = excluded.stock_quantity""",
            (key, name, price, stock),
        )
    loaded = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    return len(rows), loaded


# --------------------------------------------------------------------------- #
# 4. Orders (link table)
# --------------------------------------------------------------------------- #
def load_orders(con):
    cust_map = dict(con.execute("SELECT source_customer_no, customer_id FROM customers"))
    prod_map = {
        code: (pid, price)
        for code, pid, price in con.execute(
            "SELECT source_product_code, product_id, unit_price FROM products"
        )
    }

    with open(ORDERS_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    loaded = 0
    for row in rows:
        oid = row["order_id"].strip()
        cust_id = cust_map.get(row["customer_no"].strip())
        if cust_id is None:
            log(con, "orders", oid, f"unknown customer '{row['customer_no']}'", "rejected")
            continue
        prod = prod_map.get(row["product_code"].strip())
        if prod is None:
            log(con, "orders", oid, f"unknown or rejected product '{row['product_code']}'", "rejected")
            continue
        order_date = parse_date(row["order_date"])
        if order_date is None:
            log(con, "orders", oid, f"invalid date '{row['order_date']}'", "rejected")
            continue
        if order_date != row["order_date"].strip():
            log(con, "orders", oid, f"date '{row['order_date']}' converted to {order_date}", "fixed")
        try:
            qty = int(row["quantity"])
        except ValueError:
            qty = 0
        if qty <= 0:
            log(con, "orders", oid, f"quantity must be > 0 (got '{row['quantity']}')", "rejected")
            continue

        con.execute(
            """INSERT INTO orders (order_id, customer_id, product_id, order_date, quantity, unit_price)
               VALUES (?,?,?,?,?,?)""",
            (int(oid), cust_id, prod[0], order_date, qty, prod[1]),
        )
        loaded += 1
    return len(rows), loaded


def main():
    con = build_schema()
    try:
        with con:  # one transaction: all or nothing
            c = load_customers(con)
            p = load_products(con)
            o = load_orders(con)
        bad_fk = con.execute("PRAGMA foreign_key_check").fetchall()
        print("Integration complete -> central.db")
        print(f"  customers: {c[0]} source rows -> {c[1]} loaded")
        print(f"  products : {p[0]} source rows -> {p[1]} loaded")
        print(f"  orders   : {o[0]} source rows -> {o[1]} loaded")
        print(f"  foreign-key violations: {len(bad_fk)}")
        for action, n in con.execute(
            "SELECT action, COUNT(*) FROM integration_log GROUP BY action"
        ):
            print(f"  log entries ({action}): {n}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
