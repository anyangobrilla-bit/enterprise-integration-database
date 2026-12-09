# Query results

## Q1 Customer details with the products they ordered

```sql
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
```

| customer_id | customer_name | email | city | order_id | order_date | product_name | quantity | unit_price | line_total |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Amina Wanjiru | amina.wanjiru@example.com | Nairobi | 5001 | 2026-10-02 | Wireless Mouse | 2 | 1500 | 3000 |
| 1 | Amina Wanjiru | amina.wanjiru@example.com | Nairobi | 5002 | 2026-10-02 | 27in Monitor | 1 | 32500 | 32500 |
| 2 | Brian Otieno | brian.otieno@example.com | Kisumu | 5003 | 2026-10-05 | USB-C Charger 65W | 1 | 3200 | 3200 |
| 2 | Brian Otieno | brian.otieno@example.com | Kisumu | 5004 | 2026-10-05 | HDMI Cable 2m | 3 | 650 | 1950 |
| 3 | Grace Muthoni |  | Nakuru | 5005 | 2026-10-08 | Noise-Cancelling Headphones | 1 | 18500 | 18500 |
| 4 | David Kiprop | david.kiprop@example.com | Eldoret | 5006 | 2026-10-11 | External SSD 1TB | 2 | 12999 | 25998 |
| 4 | David Kiprop | david.kiprop@example.com | Eldoret | 5007 | 2026-10-11 | Wireless Mouse | 1 | 1500 | 1500 |
| 5 | Fatuma Hassan | fatuma.hassan@example.com | Mombasa | 5008 | 2026-10-14 | Laptop Stand (Aluminium) | 1 | 2950 | 2950 |
| 6 | Peter Kamau | peter.kamau@example.com | Nairobi | 5009 | 2026-10-15 | 27in Monitor | 2 | 32500 | 65000 |
| 6 | Peter Kamau | peter.kamau@example.com | Nairobi | 5010 | 2026-10-15 | Mechanical Keyboard | 1 | 8900 | 8900 |
| 6 | Peter Kamau | peter.kamau@example.com | Nairobi | 5020 | 2026-10-30 | HDMI Cable 2m | 5 | 650 | 3250 |
| 7 | Lucy Achieng | lucy.achieng@example.com | Nairobi | 5011 | 2026-10-20 | HDMI Cable 2m | 4 | 650 | 2600 |
| 7 | Lucy Achieng | lucy.achieng@example.com | Nairobi | 5012 | 2026-10-20 | Noise-Cancelling Headphones | 1 | 18500 | 18500 |
| 7 | Lucy Achieng | lucy.achieng@example.com | Nairobi | 5019 | 2026-10-28 | Laptop Stand (Aluminium) | 2 | 2950 | 5900 |
| 8 | Samuel Mwangi |  | Nyeri | 5013 | 2026-10-22 | USB-C Charger 65W | 2 | 3200 | 6400 |

## Q2 Total value of orders per customer

```sql
SELECT c.customer_id,
       c.first_name || ' ' || c.last_name AS customer_name,
       COUNT(o.order_id)                         AS orders_placed,
       COALESCE(SUM(o.quantity * o.unit_price), 0) AS total_value_kes
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, customer_name
ORDER BY total_value_kes DESC;
```

| customer_id | customer_name | orders_placed | total_value_kes |
|---|---|---|---|
| 6 | Peter Kamau | 3 | 77150 |
| 1 | Amina Wanjiru | 2 | 35500 |
| 4 | David Kiprop | 2 | 27498 |
| 7 | Lucy Achieng | 3 | 27000 |
| 3 | Grace Muthoni | 1 | 18500 |
| 8 | Samuel Mwangi | 1 | 6400 |
| 2 | Brian Otieno | 2 | 5150 |
| 5 | Fatuma Hassan | 1 | 2950 |

## Q3 Products priced between KES 1,000 and KES 10,000

```sql
SELECT product_id,
       source_product_code,
       product_name,
       unit_price,
       stock_quantity
FROM products
WHERE unit_price BETWEEN 1000 AND 10000
ORDER BY unit_price;
```

| product_id | source_product_code | product_name | unit_price | stock_quantity |
|---|---|---|---|---|
| 1 | P-200 | Wireless Mouse | 1500 | 120 |
| 3 | P-202 | Laptop Stand (Aluminium) | 2950 | 28 |
| 2 | P-201 | USB-C Charger 65W | 3200 | 45 |
| 4 | P-203 | Mechanical Keyboard | 8900 | 0 |

## Q4 Customers whose orders total more than KES 30,000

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

| customer_id | customer_name | email | total_value_kes |
|---|---|---|---|
| 6 | Peter Kamau | peter.kamau@example.com | 77150 |
| 1 | Amina Wanjiru | amina.wanjiru@example.com | 35500 |

## Q5 Individual orders worth more than KES 30,000

