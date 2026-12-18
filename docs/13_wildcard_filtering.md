# Wildcard Filtering

The comparison operators in the previous chapter compare values using conditions such as equality and inequality. When you need to match a text pattern — such as all product names starting with "Fish" — use the `LIKE` operator with wildcard characters.

| Wildcard | Matches                                 | Example     |
|----------|-----------------------------------------|-------------|
| `%`      | Any sequence of zero or more characters | `'Fish%'`   |
| `_`      | Exactly one character                   | `'_ohn'`    |

> **Note:** The `LIKE` operator is designed for text pattern matching. Depending on the database, numeric and date values may need to be explicitly converted to strings before using `LIKE`. For example, in PostgreSQL:
>
> ```sql
> WHERE CAST(prod_price AS TEXT) LIKE '3%';
> ```

## The Percent (`%`) Wildcard

The `%` wildcard matches any sequence of zero or more characters:

```sql
SELECT prod_id, prod_name
FROM products
WHERE prod_name LIKE 'Fish%';
```

```text
prod_id|prod_name        |
-------+-----------------+
BNBG01 |Fish bean bag toy|
```

The pattern `'Fish%'` matches any value that starts with "Fish", regardless of what follows.

`%` can appear anywhere in the pattern, and multiple `%` wildcards can be used together:

```sql
SELECT prod_name
FROM products
WHERE prod_name LIKE '%bean bag%';
```

```text
prod_name          |
-------------------+
Fish bean bag toy  |
Bird bean bag toy  |
Rabbit bean bag toy|
```

Common patterns:

| Pattern   | Matches                                              |
|-----------|------------------------------------------------------|
| `'Fish%'` | Values starting with "Fish"                          |
| `'%toy'`  | Values ending with "toy"                             |
| `'%bag%'` | Values containing "bag" anywhere                     |
| `'F%y'`   | Values starting with "F" and ending with "y"         |

### NULL and the `%` Wildcard

Although `%` matches any sequence of characters, it does not match `NULL`. The clause `WHERE prod_name LIKE '%'` matches every non-NULL value but excludes rows where `prod_name` is `NULL`.

### Trailing Spaces

Fixed-length `CHAR` columns may pad values with trailing spaces to fill the declared column width. This can interfere with patterns that match the end of a string. For example, `'F%y'` would not match `'Fish bean bag toy'` if the stored value is padded with spaces after the `y`.

Use `RTRIM()` (right trim) to strip trailing spaces before matching. This function removes spaces from the right side of a string:

```sql
WHERE RTRIM(prod_name) LIKE 'F%y';
```

> **Note:** Unlike `CHAR`, `VARCHAR` columns do not automatically pad values with trailing spaces. However, explicitly stored trailing spaces can still affect pattern matching.

## The Underscore (`_`) Wildcard

The `_` wildcard matches exactly one character:

```sql
SELECT prod_name
FROM products
WHERE prod_name LIKE '__ inch teddy bear';
```

```text
prod_name         |
------------------+
12 inch teddy bear|
18 inch teddy bear|
```

The two underscores (`__`) match any two characters before " inch teddy bear". In this example, they match the two-digit prefixes ("12" and "18") but not the single-digit prefix in "8 inch teddy bear".

Common patterns:

| Pattern    | Matches                                                            |
|------------|--------------------------------------------------------------------|
| `'_ish%'`  | Values with any single character followed by "ish" (e.g. "Fish")   |
| `'___%'`   | Values at least 3 characters long                                  |

## Escaping Wildcards

To search for a literal `%` or `_` character, use the `ESCAPE` clause to define an escape character:

```sql
WHERE description LIKE '%10!%%' ESCAPE '!';
```

This matches any value containing the literal text "10%" — the `!%` is treated as a literal percent sign, not a wildcard.

| Pattern      | Matches                   | ESCAPE  |
|--------------|---------------------------|---------|
| `'%10!%%'`   | Contains "10%"            | `'!'`   |
| `'%!_%'`     | Contains an underscore    | `'!'`   |
| `'%!!%'`     | Contains an exclamation mark | `'!'` |

> **Note:** PostgreSQL and MySQL treat `\` as a default escape character in some configurations, but this behavior depends on SQL mode settings. Using an explicit `ESCAPE` clause is more portable.

## Case Sensitivity

Whether `LIKE` comparisons are case-sensitive depends on the database and its collation:

| Database   | Default `LIKE` behavior                                  |
|------------|----------------------------------------------------------|
| PostgreSQL | Case-sensitive                                           |
| MySQL      | Case-insensitive                                         |
| MariaDB    | Case-insensitive                                         |
| SQL Server | Case-insensitive                                         |
| Oracle     | Case-sensitive                                           |
| SQLite     | Case-insensitive for ASCII; case-sensitive for non-ASCII |

These behaviors can vary depending on the database's collation and configuration.

In PostgreSQL, use `ILIKE` for case-insensitive pattern matching:

```sql
SELECT prod_name
FROM products
WHERE prod_name ILIKE 'fish%';
```

A widely supported alternative is to use `LOWER()`:

```sql
SELECT prod_name
FROM products
WHERE LOWER(prod_name) LIKE 'fish%';
```

## The Bracket (`[]`) Wildcard

The bracket wildcard matches any single character in a specified set. It is supported by SQL Server and Microsoft Access:

```sql
SELECT cust_contact
FROM customers
WHERE cust_contact LIKE '[JM]%'
ORDER BY cust_contact;
```

```text
cust_contact  |
--------------+
Jim Jones     |
John Smith    |
Michelle Green|
```

The pattern `'[JM]%'` matches names starting with either "J" or "M".

For databases that do not support `[]`, the equivalent can be written with `LIKE` and `OR`:

```sql
SELECT cust_contact
FROM customers
WHERE cust_contact LIKE 'J%'
   OR cust_contact LIKE 'M%'
ORDER BY cust_contact;
```

> **Note:** PostgreSQL also provides `SIMILAR TO` (SQL-standard regular expressions) and the `~` operator (POSIX regular expressions). MySQL and Oracle provide `REGEXP_LIKE()`.

## NOT LIKE

Use `NOT LIKE` to exclude rows that match a pattern:

```sql
SELECT prod_name
FROM products
WHERE prod_name NOT LIKE '%toy%';
```

```text
prod_name         |
------------------+
8 inch teddy bear |
12 inch teddy bear|
18 inch teddy bear|
Raggedy Ann       |
King doll         |
Queen doll        |
```

> **Note:** Both `LIKE` and `NOT LIKE` exclude rows where the column is `NULL`, because the comparison evaluates to `UNKNOWN`.

## Wildcard Best Practices

- **Prefer direct comparisons when possible.** Operators such as `=`, `IN`, and `BETWEEN` are often more efficient when they provide equivalent results.
- **Avoid leading wildcards when possible.** Patterns such as `'%bag'` generally prevent efficient range searches using conventional B-tree indexes. Patterns such as `'Fish%'` may benefit from an appropriate index. Specialized indexes (such as PostgreSQL's `pg_trgm` extension) can also accelerate searches with leading wildcards.
- **Use wildcards only where needed.** Make patterns as specific as the search requirements allow.

---

[← Previous: Filtering Data](12_filtering_data.md) | [Next: Creating Calculated Fields →](14_calculated_fields.md)
