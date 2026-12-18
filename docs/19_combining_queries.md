# Combining Queries

In [Subqueries](18_subqueries.md), you saw how to nest one query inside another. SQL also lets you **combine** multiple `SELECT` statements into a single result set using **set operators**. Each `SELECT` produces a logical result set, and the set operator determines how these results are combined. The actual execution strategy is determined by the query optimizer.

This is useful in two common scenarios:

- Returning similarly structured data from different tables in a single result set.
- Combining multiple filters against the same table when a single `WHERE` clause would be complex or hard to read.

## Set Operators

SQL provides three fundamental set operators for combining query results: `UNION`, `INTERSECT`, and `EXCEPT`.

<img src="../pics/operator.png" alt="Venn diagrams showing UNION, INTERSECT, and EXCEPT" width="300">

Each supports an `ALL` variant that changes how duplicate rows are handled.

| Operator        | Description                                                        |
|-----------------|--------------------------------------------------------------------|
| `UNION`         | Combines both results, removing duplicates                         |
| `UNION ALL`     | Combines both results, preserving duplicates                       |
| `INTERSECT`     | Returns distinct rows common to both results                       |
| `INTERSECT ALL` | Returns common rows, preserving shared occurrences                 |
| `EXCEPT`        | Returns distinct rows in the first result but not the second       |
| `EXCEPT ALL`    | Subtracts occurrences in the second result from the first          |

All set operators follow the same rules:

- Each `SELECT` must return the same number of columns.
- Corresponding columns must have compatible data types (the DBMS may implicitly convert between similar types, such as different numeric or date types).
- Column names in the result come from the **first** `SELECT` statement.

> **Note:** Oracle traditionally uses `MINUS` instead of `EXCEPT`. Oracle Database 21c and later also support `EXCEPT` as a synonym.

> **Note:** Without an explicit `ORDER BY` clause, set operators do not guarantee any particular row ordering in the result.

The following examples use a `customers` table with columns `cust_name`, `cust_contact`, `cust_email`, and `cust_state`.

## UNION

`UNION` combines the results of two or more `SELECT` statements into a single result set, removing duplicate rows.

**First query** — customers in Illinois, Indiana, or Michigan:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI');
```

```text
cust_name    |cust_contact|cust_email           |
-------------+------------+---------------------+
Village Toys |John Smith  |sales@villagetoys.com|
Fun4All      |Jim Jones   |jjones@fun4all.com   |
The Toy Store|Kim Howard  |                     |
```

**Second query** — all customers named Fun4All:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All';
```

```text
cust_name|cust_contact      |cust_email           |
---------+------------------+---------------------+
Fun4All  |Jim Jones         |jjones@fun4all.com   |
Fun4All  |Denise L. Stephens|dstephens@fun4all.com|
```

**Combined with `UNION`:**

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI')
UNION
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All';
```

```text
cust_name    |cust_contact      |cust_email           |
-------------+------------------+---------------------+
Village Toys |John Smith        |sales@villagetoys.com|
Fun4All      |Jim Jones         |jjones@fun4all.com   |
The Toy Store|Kim Howard        |                     |
Fun4All      |Denise L. Stephens|dstephens@fun4all.com|
```

The row `Fun4All | Jim Jones | jjones@fun4all.com` appears in both individual results, but `UNION` includes it only once.

## UNION ALL

`UNION ALL` works the same way as `UNION`, but it keeps all rows — including duplicates:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI')
UNION ALL
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All';
```

```text
cust_name    |cust_contact      |cust_email           |
-------------+------------------+---------------------+
Village Toys |John Smith        |sales@villagetoys.com|
Fun4All      |Jim Jones         |jjones@fun4all.com   |
The Toy Store|Kim Howard        |                     |
Fun4All      |Jim Jones         |jjones@fun4all.com   |
Fun4All      |Denise L. Stephens|dstephens@fun4all.com|
```

This time the `Fun4All | Jim Jones` row appears **twice** — once from each query. Use `UNION ALL` when you need every occurrence, including duplicates.

## INTERSECT

`INTERSECT` returns only rows that appear in **both** result sets:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI')
INTERSECT
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All';
```

```text
cust_name|cust_contact|cust_email        |
---------+------------+------------------+
Fun4All  |Jim Jones   |jjones@fun4all.com|
```

Only the `Fun4All | Jim Jones` row satisfies both conditions — the customer is in one of the listed states **and** is named Fun4All.

## EXCEPT

`EXCEPT` returns rows from the first query that do **not** appear in the second:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI')
EXCEPT
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All';
```

