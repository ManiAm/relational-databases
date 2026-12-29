# Joining Tables

In a relational database, data is spread across multiple tables to reduce redundancy and improve maintainability. But when the data you need lives in more than one table, how do you retrieve it in a single query?

The answer is a **join**. A join combines rows from two or more tables into a single result set based on a specified join condition, allowing you to retrieve related data in one query.

## Common Join Types and Variations

SQL defines several fundamental join types that differ in which rows they return:

| Join Type        | Description                                                                                                  |
|------------------|--------------------------------------------------------------------------------------------------------------|
| **Inner Join**   | Returns a row for each pair of rows from both tables that satisfies the join condition.                      |
| **Outer Join**   | Returns all rows from one or both tables, even without a match. Variants: **LEFT**, **RIGHT**, and **FULL**. |
| **Cross Join**   | Returns the Cartesian product — every possible combination of rows from both tables.                         |

In addition, there are join patterns and join condition syntax variations:

| Variation        | Description                                                                                                  |
|------------------|--------------------------------------------------------------------------------------------------------------|
| **Self Join**    | A pattern where a table joins to itself using aliases. Can use any join type (inner, outer, etc.).           |
| **Natural Join** | Automatically joins on all identically named columns. Can be combined with inner and outer joins, but not cross joins. |

> **Note:** Joins are performed at query time. Although relationships between tables may be defined through foreign key constraints, foreign keys are not required to perform a join — any two tables can be joined as long as a valid join condition is provided. Each additional join increases query complexity and processing cost, so only join tables that your query actually needs.

## Example Tables

The examples in this chapter use two small tables, `a` and `b`. Each has two rows and an `id` column, but only `id = 2` appears in both tables:

<img src="../pics/join-tables.png" alt="segment" width="400">

This deliberate partial overlap makes it easy to see how each join type handles matching and non-matching rows.

> **Note:** When both tables share a column name (such as `id`), the example queries below use `AS` aliases (e.g., `a.id AS a_id`) so each column has a distinct name in the result. Without aliases, most databases display the unqualified name `id` for both columns.

> **Note:** Unless an `ORDER BY` clause is specified, the order of rows in the example results throughout this chapter is not guaranteed.

## Inner Join

An inner join returns only the rows where the join condition is satisfied in both tables. It is the most common type of join. The join condition is usually an equality comparison (called an **equi-join**), but it can also use other operators such as `<`, `>`, or `<>`.

### Implicit Syntax (WHERE Clause)

The older, implicit syntax lists multiple tables in the `FROM` clause and specifies the join condition in `WHERE`:

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a, b
WHERE a.id = b.id;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   2|Book|   2|Blue |
```

Here is what this query does, step by step (see [How the Database Reads Your Query](16_grouping_data.md#how-the-database-reads-your-query) for the general clause order):

1. **`FROM a, b`** — look at both tables `a` and `b`.
2. **`WHERE a.id = b.id`** — find rows where the `id` value in `a` matches the `id` value in `b`.
3. **`SELECT a.id AS a_id, a.name, b.id AS b_id, b.color`** — for each matching pair, return the selected columns from both tables.

The result is a single row that combines `Book` from table `a` with `Blue` from table `b`, because they share `id = 2`.

Because both tables have a column named `id`, you must use **qualified column names** (`a.id` and `b.id`) so the database knows which table's column you mean. The format is `table_name.column_name`.

> **Important:** Without the `WHERE` clause, the database pairs every row in the first table with every row in the second — producing a Cartesian product. Always include the join condition. See [Cross Join](#cross-join) for more on Cartesian products.

### Explicit Syntax (INNER JOIN … ON)

The explicit `INNER JOIN` syntax separates the join condition from the filter conditions, making the query easier to read:

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a
INNER JOIN b ON a.id = b.id;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   2|Book|   2|Blue |
```

Here is what this query does, step by step:

1. **`FROM a`** — start with table `a`.
2. **`INNER JOIN b ON a.id = b.id`** — join table `b`, matching rows where `a.id` equals `b.id`.
3. **`SELECT a.id AS a_id, a.name, b.id AS b_id, b.color`** — for each matching pair, return the selected columns from both tables.

