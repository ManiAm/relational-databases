# Data Manipulation Functions

SQL provides built-in functions that transform and manipulate data. A function takes one or more inputs, performs an operation, and returns a result. For example, `UPPER('hello')` takes a string and returns `'HELLO'`.

Functions fall into two broad categories:

- **Scalar functions** operate on a single value and return a single result — such as converting text to uppercase or rounding a number.
- **Aggregate functions** operate on a set of rows and return a single summary value — such as counting rows or calculating an average.

Functions can be used in `SELECT`, `WHERE`, `ORDER BY`, and other clauses.

Unlike SQL keywords (`SELECT`, `WHERE`, `ORDER BY`), which are largely standardized, function names and syntax vary significantly between database systems. The functions in this chapter use PostgreSQL syntax. Where a function differs in other systems, a note is included.

## Text Functions

Text functions operate on string values. The most commonly used ones are listed below.

| Function | Description | Example | Result |
|---|---|---|---|
| `LOWER(s)` | Converts to lowercase | `LOWER('Hello')` | `hello` |
| `UPPER(s)` | Converts to uppercase | `UPPER('Hello')` | `HELLO` |
| `LENGTH(s)` | Returns the number of characters | `LENGTH('Hello')` | `5` |
| `TRIM(s)` | Removes leading and trailing spaces | `TRIM('  Hi  ')` | `Hi` |
| `LTRIM(s)` | Removes leading spaces | `LTRIM('  Hi')` | `Hi` |
| `RTRIM(s)` | Removes trailing spaces | `RTRIM('Hi  ')` | `Hi` |
| `SUBSTRING(s, start, len)` | Extracts a substring | `SUBSTRING('Hello', 1, 3)` | `Hel` |
| `POSITION(sub IN s)` | Returns the 1-based position of the first occurrence, or 0 if not found | `POSITION('lo' IN 'Hello')` | `4` |
| `REPLACE(s, from, to)` | Replaces all occurrences | `REPLACE('Hello', 'l', 'r')` | `Herro` |
| `LEFT(s, n)` | Returns the first *n* characters | `LEFT('Hello', 3)` | `Hel` |
| `RIGHT(s, n)` | Returns the last *n* characters | `RIGHT('Hello', 3)` | `llo` |
| `LPAD(s, len, fill)` | Pads or truncates to *len*, adding padding on the left | `LPAD('42', 5, '0')` | `00042` |
| `RPAD(s, len, fill)` | Pads or truncates to *len*, adding padding on the right | `RPAD('Hi', 5, '.')` | `Hi...` |
| `REPEAT(s, n)` | Repeats the string *n* times | `REPEAT('ab', 3)` | `ababab` |
| `REVERSE(s)` | Reverses the string | `REVERSE('Hello')` | `olleH` |

> **Note:** PostgreSQL's `LENGTH()` returns the number of characters in a text string, whereas MySQL's `LENGTH()` returns the number of bytes. Use `CHAR_LENGTH()` to count characters in both systems. For example, `LENGTH('café')` returns `4` in PostgreSQL but `5` in MySQL (UTF-8 encoding).

> **Note:** MySQL uses `LCASE()` and `UCASE()` as aliases for `LOWER()` and `UPPER()`, and `MID()` as an alias for `SUBSTRING()`. These are not available in PostgreSQL.

### Examples

```sql
SELECT vend_name, UPPER(vend_name) AS upper_name
FROM vendors
ORDER BY vend_name;
```

```text
vend_name      |upper_name     |
---------------+---------------+
Bear Emporium  |BEAR EMPORIUM  |
Bears R Us     |BEARS R US     |
Doll House Inc.|DOLL HOUSE INC.|
Fun and Games  |FUN AND GAMES  |
Furball Inc.   |FURBALL INC.   |
Jouets et ours |JOUETS ET OURS |
```

```sql
SELECT cust_name, LENGTH(cust_name) AS name_length
FROM customers
ORDER BY name_length;
```

```text
cust_name    |name_length|
-------------+-----------+
Fun4All      |          7|
Fun4All      |          7|
Kids Place   |         10|
Village Toys |         12|
The Toy Store|         13|
```

## Date and Time Functions

Date and time functions are among the most important in SQL — and also the least portable between database systems. PostgreSQL provides a rich set of functions and supports date arithmetic using intervals.

### Getting the Current Date and Time

| Function | Returns |
|---|---|
| `CURRENT_TIMESTAMP` | Current transaction's start date and time (with time zone) |
| `NOW()` | Same as `CURRENT_TIMESTAMP` |
| `CURRENT_DATE` | Current date |
| `CURRENT_TIME` | Current time (with time zone) |
| `LOCALTIME` | Current time (without time zone) |
| `LOCALTIMESTAMP` | Current date and time (without time zone) |
| `CLOCK_TIMESTAMP()` | Actual current time (changes during statement execution) |