```text
cust_name    |cust_contact|cust_email           |
-------------+------------+---------------------+
Village Toys |John Smith  |sales@villagetoys.com|
The Toy Store|Kim Howard  |                     |
```

The two customers in the listed states who are *not* named Fun4All are returned.

## UNION vs. Multiple WHERE Conditions

When combining queries against the **same** table, a `UNION` can sometimes be rewritten as a single query with multiple `WHERE` conditions:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL', 'IN', 'MI')
   OR cust_name = 'Fun4All';
```

```text
cust_name    |cust_contact      |cust_email           |
-------------+------------------+---------------------+
Village Toys |John Smith        |sales@villagetoys.com|
Fun4All      |Jim Jones         |jjones@fun4all.com   |
Fun4All      |Denise L. Stephens|dstephens@fun4all.com|
The Toy Store|Kim Howard        |                     |
```

Both approaches return the same rows in this example. However, they are not always equivalent — `UNION` removes duplicate result rows (like an implicit `DISTINCT`), whereas a single `SELECT` with `OR` does not. If duplicate elimination is needed with the single-query form, add `DISTINCT`.

A single query with `OR` is often simpler and may be more efficient because it can avoid separate query operations and duplicate elimination. However, performance depends on available indexes, data distribution, and the execution plan. Use `EXPLAIN ANALYZE` to compare the two approaches when it matters.

> **Tip:** Use `UNION` when combining results from **different tables** or when the `WHERE` logic becomes difficult to express in a single query. For simple conditions on the **same table**, a single `SELECT` with `OR` is usually clearer.

> **Note:** `UNION ALL` can produce results that a single `WHERE` clause cannot — specifically, when you need duplicate rows from overlapping conditions.

## Column Names in Combined Results

When the `SELECT` statements in a set operation use different column names, the result uses the column names from the **first** `SELECT`.

For example, if the first statement contains `SELECT prod_name` and the second uses `SELECT productname`, the combined result column is named `prod_name`. You can use an alias in the first `SELECT` to set a custom name:

```sql
SELECT prod_name AS product
FROM ...
UNION
SELECT productname
FROM ...
```

## Sorting Combined Results

To sort the entire combined result set, place an `ORDER BY` clause after the final component query:

```sql
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_state IN ('IL','IN','MI')
UNION
SELECT cust_name, cust_contact, cust_email
FROM customers
WHERE cust_name = 'Fun4All'
ORDER BY cust_name, cust_contact;
```

```text
cust_name    |cust_contact      |cust_email           |
-------------+------------------+---------------------+
Fun4All      |Denise L. Stephens|dstephens@fun4all.com|
Fun4All      |Jim Jones         |jjones@fun4all.com   |
The Toy Store|Kim Howard        |                     |
Village Toys |John Smith        |sales@villagetoys.com|
```

The `ORDER BY` clause must reference output column names, aliases, or ordinal column positions from the first `SELECT`. For example, `ORDER BY 1, 2` sorts by the first and second columns.

Individual component queries can also contain their own `ORDER BY` clauses when enclosed in parentheses, commonly in combination with `LIMIT`:

```sql
(SELECT cust_name FROM customers WHERE cust_state = 'IL' ORDER BY cust_name LIMIT 2)
UNION ALL
(SELECT cust_name FROM customers WHERE cust_state = 'MI' ORDER BY cust_name LIMIT 2)
ORDER BY cust_name;
```

> **Note:** Sorting an individual component query does not guarantee the ordering of the combined result. Use the outer `ORDER BY` for that.

## Operator Precedence

When a query uses multiple set operators, `INTERSECT` has higher precedence than `UNION` and `EXCEPT`. `UNION` and `EXCEPT` have equal precedence and associate from left to right:

```sql
query1 UNION query2 INTERSECT query3
```

is evaluated as:

```sql
query1 UNION (query2 INTERSECT query3)
```

Use parentheses to explicitly control grouping when mixing set operators, especially since precedence rules may differ across database systems.

---

[← Previous: Subqueries](18_subqueries.md) | [Next: Using Views →](20_views.md)
