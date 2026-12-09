-- Centralized database schema
-- Integrates the Customer Data System (relational) and the Product Data System (CSV/API).
-- Target: SQLite 3 (standard SQL; ports to PostgreSQL/MySQL with minor type changes).

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_order_details;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS integration_log;

-- Customers: one row per real customer, loaded from the legacy CRM.
CREATE TABLE customers (
    customer_id         INTEGER PRIMARY KEY,             -- surrogate key used inside this system
    source_customer_no  TEXT    NOT NULL UNIQUE,         -- original key in the CRM (for traceability)
    first_name          TEXT    NOT NULL,
    last_name           TEXT    NOT NULL,
    email               TEXT    UNIQUE,                  -- NULL allowed if source email was invalid
    phone               TEXT,                            -- normalized to +254XXXXXXXXX
    street              TEXT,
    city                TEXT,
    postal_code         TEXT,
    loaded_at           TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (email IS NULL OR email LIKE '%_@_%._%')
);

-- Products: one row per product, loaded from the external CSV/API.
CREATE TABLE products (
    product_id           INTEGER PRIMARY KEY,
    source_product_code  TEXT    NOT NULL UNIQUE,
    product_name         TEXT    NOT NULL,
    unit_price           NUMERIC NOT NULL CHECK (unit_price >= 0),   -- KES
    stock_quantity       INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    loaded_at            TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Orders: links customers to products.
-- unit_price is copied from products at load time so later price changes
-- do not rewrite the value of past orders.
CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(customer_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    product_id   INTEGER NOT NULL REFERENCES products(product_id)   ON UPDATE CASCADE ON DELETE RESTRICT,
    order_date   TEXT    NOT NULL CHECK (order_date GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   NUMERIC NOT NULL CHECK (unit_price >= 0)
);

CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_product  ON orders(product_id);
CREATE INDEX idx_products_price  ON products(unit_price);

-- Audit trail of every record that was fixed or rejected during integration.
CREATE TABLE integration_log (
    log_id      INTEGER PRIMARY KEY,
    source      TEXT NOT NULL,          -- 'crm', 'products', 'orders'
    record_key  TEXT,                   -- source key of the record
    issue       TEXT NOT NULL,
    action      TEXT NOT NULL CHECK (action IN ('fixed', 'flagged', 'rejected')),
    logged_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Convenience view joining the three main tables.
CREATE VIEW v_order_details AS
SELECT o.order_id,
       o.order_date,
       c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       c.email,
       c.city,
       p.product_id,
       p.product_name,
       o.quantity,
       o.unit_price,
       o.quantity * o.unit_price AS line_total
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = o.product_id;