> **Note:** In PostgreSQL, `CURRENT_TIMESTAMP`, `NOW()`, `CURRENT_DATE`, `CURRENT_TIME`, `LOCALTIME`, and `LOCALTIMESTAMP` return the start time of the current transaction — they do not change during the transaction. Use `CLOCK_TIMESTAMP()` when you need the actual wall-clock time.

> **Note:** `CURRENT_TIMESTAMP`, `CURRENT_DATE`, and `CURRENT_TIME` are standard SQL. `NOW()` is supported by PostgreSQL and MySQL but is not part of the standard.

### Extracting Date Parts

Use `EXTRACT()` to retrieve a specific part from a date or timestamp:

```sql
SELECT order_num, order_date,
       EXTRACT(YEAR FROM order_date) AS order_year,
       EXTRACT(MONTH FROM order_date) AS order_month
FROM orders;
```

```text
order_num|order_date |order_year|order_month|
---------+----------+----------+-----------+
    20005|2020-05-01|      2020|          5|
    20006|2020-01-12|      2020|          1|
    20007|2020-01-30|      2020|          1|
    20008|2020-02-03|      2020|          2|
    20009|2020-02-08|      2020|          2|
```

`EXTRACT()` is standard SQL and supported by PostgreSQL, MySQL, MariaDB, and Oracle, although the supported fields vary between database systems. Common field names include `YEAR`, `MONTH`, `DAY`, `HOUR`, `MINUTE`, and `SECOND`.

PostgreSQL also supports additional fields such as `DOW` (day of week, where Sunday is 0 and Saturday is 6) and `ISODOW` (ISO day of week, where Monday is 1 and Sunday is 7).

> **Note:** MySQL also supports `YEAR()`, `MONTH()`, and `DAY()` shorthand functions. These are not available in PostgreSQL.

### Filtering by Date Parts

```sql
SELECT order_num, order_date
FROM orders
WHERE EXTRACT(YEAR FROM order_date) = 2020;
```

```text
order_num|order_date |
---------+----------+
    20005|2020-05-01|
    20006|2020-01-12|
    20007|2020-01-30|
    20008|2020-02-03|
    20009|2020-02-08|
```

> **Note:** Applying a function such as `EXTRACT()` to a column in a `WHERE` clause may prevent efficient use of a regular index on that column. For large tables, a range-based condition is generally preferable:
>
> ```sql
> WHERE order_date >= DATE '2020-01-01'
>   AND order_date <  DATE '2021-01-01'
> ```

### Date Arithmetic

PostgreSQL supports date arithmetic using the `INTERVAL` keyword. Adding an `INTERVAL` to a `DATE` produces a `TIMESTAMP`, so use `CAST` to convert the result back to a `DATE` if needed:

```sql
SELECT order_num, order_date,
       CAST(order_date + INTERVAL '30 days' AS DATE) AS due_date
FROM orders
ORDER BY order_date;
```

```text
order_num|order_date |due_date   |
---------+----------+-----------+
    20006|2020-01-12|2020-02-11 |
    20007|2020-01-30|2020-02-29 |
    20008|2020-02-03|2020-03-04 |
    20009|2020-02-08|2020-03-09 |
    20005|2020-05-01|2020-05-31 |
```

PostgreSQL also allows adding an integer (representing days) directly to a `DATE`, which returns a `DATE`:

```sql
SELECT order_num, order_date, order_date + 30 AS due_date
FROM orders
ORDER BY order_date;
```

```text
order_num|order_date |due_date   |
---------+----------+-----------+
    20006|2020-01-12|2020-02-11 |
    20007|2020-01-30|2020-02-29 |
    20008|2020-02-03|2020-03-04 |
    20009|2020-02-08|2020-03-09 |
    20005|2020-05-01|2020-05-31 |
```

| Expression | Result type |
|---|---|
| `DATE + INTEGER` | `DATE` |
| `DATE + INTERVAL` | `TIMESTAMP` |
| `TIMESTAMP + INTERVAL` | `TIMESTAMP` |

### Formatting Dates

Use `TO_CHAR()` to format a date as a string:

```sql
SELECT order_num,
       TO_CHAR(order_date, 'DD Mon YYYY') AS formatted_date
FROM orders
ORDER BY order_date;
```

```text
order_num|formatted_date|
---------+--------------+
    20006|12 Jan 2020   |
    20007|30 Jan 2020   |
    20008|03 Feb 2020   |
    20009|08 Feb 2020   |
    20005|01 May 2020   |
```

> **Note:** MySQL uses `DATE_FORMAT()` with a different format string syntax. PostgreSQL's `TO_CHAR()` is also available in Oracle.

## Numeric Functions

Numeric functions operate on number values. Unlike text and date functions, most of these are consistent across database systems.

