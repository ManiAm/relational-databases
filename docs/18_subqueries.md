# Subqueries

In [Joining Tables](17_joining_tables.md), you saw how joins combine rows from multiple tables side by side. A **subquery** offers a different approach — it places a `SELECT` statement inside another SQL statement. The outer statement uses the result of the inner query as part of its own logic.

Think of it like a two-step question: *"First, find **this** list of values, then use that list to look up **those** rows."* Instead of running two separate queries and copying the result by hand, a subquery lets the database do both steps in one go.

Subqueries can appear in several places:

| Context  | Purpose                                 | Example                      |
|----------|-----------------------------------------|------------------------------|
| `WHERE`  | Filter rows based on a list or value    | `WHERE id IN (SELECT …)`     |
| `SELECT` | Calculate a per-row value               | Order count per customer     |
| `FROM`   | Use a query result as a temporary table | Aggregate, then filter       |
| `HAVING` | Filter groups based on another query    | Compare group totals         |

The database logically evaluates a subquery from the inside out: it runs the inner query first, then feeds the result into the outer query. In practice, the query optimizer may choose a different execution strategy, but the logical result is the same.

## Example Tables

The examples in this chapter use three small tables — `customers`, `orders`, and `order_items` — that together represent a simple order system:

<img src="../pics/subqueries-sample-database.png" alt="sample" width="850">

This dataset is designed so that:

- **Alice** has three orders (101, 102, 103) and purchased a Pen twice.
- **Bob** has one order (104).
- **Carol** has no orders at all.
- Order 101 contains multiple products (Pen and Book).

These characteristics make it easy to demonstrate all the important subquery behaviors — nesting, correlation, existence checks, duplicates, and more.

## Subqueries in WHERE

Subqueries are most commonly used inside a `WHERE` clause with operators like `IN`.

Suppose you want to find customers who ordered a Pen. The product information is in `order_items`, but the customer association is in `orders`. Neither table alone gives you the answer — a subquery lets you combine both steps in a single statement.

Start with the inner query — find which orders contain a Pen:

```sql
SELECT order_id
FROM order_items
WHERE product = 'Pen';
```

```text
order_id|
--------+
     101|
     102|
     104|
```

Now use that result in an outer query to look up the customer IDs:

```sql
SELECT customer_id
FROM orders
WHERE order_id IN (SELECT order_id
                   FROM order_items
                   WHERE product = 'Pen');
```

```text
customer_id|
-----------+
          1|
          1|
          2|
```

The database evaluates the inner query first, which returns `101`, `102`, and `104`. It then substitutes those values into the outer query, which effectively becomes:

```sql
SELECT customer_id
FROM orders
WHERE order_id IN (101, 102, 104);
```

Alice (`customer_id = 1`) appears twice because two of her orders (101 and 102) contain a Pen.

### Nesting Multiple Levels

Subqueries can be nested further. The following query adds a third level to find the names of customers who purchased a Pen:

```sql
SELECT name
FROM customers
WHERE customer_id IN (SELECT customer_id
                      FROM orders
                      WHERE order_id IN (SELECT order_id
                                         FROM order_items
                                         WHERE product = 'Pen'));
```

```text
name |
-----+
Alice|
Bob  |
```

This query works in three steps:

1. **Innermost query** (`order_items`) — finds orders containing a Pen → `101, 102, 104`
2. **Middle query** (`orders`) — finds customer IDs for those orders → `1, 1, 2`
3. **Outer query** (`customers`) — retrieves customer names for those IDs → `Alice, Bob`

> **Tip:** Indent subqueries to make nested levels easier to read and debug. Each level of nesting should be indented further than the one above it.

> **Note:** A subquery used with `IN` must return a single column. SQL also supports multi-column comparisons using row constructors (e.g., `WHERE (a, b) IN (SELECT x, y FROM …)`), where the number of columns must match on both sides.

## Correlated Subqueries

The subqueries above are **non-correlated** — they do not reference the outer query and can be evaluated independently. A **correlated subquery** is different: it references a column from the outer query, so it is logically re-evaluated for each row the outer query processes. (The actual execution strategy depends on the query optimizer.)

