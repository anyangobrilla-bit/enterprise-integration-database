# Integrity and management tests

16 of 16 tests passed. All changes were rolled back afterwards.

| Group | Test | Result | Detail |
|---|---|---|---|
| Integrity | Order for a customer that does not exist | PASS | refused: FOREIGN KEY constraint failed |
| Integrity | Order for a product that does not exist | PASS | refused: FOREIGN KEY constraint failed |
| Integrity | Order with quantity 0 | PASS | refused: CHECK constraint failed: quantity > 0 |
| Integrity | Order with a badly formatted date | PASS | refused: CHECK constraint failed: order_date GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]' |
| Integrity | Product with a negative price | PASS | refused: CHECK constraint failed: unit_price >= 0 |
| Integrity | Product with negative stock | PASS | refused: CHECK constraint failed: stock_quantity >= 0 |
| Integrity | Customer with no last name | PASS | refused: NOT NULL constraint failed: customers.last_name |
| Integrity | Second customer with an email already in use | PASS | refused: UNIQUE constraint failed: customers.email |
| Integrity | Second customer with the same CRM number | PASS | refused: UNIQUE constraint failed: customers.source_customer_no |
| Integrity | Deleting a customer who has orders | PASS | refused: FOREIGN KEY constraint failed |
| Integrity | Deleting a product that has been ordered | PASS | refused: FOREIGN KEY constraint failed |
| Integrity | No orphaned orders after integration | PASS | 0 orphaned orders |
| Management | Price rise of 10% on the monitor leaves past order values unchanged | PASS | monitor revenue before 97,500, after 97,500; new catalog price 35,750 |
| Management | Correcting a customer's email updates every order view at once | PASS | view now shows grace.muthoni@example.com |
| Management | New order for 2 mice is accepted and stock falls from 120 to 118 | PASS | stock now 118 |
| Management | Selling a keyboard with 0 in stock is refused | PASS | refused: CHECK constraint failed: stock_quantity >= 0 |
