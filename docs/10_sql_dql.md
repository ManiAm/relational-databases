# SQL Data Query Language (DQL)

**Data Query Language (DQL)** is a commonly used classification of SQL statements that retrieve data. Its primary statement is `SELECT`, which retrieves data from tables, views, or other data sources and returns results as rows and columns.

> **Note:** Some classifications include `SELECT` under DML rather than separating DQL as its own category.

This chapter covers the basics: selecting columns, eliminating duplicates, and limiting results. Later chapters build on these fundamentals:

- [Sorting Retrieved Data](11_sorting_retrieved_data.md) — `ORDER BY`, sort direction, `NULLS FIRST`/`LAST`
- [Filtering Data](12_filtering_data.md) — `WHERE`, comparison operators, `AND`/`OR`/`NOT`, `NULL` handling
- [Wildcard Filtering](13_wildcard_filtering.md) — `LIKE`, `%`, `_`, case sensitivity
- [Creating Calculated Fields](14_calculated_fields.md) — concatenation, aliases, arithmetic
- [Data Manipulation Functions](15_data_manipulation_functions.md) — text, date/time, numeric, and system functions
- [Grouping Data](16_grouping_data.md) — `GROUP BY`, `HAVING`, aggregate filtering
- [Joining Tables](17_joining_tables.md) — combining rows from multiple tables
- [Subqueries](18_subqueries.md) — nested queries, correlated subqueries, scalar subqueries
- [Combining Queries](19_combining_queries.md) — `UNION`, `INTERSECT`, `EXCEPT`

## Sample Database

The examples in this chapter and in the chapters that follow use a small sample database with five tables: `vendors`, `products`, `customers`, `orders`, and `order_items`. See [Appendix B — Sample Database](appendix_b_sample_database.md) for the full table descriptions, ER diagram, sample data, and setup instructions.

## Selecting Columns

### Single column

A `SELECT` statement answers two questions:

- **What** do you want? — one or more columns (or expressions)
- **From where?** — a table, view, or other data source

Here is the simplest example — retrieve every product name from the `products` table:

```sql
SELECT prod_name
FROM products;
```

`SELECT prod_name` says *"give me the product name column"*, and `FROM products` says *"look in the products table"*.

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

The database returns all nine rows because we didn't ask it to filter or sort anything. Later chapters introduce `WHERE` (to filter rows) and `ORDER BY` (to sort them).

### Multiple columns

To retrieve multiple columns, list them after `SELECT`, separated by commas:

```sql
SELECT prod_id, prod_name, prod_price
FROM products;
```

```text
prod_id|prod_name          |prod_price|
-------+-------------------+----------+
BR01   |8 inch teddy bear  |      5.99|
BR02   |12 inch teddy bear |      8.99|
BR03   |18 inch teddy bear |     11.99|
BNBG01 |Fish bean bag toy  |      3.49|
BNBG02 |Bird bean bag toy  |      3.49|
BNBG03 |Rabbit bean bag toy|      3.49|
RGAN01 |Raggedy Ann        |      4.99|
RYL01  |King doll          |      9.49|
RYL02  |Queen doll         |      9.49|
```

### All columns

The asterisk (`*`) wildcard retrieves all columns without listing them individually:

```sql
SELECT *
FROM products;
```

> **Note:** In production queries, prefer listing the columns you need rather than using `SELECT *`. Retrieving unused columns can increase disk I/O, memory use, and network traffic. `SELECT *` is still useful when exploring an unfamiliar table, or when every column is needed.

### Distinct rows

Suppose you want a list of all vendor IDs that appear in the `products` table:

```sql
SELECT vend_id
FROM products;
```

```text
vend_id|
-------+
BRS01  |
BRS01  |
BRS01  |
DLL01  |
DLL01  |
DLL01  |
DLL01  |
FNG01  |
FNG01  |
```

The result has nine rows, but many vendor IDs repeat — because several products can come from the same vendor. If you only want to see each vendor once, add the `DISTINCT` keyword:

```sql
SELECT DISTINCT vend_id
FROM products;
```

Now the duplicates are gone and we get just three rows — one per vendor:

```text
vend_id|
-------+
BRS01  |
DLL01  |
FNG01  |
```

`DISTINCT` looks at the **entire row** you are selecting, not just the first column. Two rows are considered duplicates only when *all* their selected values match (including `NULL` — multiple `NULL`s in the same column count as duplicates too).

To see this in action, try selecting two columns with `DISTINCT`:

```sql
SELECT DISTINCT vend_id, prod_price
FROM products;
```

This time we get six rows instead of three, because vendor `BRS01` sells products at three different prices and vendor `DLL01` at two. Each unique *combination* of vendor and price is kept:

```text
vend_id|prod_price|
-------+----------+
BRS01  |      5.99|
BRS01  |      8.99|
BRS01  |     11.99|
DLL01  |      3.49|
DLL01  |      4.99|
FNG01  |      9.49|
```

### Limiting results

So far, every query has returned *all* rows. What if you only want the first few? Add `LIMIT` to cap the number of rows returned.

The examples below also use `ORDER BY prod_id` so the rows come back in a predictable order. (Without `ORDER BY`, the database picks whatever order it likes — so `LIMIT` might return different rows each time. Sorting is covered in the next chapter.)

Get the first five products (sorted by ID):

```sql
SELECT prod_name
FROM products
ORDER BY prod_id
LIMIT 5;
```

```text
prod_name          |
-------------------+
Fish bean bag toy  |
Bird bean bag toy  |
Rabbit bean bag toy|
8 inch teddy bear  |
12 inch teddy bear |
```

We got five rows and the rest were left out. Now, what if you want the *next* batch — rows 6 through 9? Use `OFFSET` to skip over the first five:

```sql
SELECT prod_name
FROM products
ORDER BY prod_id
LIMIT 5 OFFSET 5;
```

```text
prod_name         |
------------------+
18 inch teddy bear|
Raggedy Ann       |
King doll         |
Queen doll        |
```

Only four rows came back because there are only nine products total — after skipping five, only four remain. Think of `OFFSET` as saying *"skip this many rows before you start giving me results."*

- `OFFSET 0` — skip nothing (the default)
- `OFFSET 1` — skip the first row
- `LIMIT 1 OFFSET 1` — give me exactly the second row

> **Note:** `LIMIT` is not part of the SQL standard. The standard syntax is `FETCH FIRST n ROWS ONLY` (introduced in SQL:2008). PostgreSQL supports both. MySQL and SQLite use `LIMIT` only. MariaDB supports both since version 10.6. SQL Server uses `TOP` or `OFFSET ... FETCH NEXT` (which requires `ORDER BY`).

## SELECT Without a Table

`SELECT` does not always need a `FROM` clause. You can use it on its own to evaluate expressions, test functions, or do quick calculations:

```sql
SELECT 10 + 20;
```

```text
?column?|
--------+
      30|
```

This is handy when you want to see how an expression behaves before putting it into a larger query. See [Testing Expressions](14_calculated_fields.md#testing-expressions) for more examples.

> **Note:** Oracle (prior to version 23) requires a `FROM` clause in every `SELECT`. The conventional workaround is `SELECT 10 + 20 FROM dual;`, where `dual` is a built-in one-row table. Oracle 23+ allows `SELECT` without `FROM`.

---

[← Previous: SQL DML](09_sql_dml.md) | [Next: Sorting Retrieved Data →](11_sorting_retrieved_data.md)