Suppose you want to list every customer along with how many orders they have placed. The customer names are in `customers`, but the orders are in `orders`. You need to count orders *per customer* — and a correlated subquery does exactly that:

```sql
SELECT c.name,
       (SELECT COUNT(*)
        FROM orders AS o
        WHERE o.customer_id = c.customer_id) AS num_orders
FROM customers AS c;
```

```text
name |num_orders|
-----+----------+
Alice|         3|
Bob  |         1|
Carol|         0|
```

### How It Works

The subquery sits inside the `SELECT` list, so it runs once for each customer row:

1. The outer query picks the first customer — Alice (`customer_id` `1`).
2. The inner query counts how many rows in `orders` have `customer_id = 1` → **3**.
3. The outer query moves to the next customer — Bob (`customer_id` `2`).
4. The inner query counts orders for `customer_id = 2` → **1**.
5. The outer query moves to Carol (`customer_id` `3`).
6. The inner query counts orders for `customer_id = 3` → **0** (no matching orders).

The key difference from earlier subqueries: the inner query mentions `c.customer_id`, which comes from the *outer* query. That reference is what makes it **correlated**.

> **Scalar subquery:** A subquery that returns exactly one value (one column, one row) is called a **scalar subquery**. The `COUNT(*)` subquery above is scalar because `COUNT(*)` always returns a single number — even when the count is zero. If a scalar subquery returns no rows, its value is `NULL`. If it returns more than one row, an error occurs.

### Qualifying Column Names

Because both tables contain a column named `customer_id`, you must qualify the column names to make it clear which table each reference belongs to. Without qualification, SQL resolves column names in the innermost query scope first. In this example, `customer_id = customer_id` would compare the `orders` column to itself rather than correlate it with the outer query:

```sql
-- Correct and recommended: both columns qualified
WHERE o.customer_id = c.customer_id

-- Correct but less explicit: only the outer column qualified
WHERE customer_id = c.customer_id

-- Incorrect logic: compares the orders column to itself
WHERE customer_id = customer_id
```

The `table_name.column_name` syntax is called a **qualified column name** and is used whenever the same column name appears in more than one table. It is covered in more detail in [Joining Tables](17_joining_tables.md).

## EXISTS and NOT EXISTS

`EXISTS` is a subquery operator that returns `TRUE` if the subquery produces at least one row. It is typically used with a correlated subquery, where the inner query references a column from the outer query.

### EXISTS (Semi Join)

Suppose you want to find customers who have placed at least one order. `EXISTS` checks whether a matching row exists in the `orders` table for each customer:

```sql
SELECT c.name
FROM customers AS c
WHERE EXISTS (SELECT 1
              FROM orders AS o
              WHERE o.customer_id = c.customer_id);
```

```text
name |
-----+
Alice|
Bob  |
```

Carol is excluded because she has no orders. The subquery does not need to return meaningful data — `SELECT 1` is conventional. The database only checks whether any row exists; as soon as it finds one match, it stops and returns `TRUE`.

This pattern is called a **semi join**: it returns rows from the outer table where at least one match exists in the inner table, without returning any columns from the inner table. Unlike an inner join, a semi join never duplicates rows — Alice appears once even though she has three orders.

### NOT EXISTS (Anti Join)

`NOT EXISTS` is the opposite — it returns `TRUE` when the subquery produces no rows:

```sql
SELECT c.name
FROM customers AS c
WHERE NOT EXISTS (SELECT 1
                  FROM orders AS o
                  WHERE o.customer_id = c.customer_id);
```

```text
name |
-----+
Carol|
```

Only Carol is returned — the one customer with no orders. This pattern is called an **anti join**: it returns rows from the outer table where no match exists in the inner table.

An anti join can also be written using a `LEFT JOIN` with an `IS NULL` check, as covered in [Joining Tables](17_joining_tables.md):

```sql
SELECT c.name
FROM customers AS c
LEFT JOIN orders AS o ON c.customer_id = o.customer_id
WHERE o.customer_id IS NULL;
```

Both approaches produce the same result. `NOT EXISTS` makes the intent clearer, while the `LEFT JOIN` form may be more familiar to those already comfortable with joins.

### EXISTS vs. IN

Both can test for membership, but they differ in important ways:

