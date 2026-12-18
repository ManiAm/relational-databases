# Creating Calculated Fields

Data stored in a database is often not in the exact format an application needs. You might need to combine two columns into one, reformat a string, or compute a value from existing columns. Rather than retrieving raw data and transforming it in the application, you can create **calculated fields** directly in a `SELECT` statement.

A calculated field does not exist as a stored column in the table. It is computed on the fly when the query runs. From the application's perspective, however, it looks and behaves like any other column in the result set.

> **Note:** The terms *field* and *column* are often used interchangeably. In SQL, *column* is the more precise term and can refer to either a table column or a column in a result set, including calculated values.

## Concatenating Strings

Concatenation combines two or more string values into one. In standard SQL and PostgreSQL, the concatenation operator is `||`:

```sql
SELECT vend_name || ' (' || vend_country || ')'
FROM vendors
ORDER BY vend_name;
```

```text
?column?               |
-----------------------+
Bear Emporium (USA)    |
Bears R Us (USA)       |
Doll House Inc. (USA)  |
Fun and Games (England)|
Furball Inc. (USA)     |
Jouets et ours (France)|
```

The expression `vend_name || ' (' || vend_country || ')'` joins the vendor name, a literal string `' ('`, the country, and a closing `')'` into a single value.

> **Note:** MySQL typically uses the `CONCAT()` function instead of `||`. By default, MySQL interprets `||` as logical OR, although the `PIPES_AS_CONCAT` SQL mode enables string concatenation. PostgreSQL supports both `CONCAT()` and the standard SQL concatenation operator `||`.

### Concatenation and NULL

An important difference between `||` and `CONCAT()` in PostgreSQL is how they handle `NULL` values. The `||` operator propagates `NULL` — if any operand is `NULL`, the entire result is `NULL`. The `CONCAT()` function ignores `NULL` arguments:

```sql
SELECT 'Hello' || NULL AS with_operator;     -- NULL
SELECT CONCAT('Hello', NULL) AS with_func;   -- Hello
```

If your data may contain `NULL` values and you want to skip them rather than produce a `NULL` result, use `CONCAT()` or wrap columns with `COALESCE()`:

```sql
SELECT vend_name || ' (' || COALESCE(vend_state, 'N/A') || ')' AS vend_info
FROM vendors;
```

## Aliases

Notice how the concatenation example above produced a column named `?column?`. That is not very useful — especially if an application needs to reference the column by name.

An **alias** gives a column a meaningful name using the `AS` keyword. Here is the same concatenation query with an alias:

```sql
SELECT vend_name || ' (' || vend_country || ')' AS vend_title
FROM vendors
ORDER BY vend_name;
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

The column is now named `vend_title` instead of `?column?`.

Aliases are also useful for renaming existing columns — for example, when the original name is ambiguous or hard to read:

```sql
SELECT vend_name AS name, vend_country AS country
FROM vendors;
```

> **Note:** The `AS` keyword is generally optional — `SELECT vend_name name` also works — but including it improves readability.

> **Tip:** Use lowercase `snake_case` for aliases (e.g., `vend_title`, `expanded_price`). Aliases containing spaces or special characters require quoting and can make subsequent references less convenient.

## Arithmetic Calculations

Calculated fields can also perform arithmetic on numeric columns. SQL supports the standard mathematical operators:

| Operator | Description    |
|----------|----------------|
| `+`      | Addition       |
| `-`      | Subtraction    |
| `*`      | Multiplication |
| `/`      | Division       |

The following query retrieves the items in order 20008 and calculates the expanded price (unit price multiplied by quantity):

```sql
SELECT prod_id, quantity, item_price,
       quantity * item_price AS expanded_price
FROM order_items
WHERE order_num = 20008
ORDER BY prod_id;
```

```text
prod_id|quantity|item_price|expanded_price|
-------+--------+----------+--------------+
BNBG01 |      10|      3.49|         34.90|
BNBG02 |      10|      3.49|         34.90|
BNBG03 |      10|      3.49|         34.90|
BR03   |       5|     11.99|         59.95|
RGAN01 |       5|      4.99|         24.95|
```

The `expanded_price` column is computed for each row and returned alongside the stored columns. The calculation does not modify any data in the table.

Parentheses control the order of operations, just as in standard arithmetic:

```sql
SELECT prod_id,
       (item_price - 0.50) * quantity AS discounted_total
FROM order_items
WHERE order_num = 20008
ORDER BY prod_id;
```

```text
prod_id|discounted_total|
-------+----------------+
BNBG01 |          29.90|
BNBG02 |          29.90|
BNBG03 |          29.90|
BR03   |          57.45|
RGAN01 |          22.45|
```

### Integer Division

In PostgreSQL, division between two integers truncates the result toward zero — the fractional part is discarded:

```sql
SELECT 5 / 2 AS int_division;      -- 2
SELECT 5.0 / 2 AS decimal_division; -- 2.5000000000000000
```

To get a decimal result, ensure at least one operand is a decimal or use `CAST()`:

```sql
SELECT CAST(5 AS DECIMAL) / 2 AS result;  -- 2.5000000000000000
```

## Testing Expressions

You can use `SELECT` without a `FROM` clause to test expressions and calculations:

```sql
SELECT 2 * 3 + 1 AS result;
```

```text
result|
------+
     7|
```

This is useful for verifying expressions, testing functions, and understanding operator precedence before using them in a full query.

> **Note:** PostgreSQL, MySQL, MariaDB, SQLite, and SQL Server support `SELECT` without a `FROM` clause. Older versions of Oracle require `FROM dual` (e.g., `SELECT 2 * 3 + 1 AS result FROM dual;`). Starting with Oracle Database Release 23, this clause is optional for such queries.

---

[← Previous: Wildcard Filtering](13_wildcard_filtering.md) | [Next: Data Manipulation Functions →](15_data_manipulation_functions.md)
