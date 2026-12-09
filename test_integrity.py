"""Integrity and data-management tests for central.db.

Shows that the database itself protects the integrated data (not only the
ETL script), and demonstrates everyday management tasks on it.
Every test runs inside a transaction that is rolled back, so central.db
is left exactly as integrate.py built it.

Run:  python3 test_integrity.py      (writes integrity_results.md)
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "central.db")


def expect_error(con, sql, params=()):
    """Run a statement that SHOULD be refused. Return (passed, message)."""
    try:
        con.execute(sql, params)
    except sqlite3.IntegrityError as exc:
        return True, f"refused: {exc}"
    return False, "statement was accepted (expected it to be refused)"


def scalar(con, sql, params=()):
    return con.execute(sql, params).fetchone()[0]


def run_tests(con):
    results = []

    def record(group, name, passed, detail):
        results.append((group, name, "PASS" if passed else "FAIL", detail))

    # --- Integrity: the schema refuses bad data -------------------------- #
    g = "Integrity"
    record(g, "Order for a customer that does not exist",
           *expect_error(con, "INSERT INTO orders VALUES (9001, 999, 1, '2026-11-01', 1, 1500)"))
    record(g, "Order for a product that does not exist",
           *expect_error(con, "INSERT INTO orders VALUES (9002, 1, 999, '2026-11-01', 1, 1500)"))
    record(g, "Order with quantity 0",
           *expect_error(con, "INSERT INTO orders VALUES (9003, 1, 1, '2026-11-01', 0, 1500)"))
    record(g, "Order with a badly formatted date",
           *expect_error(con, "INSERT INTO orders VALUES (9004, 1, 1, '01/11/2026', 1, 1500)"))
    record(g, "Product with a negative price",
           *expect_error(con, "INSERT INTO products (source_product_code, product_name, unit_price) VALUES ('P-900', 'Test', -10)"))
    record(g, "Product with negative stock",
           *expect_error(con, "UPDATE products SET stock_quantity = -1 WHERE product_id = 1"))
    record(g, "Customer with no last name",
           *expect_error(con, "INSERT INTO customers (source_customer_no, first_name, last_name) VALUES ('C-9000', 'Test', NULL)"))
    record(g, "Second customer with an email already in use",
           *expect_error(con, "INSERT INTO customers (source_customer_no, first_name, last_name, email) VALUES ('C-9001', 'Test', 'User', 'peter.kamau@example.com')"))
    record(g, "Second customer with the same CRM number",
           *expect_error(con, "INSERT INTO customers (source_customer_no, first_name, last_name) VALUES ('C-1001', 'Test', 'User')"))
    record(g, "Deleting a customer who has orders",
           *expect_error(con, "DELETE FROM customers WHERE customer_id = 1"))
    record(g, "Deleting a product that has been ordered",
           *expect_error(con, "DELETE FROM products WHERE product_id = 5"))

    orphans = scalar(con, """SELECT COUNT(*) FROM orders o
                             LEFT JOIN customers c ON c.customer_id = o.customer_id
                             LEFT JOIN products p ON p.product_id = o.product_id
                             WHERE c.customer_id IS NULL OR p.product_id IS NULL""")
    record(g, "No orphaned orders after integration", orphans == 0, f"{orphans} orphaned orders")

    # --- Management: everyday changes behave correctly ------------------ #
    g = "Management"
    before = scalar(con, "SELECT SUM(quantity * unit_price) FROM orders WHERE product_id = 5")
    con.execute("UPDATE products SET unit_price = unit_price * 1.10 WHERE product_id = 5")
    after = scalar(con, "SELECT SUM(quantity * unit_price) FROM orders WHERE product_id = 5")
    new_price = scalar(con, "SELECT unit_price FROM products WHERE product_id = 5")
    record(g, "Price rise of 10% on the monitor leaves past order values unchanged",
           before == after, f"monitor revenue before {before:,.0f}, after {after:,.0f}; new catalog price {new_price:,.0f}")

    con.execute("UPDATE customers SET email = 'grace.muthoni@example.com' WHERE source_customer_no = 'C-1003'")
    seen = scalar(con, "SELECT email FROM v_order_details WHERE customer_name = 'Grace Muthoni'")
    record(g, "Correcting a customer's email updates every order view at once",
           seen == "grace.muthoni@example.com", f"view now shows {seen}")

    con.execute("INSERT INTO orders VALUES (9100, 2, 1, '2026-11-02', 2, (SELECT unit_price FROM products WHERE product_id = 1))")
    con.execute("UPDATE products SET stock_quantity = stock_quantity - 2 WHERE product_id = 1")
    stock = scalar(con, "SELECT stock_quantity FROM products WHERE product_id = 1")
    record(g, "New order for 2 mice is accepted and stock falls from 120 to 118",
           stock == 118, f"stock now {stock}")

    stock_kb = scalar(con, "SELECT stock_quantity FROM products WHERE product_id = 4")
    passed, msg = expect_error(con, "UPDATE products SET stock_quantity = stock_quantity - 1 WHERE product_id = 4")
    record(g, f"Selling a keyboard with {stock_kb} in stock is refused", passed, msg)

    return results


def main():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.isolation_level = None          # manage the transaction by hand
    con.execute("BEGIN")
    try:
        results = run_tests(con)
    finally:
        con.execute("ROLLBACK")         # leave central.db unchanged
        con.close()

    passed = sum(r[2] == "PASS" for r in results)
    lines = ["# Integrity and management tests\n",
             f"{passed} of {len(results)} tests passed. All changes were rolled back afterwards.\n",
             "| Group | Test | Result | Detail |", "|---|---|---|---|"]
    lines += [f"| {g} | {n} | {r} | {d.replace('|', '/')} |" for g, n, r, d in results]
    with open(os.path.join(HERE, "integrity_results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    for g, n, r, _ in results:
        print(f"[{r}] {g}: {n}")
    print(f"{passed}/{len(results)} passed -> integrity_results.md")


if __name__ == "__main__":
    main()