| | `IN` | `EXISTS` |
|---|---|---|
| **Common usage** | Non-correlated (runs once, returns a list) | Correlated (re-evaluated per outer row) |
| **Short-circuits** | No — builds the full list first | Yes — stops at the first match |
| **NULL handling** | `NOT IN` returns no rows if the list contains `NULL` | `NOT EXISTS` is not affected by `NULL` values |

> **Note:** Both `IN` and `EXISTS` can be used with correlated or non-correlated subqueries. The table above describes the most common usage pattern, not a hard rule.

> **Tip:** Prefer `NOT EXISTS` over `NOT IN` when the subquery column might contain `NULL` values. `NOT IN` with a `NULL` in the list causes the entire condition to evaluate to `UNKNOWN`, returning no rows — a subtle and common bug.

## Subqueries in FROM

A subquery in the `FROM` clause creates a **derived table** — a temporary result set that the outer query can filter, join, or aggregate further. The derived table must have an alias.

Suppose you want to find customers who have placed more than one order. First aggregate orders per customer in the inner query, then filter in the outer query:

```sql
SELECT customer_id, num_orders
FROM (SELECT customer_id, COUNT(*) AS num_orders
      FROM orders
      GROUP BY customer_id) AS order_counts
WHERE num_orders > 1;
```

```text
customer_id|num_orders|
-----------+----------+
          1|         3|
```

The inner query groups orders by customer and counts them. The outer query then filters for counts greater than one. Only Alice (`customer_id = 1`) qualifies with 3 orders.

> **Note:** A derived table must always have an alias (here, `order_counts`). Without it, the database returns a syntax error.

## Subqueries in HAVING

A subquery can also appear in a `HAVING` clause to filter groups based on a computed value.

Suppose you want to find customers who have placed more orders than Bob (`customer_id = 2`):

```sql
SELECT customer_id, COUNT(*) AS num_orders
FROM orders
GROUP BY customer_id
HAVING COUNT(*) > (SELECT COUNT(*)
                   FROM orders
                   WHERE customer_id = 2);
```

```text
customer_id|num_orders|
-----------+----------+
          1|         3|
```

The subquery returns Bob's order count (`1`). The `HAVING` clause then keeps only groups where the count exceeds that value. Alice's 3 orders qualify; Bob's 1 order does not.

## Subqueries vs. Joins

Subqueries and joins both retrieve data from multiple tables, and the same query can often be written either way. Consider the nested subquery from earlier in this chapter:

```sql
SELECT name
FROM customers
WHERE customer_id IN (SELECT customer_id
                      FROM orders
                      WHERE order_id IN (SELECT order_id
                                         FROM order_items
                                         WHERE product = 'Pen'));
```

```text
name |
-----+
Alice|
Bob  |
```

The same logic can be written with joins, as covered in [Joining Tables](17_joining_tables.md):

```sql
SELECT c.name
FROM customers AS c
INNER JOIN orders AS o ON c.customer_id = o.customer_id
INNER JOIN order_items AS oi ON o.order_id = oi.order_id
WHERE oi.product = 'Pen';
```

```text
name |
-----+
Alice|
Alice|
Bob  |
```

Notice that Alice appears **twice** — she has two orders containing a Pen (101 and 102). The subquery with `IN` returns each customer once, but the inner join produces a row for every matching combination. Use `DISTINCT` to eliminate the duplicates:

```sql
SELECT DISTINCT c.name
FROM customers AS c
INNER JOIN orders AS o ON c.customer_id = o.customer_id
INNER JOIN order_items AS oi ON o.order_id = oi.order_id
WHERE oi.product = 'Pen';
```

As a general guideline:

- **Joins** are preferred when you need columns from multiple tables in the result set.
- **Subqueries** are useful for membership checks, existence checks, and calculating a single value per row.

Performance depends on the execution plan, indexes, data distribution, and the database optimizer. Modern optimizers often produce equivalent execution plans for subqueries and joins. Use `EXPLAIN ANALYZE` to compare performance when it matters.

> **Note:** `EXPLAIN ANALYZE` actually executes the statement. Use `EXPLAIN` alone if you only want to see the query plan without running the query.

---

[← Previous: Joining Tables](17_joining_tables.md) | [Next: Combining Queries →](19_combining_queries.md)