| Function | Description | Example | Result |
|---|---|---|---|
| `ABS(n)` | Absolute value | `ABS(-5)` | `5` |
| `ROUND(n, d)` | Rounds to *d* decimal places | `ROUND(3.1465, 2)` | `3.15` |
| `TRUNC(n, d)` | Truncates to *d* decimal places | `TRUNC(3.1465, 2)` | `3.14` |
| `CEIL(n)` | Smallest integer ≥ *n* | `CEIL(3.2)` | `4` |
| `FLOOR(n)` | Largest integer ≤ *n* | `FLOOR(3.8)` | `3` |
| `MOD(n, m)` | Remainder of *n* / *m* | `MOD(10, 3)` | `1` |
| `POWER(n, p)` | *n* raised to the power *p* | `POWER(2, 3)` | `8` |
| `SQRT(n)` | Square root | `SQRT(16)` | `4` |
| `RANDOM()` | Pseudo-random value in [0, 1) | `RANDOM()` | `0.371...` |

The behavior of `CEIL()` and `FLOOR()` with negative numbers is worth noting:

| Expression | Result |
|---|---|
| `CEIL(3.2)` | `4` |
| `FLOOR(3.2)` | `3` |
| `CEIL(-3.2)` | `-3` |
| `FLOOR(-3.2)` | `-4` |

> **Note:** MySQL uses `TRUNCATE()` instead of `TRUNC()`, and `RAND()` instead of `RANDOM()`. PostgreSQL also provides trigonometric functions (`SIN()`, `COS()`, `TAN()`, etc.), logarithmic functions (`LN()`, `LOG()`), and the exponential function (`EXP()`).

## Aggregate Functions

Aggregate functions compute a single result from a set of rows. They are covered in detail in [Grouping Data](16_grouping_data.md), but here is a brief overview:

| Function | Description |
|---|---|
| `COUNT(*)` | Counts all rows |
| `COUNT(expr)` | Counts rows where the expression is not `NULL` |
| `COUNT(DISTINCT expr)` | Counts distinct non-`NULL` values |
| `SUM(expr)` | Totals non-`NULL` values |
| `AVG(expr)` | Calculates the average of non-`NULL` values |
| `MIN(expr)` | Returns the smallest non-`NULL` value |
| `MAX(expr)` | Returns the largest non-`NULL` value |

```sql
SELECT COUNT(*) AS num_items,
       MIN(prod_price) AS price_min,
       MAX(prod_price) AS price_max,
       AVG(prod_price) AS price_avg
FROM products;
```

```text
num_items|price_min|price_max|    price_avg        |
---------+---------+---------+---------------------+
        9|     3.49|    11.99|6.8233333333333333   |
```

> **Note:** Except for `COUNT(*)`, aggregate functions ignore `NULL` values. When there are no non-`NULL` input values, `SUM()`, `AVG()`, `MIN()`, and `MAX()` return `NULL`, while `COUNT()` returns `0`.

## Conversion and Conditional Expressions

| Expression | Description |
|---|---|
| `CAST(expr AS type)` | Converts a value to a specified data type |
| `COALESCE(a, b, ...)` | Returns the first non-`NULL` argument |
| `NULLIF(a, b)` | Returns `NULL` if *a* equals *b*; otherwise returns *a* |

```sql
SELECT vend_name, COALESCE(vend_state, 'N/A') AS state
FROM vendors
ORDER BY vend_name;
```

```text
vend_name      |state|
---------------+-----+
Bear Emporium  |OH   |
Bears R Us     |MI   |
Doll House Inc.|CA   |
Fun and Games  |N/A  |
Furball Inc.   |NY   |
Jouets et ours |N/A  |
```

The vendors "Fun and Games" (England) and "Jouets et ours" (France) have no state, so `COALESCE()` returns `'N/A'` instead of `NULL`.

`COALESCE()` is useful for replacing `NULL` values with a default. See also the [`CASE` expression](06_sql.md#conditional-expressions), which provides more complex conditional logic.

> **Note:** MySQL provides `IF()` for conditional selection, `IFNULL()` for replacing `NULL` values, and `ISNULL()` for testing whether a value is `NULL`. PostgreSQL does not provide these function forms. Use `CASE`, `COALESCE()`, and `IS NULL`, respectively, for portable SQL.

## System Information

PostgreSQL provides functions and expressions for retrieving system information:

| Function / Expression | Description | Standard SQL |
|---|---|:---:|
| `CURRENT_USER` | Returns the effective database user | Yes |
| `SESSION_USER` | Returns the session user | Yes |
| `CURRENT_CATALOG` | Returns the current database name | Yes |
| `current_database()` | Returns the current database name (PostgreSQL equivalent of `CURRENT_CATALOG`) | No |
| `version()` | Returns the PostgreSQL version string | No |
| `pg_database_size(db)` | Returns the size of a database in bytes | No |

```sql
SELECT current_database(), version(), current_user;
```

> **Note:** `CURRENT_USER`, `SESSION_USER`, and `CURRENT_CATALOG` are standard SQL expressions. Functions such as `current_database()`, `version()`, and `pg_database_size()` are PostgreSQL-specific. Other database systems provide equivalent functionality under different names.

---

[← Previous: Creating Calculated Fields](14_calculated_fields.md) | [Next: Grouping Data →](16_grouping_data.md)
