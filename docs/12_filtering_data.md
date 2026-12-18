# Filtering Data

Most queries need only a subset of the rows in a table. The `WHERE` clause lets you specify conditions that each row must satisfy to be included in the result.

> **Note:** Unless an `ORDER BY` clause is specified, the order of rows in the example results is not guaranteed.

## The WHERE Clause

Add a `WHERE` clause after the `FROM` clause to filter rows:

```sql
SELECT prod_name, prod_price
FROM products
WHERE prod_price = 3.49;
```

```text
prod_name          |prod_price|
-------------------+----------+
Fish bean bag toy  |      3.49|
Bird bean bag toy  |      3.49|
Rabbit bean bag toy|      3.49|
```

Only the three products priced at 3.49 are returned. The remaining rows are excluded before the result is sent to the client.

> **Note:** `WHERE` appears after `FROM` and before `ORDER BY`. For example:
>
> ```sql
> SELECT prod_name, prod_price
> FROM products
> WHERE prod_price = 3.49
> ORDER BY prod_name;
> ```

### SQL Versus Application Filtering

Data can also be filtered at the application level — the query retrieves all rows, and the client code loops through them to extract the ones it needs. This practice is strongly discouraged for several reasons:

- **Performance** — databases are optimized to filter rows quickly and efficiently. Making the application do the database's job dramatically impacts performance and prevents the application from scaling properly.
- **Network overhead** — unfiltered queries force the server to send unneeded rows across the network, wasting bandwidth.

As a general rule, perform filtering at the database level whenever possible. This reduces network traffic, application memory usage, and processing overhead while allowing the database to take advantage of indexes and query optimization.

## Comparison Operators and Predicates

**Comparison operators:**

| Operator | Description              | Standard SQL |
|----------|--------------------------|:------------:|
| `=`      | Equal to                 | Yes          |
| `<>`     | Not equal to             | Yes          |
| `!=`     | Not equal to             | No           |
| `<`      | Less than                | Yes          |
| `<=`     | Less than or equal to    | Yes          |
| `>`      | Greater than             | Yes          |
| `>=`     | Greater than or equal to | Yes          |
| `!<`     | Not less than            | No           |
| `!>`     | Not greater than         | No           |

> **Note:** `!=` is a widely supported alternative to the standard SQL operator `<>`. The nonstandard operators `!<` and `!>` are supported by some databases, including SQL Server and Sybase. For portable SQL, use `>=` and `<=` instead.

**Predicates:**

| Predicate    | Description                | Standard SQL |
|--------------|----------------------------|:------------:|
| `BETWEEN`    | Within an inclusive range   | Yes          |
| `IS NULL`    | Tests for a NULL value     | Yes          |
| `IS NOT NULL`| Tests for a non-NULL value | Yes          |

### Examples

**Not equal to (`<>`)**

```sql
SELECT vend_id, prod_name
FROM products
WHERE vend_id <> 'DLL01';
```

```text
vend_id|prod_name         |
-------+------------------+
BRS01  |8 inch teddy bear |
BRS01  |12 inch teddy bear|
BRS01  |18 inch teddy bear|
FNG01  |King doll         |
FNG01  |Queen doll        |
```

**Between (`BETWEEN`)**

`BETWEEN` matches values within a range, **inclusive** of both endpoints:

```sql
SELECT prod_name, prod_price
FROM products
WHERE prod_price BETWEEN 5 AND 10;
```

```text
prod_name         |prod_price|
------------------+----------+
8 inch teddy bear |      5.99|
12 inch teddy bear|      8.99|
King doll         |      9.49|
Queen doll        |      9.49|
```

### When to Use Quotes

String literals are enclosed in single quotes, while numeric literals are written without quotes. Although some databases support implicit type conversion, using the appropriate literal type is recommended:

```sql
WHERE vend_id = 'DLL01'    -- string literal: quotes required
WHERE prod_price = 3.49    -- numeric literal: no quotes
```

