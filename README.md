# Enterprise Integration Database

Practical mini-project: integrating multiple data sources into a centralized database.

Customer data from a relational CRM and product data from a CSV file (standing in for an
external API) are cleaned, validated and loaded into one SQLite database, linked through an
orders table, and queried for business reports. Every record that is fixed, flagged or
rejected during integration is written to an audit table.

![Entity-relationship diagram](erd.png)

## Results at a glance

| Source | Rows in | Loaded | Notes |
| --- | --- | --- | --- |
| Customers (legacy CRM) | 10 | 8 | 1 duplicate and 1 nameless row rejected; 2 bad emails removed |
| Products (CSV) | 11 | 8 | 2 rows with no valid price rejected; 1 duplicate merged |
| Orders (CSV) | 20 | 15 | 5 rejected: unknown customer or product, impossible date, zero quantity |

Total revenue from valid orders: KES 200,148. Foreign-key violations after load: 0.
Integrity and management tests: 16 of 16 passed.

The full write-up is in [REPORT.md](REPORT.md), including a table mapping every requirement in the brief to where it is met.

## Repository layout

| Path | What it is |
| --- | --- |
| `sources/build_legacy_crm.py` | Creates `legacy_crm.db`, the source Customer Data System (deliberately messy) |
| `sources/products.csv` | Product Data System export (deliberately messy) |
| `sources/orders.csv` | Customer orders that reference CRM customer numbers and product codes |
| `schema.sql` | Target schema: `customers`, `products`, `orders`, `integration_log`, view `v_order_details` |
| `integrate.py` | ETL script: extract, clean, validate, load and log, in one transaction |
| `queries.sql` | Required queries (Q1 to Q4), revenue report (R1, R2) and validation checks (V1, V2) |
| `run_queries.py` | Runs every query in `queries.sql` and writes `results.md` |
| `results.md` | Output of every query |
| `test_integrity.py` | 16 tests proving the schema refuses bad data, plus data-management examples |
| `integrity_results.md` | Output of the tests |
| `REPORT.md` | Report summarizing the integration process |
| `erd.png`, `erd.dot` | Entity-relationship diagram and its Graphviz source |
| `central.db` | The integrated database produced by `integrate.py` |
| `archive/postgresql_first_draft.sql` | Earlier PostgreSQL draft, kept for reference |

## How to run

Needs Python 3.8 or later. No extra packages: `sqlite3` is in the standard library.

```
python3 sources/build_legacy_crm.py   # create the source CRM database
python3 integrate.py                  # build central.db
python3 run_queries.py                # run every query, write results.md
python3 test_integrity.py             # run integrity and management tests
```

To redraw the diagram: `dot -Tpng -Gdpi=150 erd.dot -o erd.png` (needs Graphviz).

`central.db` can also be opened in DB Browser for SQLite or the `sqlite3` shell to run
`queries.sql` by hand.

## Queries included

| ID | Question |
| --- | --- |
| Q1 | Customer details with the products they ordered |
| Q2 | Total value of orders per customer |
| Q3 | Products priced between KES 1,000 and KES 10,000 |
| Q4 | Customers whose orders total more than KES 30,000 |
| Q5 | Individual orders worth more than KES 30,000 |
| R1 | Orders, units, revenue, buyers and top customer per product |
| R2 | Revenue by customer city |
| R3 | Overall totals |
| V1 | Every record fixed, flagged or rejected during integration |
| V2 | Orphan check: orders without a valid customer or product (expected: none) |