```sql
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
```

| order_id | order_date | customer_name | product_name | quantity | order_value_kes |
|---|---|---|---|---|---|
| 5009 | 2026-10-15 | Peter Kamau | 27in Monitor | 2 | 65000 |
| 5002 | 2026-10-02 | Amina Wanjiru | 27in Monitor | 1 | 32500 |

## R1 Report: orders and revenue per product, with customer information

```sql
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
```

| product_id | product_name | current_price | stock_quantity | total_orders | units_sold | distinct_customers | customers | top_customer | top_customer_city | revenue_kes | revenue_share_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 27in Monitor | 32500 | 12 | 2 | 3 | 2 | Amina Wanjiru, Peter Kamau | Peter Kamau | Nairobi | 97500 | 48.70 |
| 7 | Noise-Cancelling Headphones | 18500 | 8 | 2 | 2 | 2 | Grace Muthoni, Lucy Achieng | Grace Muthoni | Nakuru | 37000 | 18.50 |
| 8 | External SSD 1TB | 12999 | 20 | 1 | 2 | 1 | David Kiprop | David Kiprop | Eldoret | 25998 | 13.00 |
| 2 | USB-C Charger 65W | 3200 | 45 | 2 | 3 | 2 | Brian Otieno, Samuel Mwangi | Samuel Mwangi | Nyeri | 9600 | 4.80 |
| 4 | Mechanical Keyboard | 8900 | 0 | 1 | 1 | 1 | Peter Kamau | Peter Kamau | Nairobi | 8900 | 4.40 |
| 3 | Laptop Stand (Aluminium) | 2950 | 28 | 2 | 3 | 2 | Fatuma Hassan, Lucy Achieng | Lucy Achieng | Nairobi | 8850 | 4.40 |
| 6 | HDMI Cable 2m | 650 | 300 | 3 | 12 | 3 | Brian Otieno, Lucy Achieng, Peter Kamau | Peter Kamau | Nairobi | 7800 | 3.90 |
| 1 | Wireless Mouse | 1500 | 120 | 2 | 3 | 2 | Amina Wanjiru, David Kiprop | Amina Wanjiru | Nairobi | 4500 | 2.20 |

## R2 Report: revenue by customer city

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

| city | customers | total_orders | revenue_kes |
|---|---|---|---|
| Nairobi | 3 | 8 | 139650 |
| Eldoret | 1 | 2 | 27498 |
| Nakuru | 1 | 1 | 18500 |
| Nyeri | 1 | 1 | 6400 |
| Kisumu | 1 | 2 | 5150 |
| Mombasa | 1 | 1 | 2950 |

## R3 Report totals

```sql
SELECT COUNT(DISTINCT customer_id)  AS customers_with_orders,
       COUNT(*)                     AS orders,
       SUM(quantity)                AS units_sold,
       SUM(quantity * unit_price)   AS total_revenue_kes
FROM orders;
```

| customers_with_orders | orders | units_sold | total_revenue_kes |
|---|---|---|---|
| 8 | 15 | 29 | 200148 |

## V1 Validation: records fixed or rejected during integration

```sql
SELECT source, record_key, action, issue
FROM integration_log
ORDER BY action DESC, source, record_key;
```

| source | record_key | action | issue |
|---|---|---|---|
| crm | C-1006 | rejected | duplicate customer number |
| crm | C-1007 | rejected | missing customer name |
| orders | 5014 | rejected | unknown customer 'C-1999' |
| orders | 5015 | rejected | unknown or rejected product 'P-999' |
| orders | 5016 | rejected | invalid date '2026-13-40' |
| orders | 5017 | rejected | quantity must be > 0 (got '0') |
| orders | 5018 | rejected | unknown or rejected product 'P-206' |
| products | P-206 | rejected | missing or invalid price '' |
| products | P-209 | rejected | missing or invalid price 'abc' |
| crm | C-1005 | flagged | missing phone; loaded without it |
| crm | C-1002 | fixed | name had extra spaces or wrong case |
| crm | C-1002 | fixed | email lower-cased |
| crm | C-1003 | fixed | invalid email 'grace.muthoni@example' set to NULL |
| crm | C-1009 | fixed | email 'amina.wanjiru@example.com' already used by another customer; set to NULL |
| orders | 5004 | fixed | date '05/10/2026' converted to 2026-10-05 |
| products | P-201 | fixed | price 'KES 3,200' converted to 3200.0 |
| products | P-202 | fixed | product name trimmed |
| products | P-202 | fixed | duplicate product code; newer row kept |
| products | P-203 | fixed | negative stock -5 set to 0 |

## V2 Validation: orphan check (should return no rows)

```sql
SELECT o.order_id
FROM orders o
LEFT JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN products  p ON p.product_id  = o.product_id
WHERE c.customer_id IS NULL OR p.product_id IS NULL;
```

_No rows returned._