This returns the same result as the implicit syntax. The difference is that the join condition now lives in the `ON` clause instead of `WHERE`, keeping filter conditions separate in `WHERE`.

> **Tip:** Although both forms are valid SQL, the explicit `INNER JOIN … ON` syntax is generally preferred in modern SQL development. It separates join conditions from filter conditions, improves readability, and reduces the risk of unintended Cartesian products.

> **Note:** The `INNER` keyword is optional — `JOIN` is equivalent to `INNER JOIN`.

### Joining More Than Two Tables

The examples so far join two tables, but a query can join three or more by chaining additional `JOIN` clauses. Each join specifies its own condition. The maximum number of tables that can be joined in a single query depends on the database system.

Consider a third table `c`:

**Table c:**

| id | size  |
|----|-------|
| 2  | Large |
| 4  | Small |

The following query joins all three tables on `id`:

```sql
SELECT a.name, b.color, c.size
FROM a
INNER JOIN b ON a.id = b.id
INNER JOIN c ON a.id = c.id;
```

```text
name|color|size |
----+-----+-----+
Book|Blue |Large|
```

Only `id = 2` exists in all three tables, so a single row is returned. Each `ON` clause specifies how the joined table relates to the preceding join result — it can reference any table from earlier in the `FROM` clause, not just the immediately preceding one.

### Using Table Aliases

Table aliases provide alternative names for tables in a query. They shorten qualified column names and make queries easier to type and read:

```sql
SELECT x.name, y.color
FROM a AS x
INNER JOIN b AS y ON x.id = y.id;
```

```text
name|color|
----+-----+
Book|Blue |
```

The `AS` keyword assigns an alias: `a AS x` lets you write `x.name` instead of `a.name`. Aliases can be used in `SELECT`, `FROM`, `WHERE`, `ON`, `ORDER BY`, and other clauses. They are especially useful when table names are long or when joining multiple tables.

