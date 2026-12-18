# Grouping Data

So far, aggregate functions like `COUNT()` and `AVG()` have operated on all rows in a table (or rows filtered by `WHERE`). Grouping lets you divide rows into sets and perform aggregate calculations on each set separately.

## The GROUP BY Clause

Groups are created using the `GROUP BY` clause. To see why it is useful, consider counting products.

Without `GROUP BY`, `COUNT(*)` counts all rows in the table and returns a single number:

```sql
SELECT COUNT(*) AS num_prods
FROM products;
```

```text
num_prods|
---------+
        9|
```

That tells us there are 9 products in total, but not how many each vendor supplies. Adding `GROUP BY vend_id` divides the rows into groups — one per vendor — and runs `COUNT(*)` on each group separately:

```sql
SELECT vend_id, COUNT(*) AS num_prods
FROM products
GROUP BY vend_id;
```

```text
vend_id|num_prods|
-------+---------+
BRS01  |        3|
DLL01  |        4|
FNG01  |        2|
```

Now we can see that BRS01 supplies 3 products, DLL01 supplies 4, and FNG01 supplies 2.

### Rules for GROUP BY

- Every column referenced in `SELECT` outside an aggregate function must generally appear in the `GROUP BY` clause or be functionally dependent on the grouping columns. PostgreSQL recognizes this dependency when the table's primary key is included in `GROUP BY`.

- `GROUP BY` must appear after `WHERE` and before `ORDER BY`.

- If a grouping column contains `NULL` values, all `NULL` rows are grouped together as a single group.

## Grouping by Multiple Columns

`GROUP BY` can include more than one column. The database creates a group for each unique combination of values across all specified columns:

```sql
SELECT vend_id, prod_price, COUNT(*) AS num_prods
FROM products
GROUP BY vend_id, prod_price
ORDER BY vend_id, prod_price;
```

```text
vend_id|prod_price|num_prods|
-------+----------+---------+
BRS01  |      5.99|        1|
BRS01  |      8.99|        1|
BRS01  |     11.99|        1|
DLL01  |      3.49|        3|
DLL01  |      4.99|        1|
FNG01  |      9.49|        2|
```

Vendor DLL01 has two price groups: three products at 3.49 and one at 4.99. Vendor BRS01 has three products each at a different price, so each forms its own group.

## Filtering Groups with HAVING

Sometimes you only want groups that meet a certain condition — for example, only vendors with more than two products, or only customers with at least two orders. To filter groups after grouping, use `HAVING`.

The following query counts orders per customer:

```sql
SELECT cust_id, COUNT(*) AS num_orders
FROM orders
GROUP BY cust_id;
```

```text
cust_id   |num_orders|
----------+----------+
1000000001|         2|
1000000003|         1|
1000000004|         1|
1000000005|         1|
```

To keep only customers with at least two orders, add `HAVING`:

```sql
SELECT cust_id, COUNT(*) AS num_orders
FROM orders
GROUP BY cust_id
HAVING COUNT(*) >= 2;
```

```text
cust_id   |num_orders|
----------+----------+
1000000001|         2|
```

The three customers with only one order are filtered out by `HAVING`.

> **Note:** `HAVING` and `WHERE` both filter data, but they work at different levels:
>
> |             | `WHERE`         | `HAVING` |
> |-------------|-----------------|----------|
> | **Filters** | Individual rows | Groups |
> | **When**    | Before grouping | After grouping |
> | **Can use aggregate functions** | No | Yes |
>
> `HAVING` supports the same comparison and logical operators as `WHERE` (`=`, `<>`, `>=`, `BETWEEN`, etc.).

## Using WHERE and HAVING Together

`WHERE` and `HAVING` can be used in the same query. `WHERE` filters rows before they are grouped, and `HAVING` filters the resulting groups.

The following query finds vendors who have two or more products priced at $4 or above:

```sql
SELECT vend_id, COUNT(*) AS num_prods
FROM products
WHERE prod_price >= 4
GROUP BY vend_id
HAVING COUNT(*) >= 2;
```

```text
vend_id|num_prods|
-------+---------+
BRS01  |        3|
FNG01  |        2|
```

Here is what happens step by step:

1. `WHERE prod_price >= 4` removes the three bean bag toys (priced at 3.49) before grouping.
2. `GROUP BY vend_id` groups the remaining six products by vendor.
3. `HAVING COUNT(*) >= 2` keeps only vendors with two or more products in that filtered set.

Vendor DLL01 had four products originally, but only one (Raggedy Ann at 4.99) survives the `WHERE` filter, so it does not meet the `HAVING` threshold.

## Grouping and Sorting

The order of grouped output is not guaranteed. Even if the results appear sorted by the `GROUP BY` column, this is not required by the SQL standard. Always add an `ORDER BY` clause when you need a specific sort order.

Without `ORDER BY`:

```sql
SELECT order_num, COUNT(*) AS num_line_items
FROM order_items
GROUP BY order_num
HAVING COUNT(*) >= 3;
```

```text
order_num|num_line_items|
---------+--------------+
    20006|             3|
    20007|             5|
    20008|             5|
    20009|             3|
```

With `ORDER BY`:

```sql
SELECT order_num, COUNT(*) AS num_line_items
FROM order_items
GROUP BY order_num
HAVING COUNT(*) >= 3
ORDER BY num_line_items, order_num;
```

```text
order_num|num_line_items|
---------+--------------+
    20006|             3|
    20009|             3|
    20007|             5|
    20008|             5|
```

The second query sorts by line item count first, then by order number within each count — giving a predictable, meaningful order.

> **Note:** `COUNT(*)` here counts order line items (rows in `order_items`), not the total quantity of products purchased. For example, an order with three line items of quantities 10, 20, and 30 would have `COUNT(*)` = 3 but `SUM(quantity)` = 60.

## SELECT Statement Clause Order

Now that all major clauses have been introduced, here is the order they must appear in a `SELECT` statement:

```sql
SELECT   ...    -- 1. what columns to return
FROM     ...    -- 2. which table(s)
WHERE    ...    -- 3. filter individual rows
GROUP BY ...    -- 4. group the remaining rows
HAVING   ...    -- 5. filter groups
ORDER BY ...    -- 6. sort the final result
```

Only `SELECT` is required. The others are optional, but when present they must appear in this order. Placing them out of order produces a syntax error.

### How the Database Reads Your Query

You *write* `SELECT` first, but the database does not *process* it first. Internally, the database reads the clauses in a different order:

| Step | Clause     | What the database does |
|------|------------|------------------------|
| 1    | `FROM`     | Picks the table(s) to read from |
| 2    | `WHERE`    | Removes rows that don't match |
| 3    | `GROUP BY` | Groups the remaining rows |
| 4    | `HAVING`   | Removes groups that don't match |
| 5    | `SELECT`   | Calculates the columns and aliases you asked for |
| 6    | `ORDER BY` | Sorts the final result |

This is why a column alias (like `AS num_prods`) works in `ORDER BY` but not in `WHERE` — the database hasn't processed `SELECT` yet when it evaluates `WHERE`.

> **Note:** This is the *logical* processing order — how the database interprets the query. The actual execution may differ due to query optimization.

---

[← Previous: Data Manipulation Functions](15_data_manipulation_functions.md) | [Next: Joining Tables →](17_joining_tables.md)
