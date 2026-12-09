-- Queries on the integrated database (central.db).
-- Each query starts with a "-- name:" line so run_queries.py can label its output.
-- Parameters are written as literal values here; in an application, bind them.

-- name: Q1 Customer details with the products they ordered
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       c.email,
       c.city,
       o.order_id,
       o.order_date,
       p.product_name,
       o.quantity,
       o.unit_price,
       o.quantity * o.unit_price AS line_total
FROM customers c
JOIN orders   o ON o.customer_id = c.customer_id
JOIN products p ON p.product_id  = o.product_id
ORDER BY c.customer_id, o.order_date, o.order_id;

-- name: Q2 Total value of orders per customer
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       COUNT(o.order_id)                         AS orders_placed,
       COALESCE(SUM(o.quantity * o.unit_price), 0) AS total_value_kes
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, customer_name
ORDER BY total_value_kes DESC;

-- name: Q3 Products priced between KES 1,000 and KES 10,000
SELECT product_id,
       source_product_code,
       product_name,
       unit_price,
       stock_quantity
FROM products
WHERE unit_price BETWEEN 1000 AND 10000
ORDER BY unit_price;

-- name: Q4 Customers whose orders total more than KES 30,000
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       c.email,
       SUM(o.quantity * o.unit_price) AS total_value_kes
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, customer_name, c.email
HAVING SUM(o.quantity * o.unit_price) > 30000
ORDER BY total_value_kes DESC;

-- name: Q5 Individual orders worth more than KES 30,000
-- (the instruction can be read per order as well as per customer total, so both are shown)
SELECT o.order_id,
       o.order_date,
       c.first_name || ' ' || c.last_name AS customer_name,
       p.product_name,
       o.quantity,
       o.quantity * o.unit_price AS order_value_kes
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = o.product_id
WHERE o.quantity * o.unit_price > 30000
ORDER BY order_value_kes DESC;

-- name: R1 Report: orders and revenue per product, with customer information
WITH product_customer AS (
    SELECT o.product_id,
           o.customer_id,
           SUM(o.quantity * o.unit_price) AS spend
    FROM orders o
    GROUP BY o.product_id, o.customer_id
),
top_buyer AS (
    SELECT pc.product_id,
           c.first_name || ' ' || c.last_name AS top_customer,
           c.city                             AS top_customer_city,
           ROW_NUMBER() OVER (PARTITION BY pc.product_id ORDER BY pc.spend DESC, c.customer_id) AS rn
    FROM product_customer pc
    JOIN customers c ON c.customer_id = pc.customer_id
)
SELECT p.product_id,
       p.product_name,
       p.unit_price                                  AS current_price,
       p.stock_quantity,
       COUNT(o.order_id)                             AS total_orders,
       COALESCE(SUM(o.quantity), 0)                  AS units_sold,
       COUNT(DISTINCT o.customer_id)                 AS distinct_customers,
       (SELECT GROUP_CONCAT(name, ', ') FROM (
            SELECT DISTINCT c2.first_name || ' ' || c2.last_name AS name
            FROM orders o2 JOIN customers c2 ON c2.customer_id = o2.customer_id
            WHERE o2.product_id = p.product_id ORDER BY name)) AS customers,
       tb.top_customer,
       tb.top_customer_city,
       COALESCE(SUM(o.quantity * o.unit_price), 0)   AS revenue_kes,
       ROUND(100.0 * COALESCE(SUM(o.quantity * o.unit_price), 0)
             / (SELECT SUM(quantity * unit_price) FROM orders), 1) AS revenue_share_pct
FROM products p
LEFT JOIN orders o     ON o.product_id = p.product_id
LEFT JOIN top_buyer tb ON tb.product_id = p.product_id AND tb.rn = 1
GROUP BY p.product_id, p.product_name, p.unit_price, p.stock_quantity, tb.top_customer, tb.top_customer_city
ORDER BY revenue_kes DESC;

-- name: R2 Report: revenue by customer city
SELECT c.city,
       COUNT(DISTINCT c.customer_id)  AS customers,
       COUNT(o.order_id)              AS total_orders,
       SUM(o.quantity * o.unit_price) AS revenue_kes
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.city
ORDER BY revenue_kes DESC;

-- name: R3 Report totals
SELECT COUNT(DISTINCT customer_id)  AS customers_with_orders,
       COUNT(*)                     AS orders,
       SUM(quantity)                AS units_sold,
       SUM(quantity * unit_price)   AS total_revenue_kes
FROM orders;

-- name: V1 Validation: records fixed or rejected during integration
SELECT source, record_key, action, issue
FROM integration_log
ORDER BY action DESC, source, record_key;

-- name: V2 Validation: orphan check (should return no rows)
SELECT o.order_id
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN products  p ON p.product_id  = o.product_id
WHERE c.customer_id IS NULL OR p.product_id IS NULL;
