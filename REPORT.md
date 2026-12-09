# Integrating Customer and Product Data: Mini-Project Report

Brilla Anyango · December 9, 2026

## 1. Overview

This project loads customer data from a relational CRM and product data from a CSV file into one SQLite database, links them through an orders table, and answers business questions with SQL. Of 41 source records, 31 were loaded, 9 were rejected, one duplicate product row was merged into the newer version, and 10 issues were fixed or flagged along the way. Every one of those decisions is recorded in an audit table.

The two sources are deliberately imperfect, because real integration work is mostly about handling bad data:

| Source | Format | Records | Problems built in |
| --- | --- | --- | --- |
| Customer Data System | SQLite table `crm_customers` (stands in for a legacy relational database) | 10 customers | Exact duplicate row, missing name, invalid email, email shared by two customers, missing phone, phones in three formats, stray spaces and lower-case names |
| Product Data System | `products.csv` (stands in for an external API export) | 11 products | Price written as "KES 3,200", missing price, non-numeric price, negative stock, duplicate product code, untrimmed name |
| Orders | `orders.csv` | 20 orders | Unknown customer, unknown product, impossible date, DD/MM/YYYY date, zero quantity |

The target is SQLite because it needs no server and the whole database is one file, which makes the project easy to hand in and rerun. The SQL is standard and moves to PostgreSQL or MySQL with small type changes. Prices are in Kenyan shillings (KES).

### Requirements coverage

| Requirement in the brief | Where it is met |
| --- | --- |
| Integrate customer data from a relational database | `integrate.py` reads the `crm_customers` table from the separate `legacy_crm.db` database (Section 3, step 2) |
| Integrate product data from an external API or CSV | `integrate.py` reads `products.csv`; the API variant is described in Section 3 |
| Tables for customers, products and orders (order ID, customer ID, product ID, order date, quantity) | `schema.sql`, Section 2 and Figure 1 |
| Link the data through foreign keys | `orders.customer_id` and `orders.product_id` reference the two other tables (Section 2) |
| Customer details with the products they ordered | Query Q1 (Section 5) |
| Total value of orders per customer | Query Q2 |
| Filter products by price range | Query Q3 |
| Customers with orders exceeding an amount | Query Q4 (customer totals) and Q5 (single orders) |
| Ensure consistency and integrity; handle missing or incorrect data | Validation and audit log (Section 4); constraints in `schema.sql`; 16 integrity and management tests in `test_integrity.py`, all passing |
| Report combining customer and product information: total orders and revenue per product | Reports R1 and R2 (Section 6) |
| Deliverable: schema design (ERD) | Figure 1, `erd.png` |
| Deliverable: working implementation | `integrate.py`, `central.db`, this repository |
| Deliverable: SQL queries | `queries.sql`, output in `results.md` |
| Deliverable: report on the integration process | This document |

## 2. Database design

The central database has three main tables and an audit table. Customers and products each relate one-to-many with orders, so orders is the table that links them.

| Table | Purpose | Key constraints |
| --- | --- | --- |
| customers | One row per real customer from the CRM | PK `customer_id`; `source_customer_no` UNIQUE NOT NULL; `email` UNIQUE; first and last name NOT NULL |
| products | One row per product from the CSV | PK `product_id`; `source_product_code` UNIQUE NOT NULL; `unit_price` NOT NULL and >= 0; `stock_quantity` >= 0 |
| orders | Links a customer to a product on a date | PK `order_id`; FK `customer_id` and FK `product_id` (ON DELETE RESTRICT); `quantity` > 0; `order_date` must be an ISO date |
| integration_log | Audit trail of every record fixed, flagged or rejected | `action` limited to fixed, flagged or rejected |

A view, `v_order_details`, joins the three main tables so everyday queries stay short.

Four design decisions shaped the schema:

1. Surrogate keys with source keys kept. Each table has its own integer primary key, and the original CRM number or product code is stored in a unique column beside it. The system controls its own IDs, but every row can still be traced back to where it came from.
2. Price stored on the order. `orders.unit_price` is copied from the product when the order is loaded. If the product price changes later, the value of past orders stays correct. This is a deliberate, small denormalization.
3. Rules in the database, not only in the script. NOT NULL, UNIQUE, CHECK and FOREIGN KEY constraints mean that even a bad manual insert is refused. The ETL script and the database each guard the data independently.
4. Indexes on the join and filter columns (`orders.customer_id`, `orders.product_id`, `products.unit_price`) keep the queries fast as the data grows.

The assignment specifies one product per order, so orders holds `product_id` and `quantity` directly. A production system would split this into `orders` and `order_items` so one order can hold several products.

Figure 1 shows the entity-relationship diagram, including where each table's data comes from.

![Entity-relationship diagram of the centralized database](erd.png)

*Figure 1: ERD of the centralized database. Dashed arrows show which source system feeds each table.*

## 3. Integration process

The script `integrate.py` runs the whole integration as a single database transaction: if any step fails, nothing is committed and the central database is left unchanged.

1. Build the schema. The script deletes any old `central.db` and runs `schema.sql`, with foreign-key enforcement switched on.
2. Extract and load customers. Rows are read from `crm_customers` with SQL. Each row is trimmed, the name is put into title case and split into first and last name, the email is lower-cased and checked against a pattern, and the phone is converted to one format (+254XXXXXXXXX). Duplicate customer numbers and rows with no name are rejected.
3. Extract and load products. Rows are read from the CSV. Prices are parsed whatever their format ("1500", "2750.00" or "KES 3,200"), negative stock is set to zero, and names are trimmed. When the same product code appears twice, an upsert (`INSERT ... ON CONFLICT DO UPDATE`) keeps the later row, which is treated as the newer version.
4. Extract and load orders. Each order refers to a CRM customer number and a product code. The script looks up the new `customer_id` and `product_id` for these source keys, so the foreign keys point at the integrated records. Orders whose customer or product did not survive validation are rejected, dates in DD/MM/YYYY are converted to ISO format, and quantities of zero or less are refused. The current product price is copied onto the order.
5. Check and report. After loading, `PRAGMA foreign_key_check` confirms there are no orphaned rows, and the script prints a summary of what was loaded and logged.

The same steps work for a live API: only the extract part of step 3 changes, for example a `requests.get()` call that returns JSON instead of reading a CSV. The cleaning, validation and loading code stays the same.

## 4. Data validation

The script found 19 problems. It rejected 9 records, fixed 9 and flagged 1. The table groups them by record (C-1002 and P-202 each had two problems). All 19 are stored in `integration_log`, so a reviewer can see exactly what happened to every record.

| Source | Record | Problem | Action |
| --- | --- | --- | --- |
| CRM | C-1006 | Exact duplicate row | Rejected (first copy kept) |
| CRM | C-1007 | Missing customer name | Rejected |
| CRM | C-1002 | Extra spaces and lower-case name; upper-case email | Fixed: trimmed, title case, email lower-cased |
| CRM | C-1003 | Invalid email "grace.muthoni@example" | Fixed: email set to NULL, customer kept |
| CRM | C-1009 | Email already belongs to C-1001 | Fixed: email set to NULL, customer kept |
| CRM | C-1005 | No phone number | Flagged: loaded without it |
| Products | P-206 | Missing price | Rejected |
| Products | P-209 | Price "abc" | Rejected |
| Products | P-201 | Price "KES 3,200" | Fixed: stored as 3200 |
| Products | P-202 | Name had spaces; code appeared twice | Fixed: trimmed; newer row kept |
| Products | P-203 | Stock of -5 | Fixed: set to 0 |
| Orders | 5014 | Customer C-1999 does not exist | Rejected |
| Orders | 5015 | Product P-999 does not exist | Rejected |
| Orders | 5016 | Date 2026-13-40 is impossible | Rejected |
| Orders | 5017 | Quantity 0 | Rejected |
| Orders | 5018 | Product P-206 was rejected earlier | Rejected |
| Orders | 5004 | Date 05/10/2026 | Fixed: converted to 2026-10-05 |

