# Views

A **view** is a saved query with a name. Instead of writing the same `SELECT` statement every time you need certain data, you save it once as a view and then query it just like a regular table.

A view does not store any data on its own. It is a shortcut — every time you query a view, the database runs the saved query and returns the latest results. If the data in the underlying tables changes, the view automatically reflects those changes.

> **Note:** Views are part of standard SQL. The examples and updatability rules in this chapter use PostgreSQL.

## Why Use Views

Views serve several practical purposes:

| Purpose                        | Description                                                                   |
|--------------------------------|-------------------------------------------------------------------------------|
| **Simplify complex queries**   | Write a complicated join or calculation once, then reuse it by name           |
| **Provide a stable interface** | Shield applications from certain underlying schema changes (not all changes)  |
| **Restrict data access**       | Expose only specific rows or columns to certain users (combined with `GRANT` and `REVOKE`) |
| **Reformat data**              | Present data in a different format without changing the underlying tables      |
| **Encapsulate calculations**   | Store computed expressions so they do not need to be rewritten in every query |

## Creating and Querying a View

A view is created with the `CREATE VIEW` statement. The following example joins three tables to list all customers who have ordered any product:

```sql
CREATE VIEW product_customers AS
SELECT c.cust_name, c.cust_contact, oi.prod_id
FROM customers AS c
INNER JOIN orders AS o ON c.cust_id = o.cust_id
INNER JOIN order_items AS oi ON o.order_num = oi.order_num;
```

Once created, a view is queried just like a table — you can filter, sort, join, and aggregate its rows:

```sql
SELECT cust_name, cust_contact
FROM product_customers
WHERE prod_id = 'RGAN01';
```

```text
cust_name    |cust_contact      |
-------------+------------------+
Fun4All      |Denise L. Stephens|
The Toy Store|Kim Howard        |
```

When this query runs, the database expands the view into its underlying query and executes the combined result against the base tables.

> **Tip:** Design views to be reusable. This view returns customers for *all* products — filtering for a specific product is done when querying the view. This avoids creating multiple similar views for different products. Note that the view returns a row for each matching order item, so a customer who orders the same product multiple times appears more than once. Use `SELECT DISTINCT` when querying the view if you need unique customer records.

## Filtering Data

Views can apply a `WHERE` clause to exclude unwanted rows. The following view returns only customers who have an email address:

```sql
CREATE VIEW customer_email_list AS
SELECT cust_id, cust_name, cust_email
FROM customers
WHERE cust_email IS NOT NULL;
```

```sql
SELECT *
FROM customer_email_list;
```

```text
cust_id   |cust_name   |cust_email           |
----------+------------+---------------------+
1000000001|Village Toys|sales@villagetoys.com|
1000000003|Fun4All     |jjones@fun4all.com   |
1000000004|Fun4All     |dstephens@fun4all.com|
```

Any query against `customer_email_list` automatically excludes customers with `NULL` email addresses.

> **Note:** `IS NOT NULL` does not exclude empty strings (`''`). If you also need to exclude those, add `AND cust_email <> ''` to the `WHERE` clause.

## Computed Columns

A [calculated field](14_calculated_fields.md) produces a new column that does not exist in the database — it is computed on the fly from existing columns each time you run the query. When you place a calculated field inside a view, you write the expression once and every query against the view reuses it.

The two examples below show views with different kinds of calculated fields: one that formats strings and one that does arithmetic.

### Reformatting Data

Views are useful for presenting data in a different format. The following view uses string concatenation to combine vendor names with their countries.

```sql
CREATE VIEW vendor_locations AS
SELECT vend_name || ' (' || vend_country || ')' AS vend_title
FROM vendors;
```

```sql
SELECT vend_title
FROM vendor_locations
ORDER BY vend_title;
```

```text
vend_title             |
-----------------------+
Bear Emporium (USA)    |
Bears R Us (USA)       |
Doll House Inc. (USA)  |
Fun and Games (England)|
Furball Inc. (USA)     |
Jouets et ours (France)|
```

The concatenation logic is written once in the view definition. Any query against `vendor_locations` reuses it.

> **Note:** PostgreSQL uses the `||` operator for string concatenation. The `concat()` function is also available and handles `NULL` values differently — `concat()` treats `NULL` as an empty string, while `||` returns `NULL` if any operand is `NULL`.

### Arithmetic Expressions

Views can include arithmetic expressions so they do not need to be repeated in every query. The following view calculates the expanded price for each order item.

```sql
CREATE VIEW order_items_expanded AS
SELECT order_num,
       prod_id,
       quantity,
       item_price,
       quantity * item_price AS expanded_price
FROM order_items;
```

To retrieve the details for a specific order:

```sql
SELECT *
FROM order_items_expanded
WHERE order_num = 20008;
```

The `expanded_price` column is calculated from the current data each time the view is queried.

## Replacing and Dropping Views

To modify a view definition, use `CREATE OR REPLACE VIEW`:

```sql
CREATE OR REPLACE VIEW product_customers AS
SELECT c.cust_name, c.cust_contact, oi.prod_id, c.cust_email
FROM customers AS c
INNER JOIN orders AS o ON c.cust_id = o.cust_id
INNER JOIN order_items AS oi ON o.order_num = oi.order_num;
```

This replaces the existing view without needing to drop it first. The new column `cust_email` is appended at the end — the original columns (`cust_name`, `cust_contact`, `prod_id`) keep their positions. If the view does not exist, it creates a new one.

