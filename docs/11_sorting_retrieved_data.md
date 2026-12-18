# Sorting Retrieved Data

By default, rows returned by a `SELECT` statement are not guaranteed to appear in any particular order. The database may return them in the order they were inserted, but updates, deletions, and internal storage reorganization can change that at any time. To get predictable results, you must explicitly specify a sort order.

## The ORDER BY Clause

The `ORDER BY` clause tells the database how to sort the rows in the result set. It takes one or more column names (or expressions) to sort by.

Consider the following query without an `ORDER BY` clause:

```sql
SELECT prod_name
FROM products;
```

```text
prod_name          |
-------------------+
8 inch teddy bear  |
12 inch teddy bear |
18 inch teddy bear |
Fish bean bag toy  |
Bird bean bag toy  |
Rabbit bean bag toy|
Raggedy Ann        |
King doll          |
Queen doll         |
```

The rows appear in no particular order. Adding `ORDER BY` sorts the result:

```sql
SELECT prod_name
FROM products
ORDER BY prod_name;
```

```text
prod_name          |
-------------------+
12 inch teddy bear |
18 inch teddy bear |
8 inch teddy bear  |
Bird bean bag toy  |
Fish bean bag toy  |
King doll          |
Queen doll         |
Rabbit bean bag toy|
Raggedy Ann        |
```

> **Note:** `ORDER BY` appears after `WHERE`, `GROUP BY`, and `HAVING` (if present), but before row-limiting clauses such as `LIMIT`, `OFFSET`, and `FETCH`. For example:
>
> ```sql
> SELECT prod_name
> FROM products
> ORDER BY prod_name
> LIMIT 5;
> ```

> **Tip:** In a regular `SELECT` query, you can sort by columns that are not in the `SELECT` list. For example, `SELECT prod_name FROM products ORDER BY prod_price;` is valid. Additional restrictions may apply when using `DISTINCT` or set operations such as `UNION`.

## Sort Direction

`ORDER BY` sorts in **ascending** order (`ASC`) by default. To sort in **descending** order, add the `DESC` keyword after the column name:

```sql
SELECT prod_name
FROM products
ORDER BY prod_name DESC;
```

```text
prod_name          |
-------------------+
Raggedy Ann        |
Rabbit bean bag toy|
Queen doll         |
King doll          |
Fish bean bag toy  |
Bird bean bag toy  |
8 inch teddy bear  |
18 inch teddy bear |
12 inch teddy bear |
```

`ASC` can be specified explicitly, but it is rarely needed since it is the default.

## Sorting by Multiple Columns

To sort by more than one column, list the column names separated by commas. The database sorts by the first column, then uses the second column to break ties, and so on.

```sql
SELECT prod_id, prod_price, prod_name
FROM products
ORDER BY prod_price, prod_name;
```

```text
prod_id|prod_price|prod_name          |
-------+----------+-------------------+
BNBG02 |      3.49|Bird bean bag toy  |
BNBG01 |      3.49|Fish bean bag toy  |
BNBG03 |      3.49|Rabbit bean bag toy|
RGAN01 |      4.99|Raggedy Ann        |
BR01   |      5.99|8 inch teddy bear  |
BR02   |      8.99|12 inch teddy bear |
RYL01  |      9.49|King doll          |
RYL02  |      9.49|Queen doll         |
BR03   |     11.99|18 inch teddy bear |
```

Rows with the same `prod_price` (such as 3.49 and 9.49) are sorted alphabetically by `prod_name`. If every `prod_price` value were unique, the second sort column would have no visible effect.

If multiple rows have identical values across all specified sort columns, their relative order is not guaranteed. To ensure a fully deterministic order, include a unique column (such as the primary key) as the final sort column:

```sql
SELECT prod_id, prod_price, prod_name
FROM products
ORDER BY prod_price, prod_name, prod_id;
```

This is particularly important when paginating results with [`LIMIT` and `OFFSET`](10_sql_dql.md#limiting-results).

### DESC Applies Per Column

The `DESC` keyword applies only to the column immediately before it. Each column in the `ORDER BY` list has its own sort direction:

```sql
SELECT prod_id, prod_price, prod_name
FROM products
ORDER BY prod_price DESC, prod_name;
```

```text
prod_id|prod_price|prod_name          |
-------+----------+-------------------+
BR03   |     11.99|18 inch teddy bear |
RYL01  |      9.49|King doll          |
RYL02  |      9.49|Queen doll         |
BR02   |      8.99|12 inch teddy bear |
BR01   |      5.99|8 inch teddy bear  |
RGAN01 |      4.99|Raggedy Ann        |
BNBG02 |      3.49|Bird bean bag toy  |
BNBG01 |      3.49|Fish bean bag toy  |
BNBG03 |      3.49|Rabbit bean bag toy|
```

Here `prod_price` is sorted in descending order (highest first), while `prod_name` is still sorted in ascending order within each price group.

To sort both columns in descending order, `DESC` must appear after each one:

```sql
ORDER BY prod_price DESC, prod_name DESC;
```

## Case Sensitivity and Sort Order

When sorting text, the database uses a **collation** — a set of rules that determines how strings are compared and ordered, including the treatment of uppercase letters, lowercase letters, accented characters, and language-specific characters.

A collation can be case-sensitive or case-insensitive. The default behavior depends on the database system and its configuration.

A widely supported way to sort text without distinguishing between uppercase and lowercase letters is to use the `LOWER()` function:

```sql
SELECT prod_name
FROM products
ORDER BY LOWER(prod_name);
```

This converts the values to lowercase for sorting purposes without modifying the stored data or the values returned by `SELECT`.

Alternatively, databases support specifying a collation explicitly using `COLLATE`. The available collations and their names vary by database system.

## Sorting NULL Values

The default position of `NULL` values when sorting varies by database system. PostgreSQL treats `NULL` values as greater than non-NULL values for default sorting purposes:

- `ASC` — NULL values appear last.
- `DESC` — NULL values appear first.

PostgreSQL allows you to explicitly control their position using `NULLS FIRST` or `NULLS LAST`:

```sql
SELECT prod_name, prod_price
FROM products
ORDER BY prod_price DESC NULLS LAST;
```

This sorts products from highest to lowest price while placing products with NULL prices at the end of the result set.

> **Note:** Not all database systems support the `NULLS FIRST` and `NULLS LAST` syntax.

---

[← Previous: SQL DQL](10_sql_dql.md) | [Next: Filtering Data →](12_filtering_data.md)