The rule behind these choices: reject a record when a required value is missing or wrong (a price, a name, a valid link), and fix it when the correct value is obvious (a formatting difference). Where a field is optional, such as email or phone, the customer is kept and only the bad value is removed. Order 5018 shows why the order of loading matters: product P-206 failed validation, so the order that referred to it was rejected too instead of pointing at nothing.

After the load, the orphan check (query V2) returned no rows and `PRAGMA foreign_key_check` found no violations.

### Integrity and management tests

The ETL script is one line of defence; the database schema is the second. `test_integrity.py` tries 16 changes against the finished database to prove the schema protects the data on its own, and to show routine management tasks. Each test runs inside a transaction that is rolled back, so the database is left unchanged. All 16 passed (see `integrity_results.md`).

| Group | What the test tries | Result |
| --- | --- | --- |
| Integrity | Order for a customer that does not exist | Refused (foreign key) |
| Integrity | Order for a product that does not exist | Refused (foreign key) |
| Integrity | Order with quantity 0 | Refused (CHECK) |
| Integrity | Order with the date written 01/11/2026 | Refused (CHECK on ISO format) |
| Integrity | Product with a negative price | Refused (CHECK) |
| Integrity | Setting stock below zero | Refused (CHECK) |
| Integrity | Customer with no last name | Refused (NOT NULL) |
| Integrity | Second customer with an email already in use | Refused (UNIQUE) |
| Integrity | Second customer with the same CRM number | Refused (UNIQUE) |
| Integrity | Deleting a customer who has orders | Refused (ON DELETE RESTRICT) |
| Integrity | Deleting a product that has been ordered | Refused (ON DELETE RESTRICT) |
| Integrity | Orphan check after integration | 0 orphaned orders |
| Management | 10% price rise on the monitor | Catalog price becomes 35,750; past monitor revenue stays at 97,500 |
| Management | Correcting Grace Muthoni's missing email | One update; every order view shows the new email |
| Management | New order for 2 wireless mice, with stock update | Accepted; stock falls from 120 to 118 |
| Management | Selling a keyboard when 0 are in stock | Refused (CHECK on stock) |

## 5. Queries and results

All queries are in `queries.sql`; `run_queries.py` runs them and saves the full output to `results.md`. The results below come from that run.

### Q1. Customer details with the products they ordered

Two joins bring the three tables together. Grace Muthoni and Samuel Mwangi show no email because validation removed theirs.

```sql
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       c.email, c.city,
       o.order_id, o.order_date,
       p.product_name, o.quantity, o.unit_price,
       o.quantity * o.unit_price AS line_total
FROM customers c
JOIN orders   o ON o.customer_id = c.customer_id
JOIN products p ON p.product_id  = o.product_id
ORDER BY c.customer_id, o.order_date, o.order_id;
```

| Customer | Order | Date | Product | Qty | Unit price (KES) | Line total (KES) |
| --- | --- | --- | --- | --- | --- | --- |
| Amina Wanjiru | 5001 | 2026-10-02 | Wireless Mouse | 2 | 1,500 | 3,000 |
| Amina Wanjiru | 5002 | 2026-10-02 | 27in Monitor | 1 | 32,500 | 32,500 |
| Brian Otieno | 5003 | 2026-10-05 | USB-C Charger 65W | 1 | 3,200 | 3,200 |
| Brian Otieno | 5004 | 2026-10-05 | HDMI Cable 2m | 3 | 650 | 1,950 |
| Grace Muthoni | 5005 | 2026-10-08 | Noise-Cancelling Headphones | 1 | 18,500 | 18,500 |
| David Kiprop | 5006 | 2026-10-11 | External SSD 1TB | 2 | 12,999 | 25,998 |
| David Kiprop | 5007 | 2026-10-11 | Wireless Mouse | 1 | 1,500 | 1,500 |
| Fatuma Hassan | 5008 | 2026-10-14 | Laptop Stand (Aluminium) | 1 | 2,950 | 2,950 |
| Peter Kamau | 5009 | 2026-10-15 | 27in Monitor | 2 | 32,500 | 65,000 |
| Peter Kamau | 5010 | 2026-10-15 | Mechanical Keyboard | 1 | 8,900 | 8,900 |
| Peter Kamau | 5020 | 2026-10-30 | HDMI Cable 2m | 5 | 650 | 3,250 |
| Lucy Achieng | 5011 | 2026-10-20 | HDMI Cable 2m | 4 | 650 | 2,600 |
| Lucy Achieng | 5012 | 2026-10-20 | Noise-Cancelling Headphones | 1 | 18,500 | 18,500 |
| Lucy Achieng | 5019 | 2026-10-28 | Laptop Stand (Aluminium) | 2 | 2,950 | 5,900 |
| Samuel Mwangi | 5013 | 2026-10-22 | USB-C Charger 65W | 2 | 3,200 | 6,400 |