See [Literal](06_sql.md#literal) for a detailed overview of quoting rules in SQL.

## Checking for NULL Values

A `NULL` represents a missing or unknown value. SQL uses three-valued logic: `TRUE`, `FALSE`, and `UNKNOWN`. Ordinary comparisons involving `NULL`, including `NULL = NULL`, evaluate to `UNKNOWN` rather than `TRUE` or `FALSE`:

| Expression       | Result    |
|------------------|-----------|
| `5 = 5`          | `TRUE`    |
| `5 = 10`         | `FALSE`   |
| `5 = NULL`       | `UNKNOWN` |
| `NULL = NULL`    | `UNKNOWN` |
| `NULL <> NULL`   | `UNKNOWN` |
| `NULL IS NULL`   | `TRUE`    |
| `NULL IS NOT NULL`| `FALSE`  |

Because the `WHERE` clause retains only rows whose condition evaluates to `TRUE`, use `IS NULL` to find NULL values and `IS NOT NULL` to find non-NULL values:

```sql
SELECT prod_name
FROM products
WHERE prod_price IS NULL;
```

```text
prod_name|
---------+
(0 rows)
```

No products in the sample data have a NULL price, so the result is empty. If a row did have a NULL price, `WHERE prod_price = NULL` would evaluate to `UNKNOWN` and the row would be excluded — only `IS NULL` works.

## Combining Conditions with AND and OR

Use `AND` and `OR` to combine multiple conditions in a single `WHERE` clause.

**AND** requires all conditions to be true:

```sql
SELECT prod_id, prod_price, prod_name
FROM products
WHERE vend_id = 'DLL01' AND prod_price <= 4;
```

```text
prod_id|prod_price|prod_name          |
-------+----------+-------------------+
BNBG01 |      3.49|Fish bean bag toy  |
BNBG02 |      3.49|Bird bean bag toy  |
BNBG03 |      3.49|Rabbit bean bag toy|
```

**OR** requires at least one condition to be true:

```sql
SELECT prod_id, prod_price, prod_name
FROM products
WHERE vend_id = 'DLL01' OR vend_id = 'BRS01';
```

```text
prod_id|prod_price|prod_name          |
-------+----------+-------------------+
BR01   |      5.99|8 inch teddy bear  |
BR02   |      8.99|12 inch teddy bear |
BR03   |     11.99|18 inch teddy bear |
BNBG01 |      3.49|Fish bean bag toy  |
BNBG02 |      3.49|Bird bean bag toy  |
BNBG03 |      3.49|Rabbit bean bag toy|
RGAN01 |      4.99|Raggedy Ann        |
```

### Operator Precedence

In SQL, `AND` has higher precedence than `OR`, meaning that `AND` conditions are grouped before `OR` conditions unless parentheses specify otherwise:

| Precedence | Operator |
|------------|----------|
| Highest    | `NOT`    |
| ↓          | `AND`    |
| Lowest     | `OR`     |

This can produce unexpected results when `AND` and `OR` are used without parentheses.

Consider this query, intended to find products from DLL01 or BRS01 that cost $10 or more:

```sql
SELECT prod_name, prod_price
FROM products
WHERE vend_id = 'DLL01' OR vend_id = 'BRS01' AND prod_price >= 10;
```

```text
prod_name          |prod_price|
-------------------+----------+
18 inch teddy bear |     11.99|
Fish bean bag toy  |      3.49|
Bird bean bag toy  |      3.49|
Rabbit bean bag toy|      3.49|
Raggedy Ann        |      4.99|
```

This is not what we wanted. Because `AND` has higher precedence, the database groups the condition as: products from BRS01 priced at $10 or more, **or** any product from DLL01 regardless of price. The DLL01 products under $10 slip through.

Use parentheses to group conditions explicitly:

```sql
SELECT prod_name, prod_price
FROM products
WHERE (vend_id = 'DLL01' OR vend_id = 'BRS01') AND prod_price >= 10;
```

```text
prod_name         |prod_price|
------------------+----------+
18 inch teddy bear|     11.99|
```

Now only products from either vendor **and** priced at $10 or more are returned.

> **Tip:** Whenever you mix `AND` and `OR`, use parentheses to make the intended grouping explicit. This avoids precedence surprises and makes the query easier to read.

## The IN Operator

The `IN` operator tests whether a value matches any value in a list:

```sql
SELECT prod_name, prod_price
FROM products
WHERE vend_id IN ('DLL01', 'BRS01')
ORDER BY prod_name;
```

```text
prod_name          |prod_price|
-------------------+----------+
12 inch teddy bear |      8.99|
18 inch teddy bear |     11.99|
8 inch teddy bear  |      5.99|
Bird bean bag toy  |      3.49|
Fish bean bag toy  |      3.49|
Rabbit bean bag toy|      3.49|
Raggedy Ann        |      4.99|
```

This is equivalent to `WHERE vend_id = 'DLL01' OR vend_id = 'BRS01'`, but `IN` has several advantages:

- The syntax is cleaner and easier to read, especially with long lists.
- `IN` avoids the need to group multiple equality comparisons connected by `OR`, making complex conditions easier to read.
- Modern database optimizers may generate equivalent execution plans for `IN` and a chain of `OR` conditions. Performance depends on the database engine, indexes, list size, and execution plan.
- `IN` can contain a subquery, enabling dynamic filter lists built from other tables. See [Subqueries](18_subqueries.md) for details.

## The NOT Operator

`NOT` negates the condition that follows it:

```sql
SELECT prod_name
FROM products
WHERE NOT vend_id = 'DLL01'
ORDER BY prod_name;
```

```text
prod_name         |
------------------+
12 inch teddy bear|
18 inch teddy bear|
8 inch teddy bear |
King doll         |
Queen doll        |
```

This returns every product **except** those from vendor DLL01 (assuming `vend_id` contains no NULL values), producing the same result as `WHERE vend_id <> 'DLL01'`.

For simple conditions like this, `<>` is more concise. `NOT` becomes more useful with complex conditions — for example, `NOT IN` to exclude a list of values:

```sql
SELECT prod_name
FROM products
WHERE vend_id NOT IN ('DLL01', 'BRS01')
ORDER BY prod_name;
```

```text
prod_name|
---------+
King doll|
Queen doll|
```

> **Note:** `NOT`, `<>`, and `NOT IN` do not automatically include rows containing `NULL` values. Additionally, if a `NOT IN` list or subquery contains `NULL`, non-matching values evaluate to `UNKNOWN` rather than `TRUE`, which can cause the query to return no rows. This is particularly important when using `NOT IN` with subqueries.

---

[← Previous: Sorting Retrieved Data](11_sorting_retrieved_data.md) | [Next: Wildcard Filtering →](13_wildcard_filtering.md)