> **Note:** As with [column aliases](14_calculated_fields.md#aliases), the `AS` keyword is optional for table aliases — `FROM a x` is equivalent to `FROM a AS x`. Including `AS` improves readability.

## Outer Joins

An inner join returns only rows with matches in both tables. An **outer join** extends this by also returning unmatched rows from one or both tables, filling in `NULL` for the missing side. This is useful when you need to include rows that have no corresponding match.

| Outer Join Type       | Description                                                        |
|-----------------------|--------------------------------------------------------------------|
| **LEFT OUTER JOIN**   | All rows from the left table; unmatched right-side is `NULL`       |
| **RIGHT OUTER JOIN**  | All rows from the right table; unmatched left-side is `NULL`       |
| **FULL OUTER JOIN**   | All rows from both tables; unmatched side is `NULL`                |

> **Note:** The `OUTER` keyword is optional. The following pairs are equivalent:
>
> | Full syntax          | Shorthand     |
> |----------------------|---------------|
> | `LEFT OUTER JOIN`    | `LEFT JOIN`   |
> | `RIGHT OUTER JOIN`   | `RIGHT JOIN`  |
> | `FULL OUTER JOIN`    | `FULL JOIN`   |

The terms **left** and **right** refer to where each table appears in the query:

```
FROM  left_table  LEFT JOIN  right_table  ON ...
      ^^^^^^^^^^             ^^^^^^^^^^^
      left table             right table
```

The table in the `FROM` clause is the **left** table. The table after the `JOIN` keyword is the **right** table. This position determines which side's rows are preserved.

### LEFT JOIN

A `LEFT JOIN` preserves every row from the left table. If a row has no match in the right table, the right-side columns are filled with `NULL`:

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a
LEFT JOIN b ON a.id = b.id;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   1|Pen |NULL|NULL |
   2|Book|   2|Blue |
```

`Pen` (`id = 1`) has no match in table `b`, so `b.id` and `color` are `NULL`. With an `INNER JOIN`, this row would not appear at all.

### RIGHT JOIN

A `RIGHT JOIN` is the reverse — it preserves every row from the right table. If a row has no match in the left table, the left-side columns are filled with `NULL`:

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a
RIGHT JOIN b ON a.id = b.id;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   2|Book|   2|Blue |
NULL|NULL|   3|Red  |
```

`Red` (`id = 3`) has no match in table `a`, so `a.id` and `name` are `NULL`.

> **Tip:** Any `RIGHT JOIN` can be rewritten as a `LEFT JOIN` (and vice versa) by swapping the table order. Most teams standardize on `LEFT JOIN` for consistency.

### FULL JOIN

A `FULL JOIN` preserves unmatched rows from both tables:

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a
FULL JOIN b ON a.id = b.id;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   1|Pen |NULL|NULL |
   2|Book|   2|Blue |
NULL|NULL|   3|Red  |
```

Rows without a match on either side are filled with `NULL` for the missing columns: `Pen` has no match in `b`, and `Red` has no match in `a`.

> **Note:** MySQL does not natively support `FULL OUTER JOIN`. You can emulate it by combining a left join with the unmatched rows from a right join using `UNION ALL`:
>
> ```sql
> SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
> FROM a
> LEFT JOIN b ON a.id = b.id
>
> UNION ALL
>
> SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
> FROM a
> RIGHT JOIN b ON a.id = b.id
> WHERE a.id IS NULL;
> ```

### ON vs. WHERE in Outer Joins

When using outer joins, it matters whether a filter condition is placed in `ON` or `WHERE`. The two clauses serve different purposes:

- **`ON`** determines which rows match during the join.
- **`WHERE`** filters the resulting rows after the join logically takes place.

Consider these two queries:

**Condition in `ON`:**

```sql
SELECT a.name, b.color
FROM a
LEFT JOIN b
    ON a.id = b.id
   AND b.color = 'Red';
```

```text
name|color|
----+-----+
Pen |NULL |
Book|NULL |
```

Both rows from `a` are preserved because the `LEFT JOIN` guarantees every left-side row appears. The additional condition `b.color = 'Red'` only affects which `b` rows qualify as a match. Here, `id = 2` exists in `b` but its color is `Blue`, not `Red`, so it does not qualify — both rows show `NULL` for `color`.

**Condition in `WHERE`:**

```sql
SELECT a.name, b.color
FROM a
LEFT JOIN b
    ON a.id = b.id
WHERE b.color = 'Red';
```

```text
(no rows)
```

No rows are returned. The `LEFT JOIN` first produces `(Pen, NULL)` and `(Book, Blue)`. Then `WHERE` filters for `color = 'Red'` — `NULL = 'Red'` evaluates to `UNKNOWN` and `'Blue' = 'Red'` evaluates to `FALSE`, so both rows are eliminated. `WHERE` keeps only rows where the condition is `TRUE`.

> **Tip:** Use `ON` to control which rows qualify as matches while preserving unmatched rows according to the outer join type. Use `WHERE` to filter the resulting rows after the join. A `WHERE` condition that rejects `NULL` values from the non-preserved side can effectively turn an outer join into an inner join.

## Cross Join

A cross join returns the **Cartesian product** of two tables — every row in the first table paired with every row in the second. No join condition is specified. If the first table has 2 rows and the second has 2, the result contains 2 × 2 = 4 rows.

```sql
SELECT a.id AS a_id, a.name, b.id AS b_id, b.color
FROM a
CROSS JOIN b;
```

```text
a_id|name|b_id|color|
----+----+----+-----+
   1|Pen |   2|Blue |
   1|Pen |   3|Red  |
   2|Book|   2|Blue |
   2|Book|   3|Red  |
```

Here is what this query does, step by step:

1. **`FROM a`** — start with table `a`.
2. **`CROSS JOIN b`** — pair every row in `a` with every row in `b`. There is no `ON` condition — all combinations are produced.
3. **`SELECT a.id AS a_id, a.name, b.id AS b_id, b.color`** — for each pair, return the selected columns from both tables.

Cross joins are rarely needed in everyday queries, but they are useful when you need every possible combination — such as generating report grids, product variations, scheduling combinations, or test data.

> **Note:** The implicit syntax `FROM a, b` without a `WHERE` clause also produces a Cartesian product. This is almost always a mistake. Always include a join condition unless you intentionally want a cross join.

## Self Join

A self join joins a table to itself. This is useful when rows in the same table are related to each other — for example, an employee who reports to another employee. A self join is not a separate join type; it is any join (inner, outer, etc.) where both sides reference the same table.

Consider an `employees` table where each employee optionally references their manager by `manager_id`:

| emp_id | name | manager_id |
|--------|------|------------|
| 1      | Ana  | NULL       |
| 2      | Ben  | 1          |

Ana has no manager (`NULL`), and Ben's manager is employee 1 (Ana). To find each employee's manager name, join the table to itself:

```sql
SELECT e.name AS employee, m.name AS manager
FROM employees AS e
INNER JOIN employees AS m ON e.manager_id = m.emp_id;
```

```text
employee|manager|
--------+-------+
Ben     |Ana    |
```

Because the same table appears twice in the query, each reference must have its own alias so the database can tell them apart. Here `e` represents the employee and `m` represents the manager — both refer to the `employees` table.

> **Note:** Ana does not appear because her `manager_id` is `NULL`, which does not match any `emp_id`. To include employees without a manager, use a `LEFT JOIN` instead — the `manager` column will be `NULL` for those rows.

## Natural Join

A natural join automatically matches rows on all columns that share the same name in both tables. No explicit `ON` or `USING` clause is needed — the database builds the equality conditions for you:

```sql
SELECT *
FROM a
NATURAL JOIN b;
```

```text
id|name|color|
--+----+-----+
 2|Book|Blue |
```

The database identifies the common column (`id`), uses it as the join condition, and includes it only once in the result.

> **Caution:** `NATURAL JOIN` can be risky. If tables share column names you did not intend to join on, the query silently produces incorrect results. If the tables have no common column names, the condition becomes always true (`ON TRUE`), producing a Cartesian product just like `CROSS JOIN`. It is generally safer to use an explicit `ON` or `USING` clause.

## The USING Clause

When the join columns have the same name in both tables, the `USING` clause offers a concise alternative to `ON`:

```sql
SELECT *
FROM a
INNER JOIN b USING (id);
```

```text
id|name|color|
--+----+-----+
 2|Book|Blue |
```

This produces the same result as:

```sql
SELECT a.id, a.name, b.color
FROM a
INNER JOIN b ON a.id = b.id;
```

`USING` is a middle ground between `ON` and `NATURAL JOIN`. Like `NATURAL JOIN`, the shared column appears only once when using `SELECT *`. Unlike `NATURAL JOIN`, `USING` explicitly specifies which columns participate in the join, so there are no surprises from unintended column-name matches.

This single-column behavior is particularly useful with `FULL JOIN`. Compare the result with `USING` to the `ON` version shown earlier:

```sql
SELECT *
FROM a
FULL JOIN b USING (id);
```

```text
id|name|color|
--+----+-----+
 1|Pen |NULL |
 2|Book|Blue |
 3|NULL|Red  |
```

The `id` column appears once and contains the available ID from either table — effectively behaving like `COALESCE(a.id, b.id)`.

| Syntax      | Join condition                                            |
|-------------|-----------------------------------------------------------|
| `ON`        | Explicit Boolean expression                               |
| `USING`     | Equality comparison on specified common columns           |
| `NATURAL`   | Equality comparison on all common columns (implicit)      |

## Semi Join and Anti Join

Semi joins and anti joins are logical join operations that test whether matching rows exist. Some database systems (such as [DuckDB](42_duckdb.md)) provide dedicated `SEMI JOIN` and `ANTI JOIN` syntax, but in PostgreSQL they are expressed using subqueries or other join constructs:

| Logical Operation | Description                                                                                              |
|--------------------|----------------------------------------------------------------------------------------------------------|
| **Semi Join**      | Returns each qualifying row from the left table once, regardless of how many matching rows exist in the right table. Commonly expressed using `EXISTS` or `IN`. |
| **Anti Join**      | Returns rows from the left table where no match exists in the right table. Commonly expressed using `NOT EXISTS` or `LEFT JOIN … WHERE … IS NULL`. |

Semi joins and anti joins are covered in [Subqueries](18_subqueries.md#exists-and-not-exists).

---

[← Previous: Grouping Data](16_grouping_data.md) | [Next: Subqueries →](18_subqueries.md)