### Q2. Total value of orders per customer

A LEFT JOIN keeps customers with no orders in the list (they would show a total of 0); here all eight have ordered.

```sql
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       COUNT(o.order_id) AS orders_placed,
       COALESCE(SUM(o.quantity * o.unit_price), 0) AS total_value_kes
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, customer_name
ORDER BY total_value_kes DESC;
```

| Customer | Orders | Total value (KES) |
| --- | --- | --- |
| Peter Kamau | 3 | 77,150 |
| Amina Wanjiru | 2 | 35,500 |
| David Kiprop | 2 | 27,498 |
| Lucy Achieng | 3 | 27,000 |
| Grace Muthoni | 1 | 18,500 |
| Samuel Mwangi | 1 | 6,400 |
| Brian Otieno | 2 | 5,150 |
| Fatuma Hassan | 1 | 2,950 |

### Q3. Products priced between KES 1,000 and KES 10,000

```sql
SELECT product_id, source_product_code, product_name, unit_price, stock_quantity
FROM products
WHERE unit_price BETWEEN 1000 AND 10000
ORDER BY unit_price;
```

| Code | Product | Price (KES) | In stock |
| --- | --- | --- | --- |
| P-200 | Wireless Mouse | 1,500 | 120 |
| P-202 | Laptop Stand (Aluminium) | 2,950 | 28 |
| P-201 | USB-C Charger 65W | 3,200 | 45 |
| P-203 | Mechanical Keyboard | 8,900 | 0 |

### Q4. Customers whose orders total more than KES 30,000

HAVING filters on the aggregated total, which WHERE cannot do.

```sql
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       c.email,
       SUM(o.quantity * o.unit_price) AS total_value_kes
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, customer_name, c.email
HAVING SUM(o.quantity * o.unit_price) > 30000
ORDER BY total_value_kes DESC;
```

| Customer | Email | Total value (KES) |
| --- | --- | --- |
| Peter Kamau | peter.kamau@example.com | 77,150 |
| Amina Wanjiru | amina.wanjiru@example.com | 35,500 |

### Q5. Individual orders worth more than KES 30,000

The brief's "customers with orders exceeding a certain amount" can mean a customer's total (Q4) or a single order, so both are included.

```sql
SELECT o.order_id, o.order_date,
       c.first_name || ' ' || c.last_name AS customer_name,
       p.product_name, o.quantity,
       o.quantity * o.unit_price AS order_value_kes
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = o.product_id
WHERE o.quantity * o.unit_price > 30000
ORDER BY order_value_kes DESC;
```

| Order | Date | Customer | Product | Qty | Order value (KES) |
| --- | --- | --- | --- | --- | --- |
| 5009 | 2026-10-15 | Peter Kamau | 27in Monitor | 2 | 65,000 |
| 5002 | 2026-10-02 | Amina Wanjiru | 27in Monitor | 1 | 32,500 |

## 6. Report: orders and revenue per product

Total revenue from the 15 valid orders is KES 200,148, from 29 units sold to 8 customers. The 27in Monitor alone brings in almost half of it (48.7%); the HDMI cable sells the most units (12) but earns only 3.9%.