> **Note:** `CREATE OR REPLACE VIEW` requires existing columns to retain their names, data types, and order. New columns can only be appended to the end of the column list. Existing columns can be renamed using `ALTER VIEW ... RENAME COLUMN`. Other incompatible structural changes require dropping and recreating the view.

To remove a view:

```sql
DROP VIEW product_customers;
```

Use `IF EXISTS` to avoid an error when the view does not exist, and `CASCADE` to also drop any dependent database objects (including other views, recursively):

```sql
DROP VIEW IF EXISTS product_customers CASCADE;
```

## Updatable Views

Most views are read-only — you can `SELECT` from them but not modify their data. However, PostgreSQL allows `INSERT`, `UPDATE`, and `DELETE` on a view if it meets all of these conditions:

- Its `FROM` clause contains exactly one source, which must be a table or another updatable view.
- It does not use `WITH`, `DISTINCT`, `GROUP BY`, `HAVING`, `LIMIT`, or `OFFSET` at the outermost query level (subqueries within the view may still use them).
- It does not use `UNION`, `INTERSECT`, or `EXCEPT` at the outermost query level.
- Its `SELECT` list does not contain aggregate functions (e.g., `COUNT`, `SUM`), window functions, or set-returning functions (e.g., `generate_series`).

When these conditions are met, the database applies changes directly to the underlying table. Columns that are simple references to table columns can be modified, while calculated columns are read-only.

For example, the `order_items_expanded` view defined earlier is automatically updatable:

| Column           | Type                  | Updatable |
|------------------|-----------------------|-----------|
| `order_num`      | Column reference      | Yes       |
| `prod_id`        | Column reference      | Yes       |
| `quantity`       | Column reference      | Yes       |
| `item_price`     | Column reference      | Yes       |
| `expanded_price` | Calculated expression | No        |

Updating `quantity` or `item_price` changes the underlying table and indirectly changes `expanded_price`.

> **Note:** Views that do not meet the conditions above are read-only by default. PostgreSQL allows such views to support data modification through explicitly defined `INSTEAD OF` triggers or rules, but those are beyond the scope of this chapter.

### WITH CHECK OPTION

When inserting or updating rows through a view, the new or modified row might no longer satisfy the view's `WHERE` condition. The `WITH CHECK OPTION` clause prevents this:

```sql
CREATE OR REPLACE VIEW customer_email_list AS
SELECT cust_id, cust_name, cust_email
FROM customers
WHERE cust_email IS NOT NULL
WITH CHECK OPTION;
```

With this clause, any `INSERT` or `UPDATE` that would produce a row not visible through the view is rejected. For example, setting `cust_email` to `NULL` fails because the resulting row would be excluded by the `WHERE cust_email IS NOT NULL` filter.

## Best Practices

- **Name views clearly** — Use descriptive names that indicate what data the view presents (e.g., `customer_email_list` rather than `view1`).
- **Keep views simple** — Deeply nested views (a view built on a view built on a view) can degrade performance and make debugging difficult.
- **Avoid `ORDER BY` in view definitions** — While PostgreSQL allows it, the ordering is not guaranteed when the view is queried by an outer statement. Place `ORDER BY` in the query that uses the view instead.
- **Avoid `SELECT *` in view definitions** — PostgreSQL resolves `*` into the columns available when the view is created. Columns added to the underlying table later are not automatically included. Explicitly listing columns makes the view's interface clear and predictable.
- **Test performance** — A view runs its underlying query each time it is referenced. Complex views with multiple joins or large datasets may be slow. Use `EXPLAIN ANALYZE` to check the execution plan.

## Materialized Views

All the views above run their query every time they are referenced. A **materialized view** takes a different approach — it stores the query result physically on disk, making reads fast. The tradeoff is that the data can become stale, since it reflects the state at the time of the last refresh.

```sql
CREATE MATERIALIZED VIEW product_order_counts AS
SELECT prod_id, COUNT(DISTINCT order_num) AS order_count
FROM order_items
GROUP BY prod_id;
```

This creates a snapshot of the data on disk. To update it with the latest data:

```sql
REFRESH MATERIALIZED VIEW product_order_counts;
```

| Feature                          | View                           | Materialized View             |
|----------------------------------|--------------------------------|-------------------------------|
| **Stores query definition**      | Yes                            | Yes                           |
| **Stores query results**         | No                             | Yes                           |
| **Data freshness**               | Always current at query time   | Only current after `REFRESH`  |
| **Read performance**             | Depends on underlying query    | Often faster                  |
| **Supports indexes directly**    | No                             | Yes                           |
| **Supports direct modification** | If updatable                   | No                            |
| **Requires refresh**             | No                             | Yes                           |

<img src="../pics/view-types.png" alt="segment" width="500">

> **Tip:** Use materialized views for expensive queries whose results do not need to be real-time (e.g., reports, dashboards, aggregations). Use `REFRESH MATERIALIZED VIEW CONCURRENTLY` to update without blocking concurrent reads. This requires that the materialized view is already populated and has a unique index covering all rows:
>
> ```sql
> CREATE UNIQUE INDEX idx_product_order_counts
> ON product_order_counts (prod_id);
>
> REFRESH MATERIALIZED VIEW CONCURRENTLY product_order_counts;
> ```

---

[← Previous: Combining Queries](19_combining_queries.md) | [Next: Stored Routines →](21_stored_procedures.md)
