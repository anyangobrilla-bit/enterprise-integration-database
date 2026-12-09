-- ============================================================================
-- 1. DATABASE & SCHEMA SETUP
-- ============================================================================

-- Clear pre-existing objects for clean execution
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS staging_products CASCADE;

-- ============================================================================
-- 2. TARGET TABLES
-- ============================================================================

-- Table 1: Customers (Integrated from Legacy RDBMS)
CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address VARCHAR(150),
    city VARCHAR(50),
    country VARCHAR(50) DEFAULT 'Kenya',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 2: Products (Integrated from External CSV/API)
CREATE TABLE products (
    product_id INT PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) DEFAULT 'General',
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    stock_quantity INT NOT NULL CHECK (stock_quantity >= 0),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table 3: Customer Orders
CREATE TABLE orders (
    order_id INT PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'Completed' CHECK (status IN ('Pending', 'Completed', 'Cancelled')),
    total_amount NUMERIC(12, 2) DEFAULT 0.00 CHECK (total_amount >= 0),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) 
        REFERENCES customers(customer_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- Table 4: Order Line Items (Junction Table)
CREATE TABLE order_items (
    order_item_id INT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    CONSTRAINT fk_items_order FOREIGN KEY (order_id) 
        REFERENCES orders(order_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_items_product FOREIGN KEY (product_id) 
        REFERENCES products(product_id) ON UPDATE CASCADE ON DELETE RESTRICT
);
-- Direct migration/insertion from Legacy RDBMS into Centralized Customer Table
INSERT INTO customers (customer_id, first_name, last_name, email, phone, address, city, country)
VALUES
(101, 'Brilla', 'Anyango', 'brilla.anyango@example.com', '+254711000111', 'Gigiri Campus, KSTVET', 'Nairobi', 'Kenya'),
(102, 'David', 'Ochieng', 'david.ochieng@example.com', '+254722000222', 'Kisumu Central', 'Kisumu', 'Kenya'),
(103, 'Amina', 'Hassan', 'amina.hassan@example.com', '+254733000333', 'Mombasa CBD', 'Mombasa', 'Kenya'),
(104, 'John', 'Kamau', 'john.kamau@example.com', '+254744000444', 'Westlands', 'Nairobi', 'Kenya'),
(105, 'Grace', 'Wambui', 'grace.wambui@example.com', '+254755000555', 'Section 58', 'Nakuru', 'Kenya');
-- Create Staging Table for Raw External Product Data
CREATE TABLE staging_products (
    raw_product_id VARCHAR(50),
    raw_product_name VARCHAR(150),
    raw_category VARCHAR(50),
    raw_unit_price VARCHAR(50),
    raw_stock_quantity VARCHAR(50)
);

-- Simulating raw CSV / REST API stream ingestion
INSERT INTO staging_products (raw_product_id, raw_product_name, raw_category, raw_unit_price, raw_stock_quantity)
VALUES
('201', 'HP Pavilion x360 Laptop', 'Electronics', '85000.00', '15'),
('202', 'Samsung Galaxy A26 5G', 'Electronics', '32000.00', '30'),
('203', 'Wireless Ergonomic Mouse', 'Accessories', '2500.00', '100'),
('204', 'Mechanical RGB Keyboard', 'Accessories', '7500.00', '45'),
('205', '27-inch 4K Monitor', 'Electronics', '48000.00', '12'),
('206', 'INVALID_PRODUCT_TEST', 'Unknown', NULL, '-5'); -- Intentionally bad row for testing validation
-- Insert validated & type-casted product data into target production table
INSERT INTO products (product_id, product_name, category, unit_price, stock_quantity)
SELECT 
    CAST(raw_product_id AS INT),
    TRIM(raw_product_name),
    COALESCE(TRIM(raw_category), 'General'),
    CAST(raw_unit_price AS NUMERIC(10,2)),
    CAST(raw_stock_quantity AS INT)
FROM staging_products
WHERE raw_product_id IS NOT NULL 
  AND raw_unit_price IS NOT NULL 
  AND CAST(raw_unit_price AS NUMERIC) >= 0
  AND CAST(raw_stock_quantity AS INT) >= 0;
  -- Insert Sample Orders
INSERT INTO orders (order_id, customer_id, order_date, status, total_amount)
VALUES
(1001, 101, '2026-10-15', 'Completed', 117000.00),
(1002, 102, '2026-10-18', 'Completed', 32000.00),
(1003, 101, '2026-10-22', 'Completed', 10000.00),
(1004, 103, '2026-10-25', 'Pending',   2500.00),
(1005, 104, '2026-10-26', 'Completed', 96000.00);

-- Insert Sample Order Line Items
INSERT INTO order_items (order_item_id, order_id, product_id, quantity, unit_price)
VALUES
-- Order 1001 by Brilla Anyango: 1 Laptop (85k) + 1 Phone (32k) = 117,000
(1, 1001, 201, 1, 85000.00),
(2, 1001, 202, 1, 32000.00),

-- Order 1002 by David Ochieng: 1 Phone (32k)
(3, 1002, 202, 1, 32000.00),

-- Order 1003 by Brilla Anyango: 4 Ergonomic Mice (2.5k x 4 = 10,000)
(4, 1003, 203, 4, 2500.00),

-- Order 1004 by Amina Hassan: 1 Ergonomic Mouse (2.5k)
(5, 1004, 203, 1, 2500.00),

-- Order 1005 by John Kamau: 2 Monitors (48k x 2 = 96,000)
(6, 1005, 205, 2, 48000.00);
SELECT 
    c.customer_id,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    c.email,
    o.order_id,
    o.order_date,
    p.product_name,
    p.category,
    oi.quantity,
    oi.unit_price AS purchase_price,
    (oi.quantity * oi.unit_price) AS line_total
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
INNER JOIN order_items oi ON o.order_id = oi.order_id
INNER JOIN products p ON oi.product_id = p.product_id
ORDER BY o.order_date DESC, o.order_id;
SELECT 
    c.customer_id,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    c.email,
    COUNT(DISTINCT o.order_id) AS total_orders_placed,
    COALESCE(SUM(o.total_amount), 0.00) AS total_lifetime_value
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status != 'Cancelled'
GROUP BY c.customer_id, c.first_name, c.last_name, c.email
ORDER BY total_lifetime_value DESC;
SELECT 
    product_id,
    product_name,
    category,
    unit_price,
    stock_quantity
FROM products
WHERE unit_price BETWEEN 5000.00 AND 50000.00
ORDER BY unit_price DESC;
SELECT 
    c.customer_id,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    c.email,
    o.order_id,
    o.order_date,
    o.total_amount
FROM customers c
INNER JOIN orders o ON c.customer_id = o.customer_id
WHERE o.total_amount > 50000.00
ORDER BY o.total_amount DESC;
SELECT 
    p.product_id,
    p.product_name,
    p.category,
    p.unit_price AS current_catalog_price,
    p.stock_quantity AS current_stock,
    COALESCE(SUM(oi.quantity), 0) AS total_units_sold,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS total_revenue_generated
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
LEFT JOIN orders o ON oi.order_id = o.order_id AND o.status = 'Completed'
GROUP BY p.product_id, p.product_name, p.category, p.unit_price, p.stock_quantity
ORDER BY total_revenue_generated DESC;
-- Trigger function to strip whitespace and enforce lowercase email format before insertion
CREATE OR REPLACE FUNCTION sanitize_customer_input()
RETURNS TRIGGER AS $$
BEGIN
    NEW.email := LOWER(TRIM(NEW.email));
    NEW.first_name := TRIM(NEW.first_name);
    NEW.last_name := TRIM(NEW.last_name);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_sanitize_customer
BEFORE INSERT OR UPDATE ON customers
FOR EACH ROW
EXECUTE FUNCTION sanitize_customer_input();