### R1. Product report with customer information

For each product, the report shows its orders, units and revenue, which customers bought it, and its top customer by spend. Two common table expressions (CTEs) work out each customer's spend per product and rank the buyers. The full query is R1 in `queries.sql`.

| Product | Price (KES) | In stock | Orders | Units | Customers who bought it | Top customer (city) | Revenue (KES) | Share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 27in Monitor | 32,500 | 12 | 2 | 3 | Amina Wanjiru, Peter Kamau | Peter Kamau (Nairobi) | 97,500 | 48.7% |
| Noise-Cancelling Headphones | 18,500 | 8 | 2 | 2 | Grace Muthoni, Lucy Achieng | Grace Muthoni (Nakuru) | 37,000 | 18.5% |
| External SSD 1TB | 12,999 | 20 | 1 | 2 | David Kiprop | David Kiprop (Eldoret) | 25,998 | 13.0% |
| USB-C Charger 65W | 3,200 | 45 | 2 | 3 | Brian Otieno, Samuel Mwangi | Samuel Mwangi (Nyeri) | 9,600 | 4.8% |
| Mechanical Keyboard | 8,900 | 0 | 1 | 1 | Peter Kamau | Peter Kamau (Nairobi) | 8,900 | 4.4% |
| Laptop Stand (Aluminium) | 2,950 | 28 | 2 | 3 | Fatuma Hassan, Lucy Achieng | Lucy Achieng (Nairobi) | 8,850 | 4.4% |
| HDMI Cable 2m | 650 | 300 | 3 | 12 | Brian Otieno, Lucy Achieng, Peter Kamau | Peter Kamau (Nairobi) | 7,800 | 3.9% |
| Wireless Mouse | 1,500 | 120 | 2 | 3 | Amina Wanjiru, David Kiprop | Amina Wanjiru (Nairobi) | 4,500 | 2.2% |
| Total | | | 15 | 29 | 8 customers | | 200,148 | 100% |

The headphones had a tie (Grace Muthoni and Lucy Achieng each spent KES 18,500); the query breaks ties by the lower customer ID. Because products are LEFT JOINed, a product with no sales would still appear with zero revenue. The Mechanical Keyboard shows 0 in stock after its negative stock figure was corrected, so it needs restocking.

### R2. Revenue by customer city

```sql
SELECT c.city,
       COUNT(DISTINCT c.customer_id)  AS customers,
       COUNT(o.order_id)              AS total_orders,
       SUM(o.quantity * o.unit_price) AS revenue_kes
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.city
ORDER BY revenue_kes DESC;
```

| City | Customers | Orders | Revenue (KES) |
| --- | --- | --- | --- |
| Nairobi | 3 | 8 | 139,650 |
| Eldoret | 1 | 2 | 27,498 |
| Nakuru | 1 | 1 | 18,500 |
| Nyeri | 1 | 1 | 6,400 |
| Kisumu | 1 | 2 | 5,150 |
| Mombasa | 1 | 1 | 2,950 |

Nairobi customers account for 70% of revenue (KES 139,650 of 200,148).

## 7. Limitations and next steps

The project runs once as a full load: it deletes and rebuilds the database each time. A production version would load incrementally, adding only new or changed records, for example using a last-modified timestamp or Change Data Capture. Other improvements:

- Replace the product CSV with a call to the supplier's API, keeping the same validation code.
- Split orders into `orders` and `order_items` so one order can hold several products.
- Reduce `stock_quantity` when orders are loaded, inside the same transaction.
- Send rejected records to a review queue so staff can correct and reload them.
- Schedule the script (cron or Airflow) and alert someone when the reject count rises.

## How to run

The project needs Python 3.8 or later and nothing else, because sqlite3 is part of the standard library.

```
python3 sources/build_legacy_crm.py   # create the source CRM database
python3 integrate.py                  # build central.db
python3 run_queries.py                # run every query, write results.md
python3 test_integrity.py             # run the 16 integrity and management tests
```
