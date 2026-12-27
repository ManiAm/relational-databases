# Indexing

An **index** is a data structure that the database maintains to speed up data retrieval. Without a suitable index, the database may need to perform a **sequential scan** — examining every row in the table to find matches. With an index, the database can locate relevant rows more efficiently, much like a book index lets you jump to a specific page instead of reading cover to cover.

## Example Schema

The examples in this chapter use an `employees` table:

```sql
CREATE TABLE employees (
    id INT PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    email VARCHAR(100) NOT NULL,
    age INT,
    salary DECIMAL(10, 2) NOT NULL
);
```

| id | first_name | last_name | email               | age | salary   |
|----|------------|-----------|---------------------|-----|----------|
| 1  | Alice      | Brown     | alice@example.com   | 30  | 80000.00 |
| 2  | Bob        | Smith     | bob@example.com     | 35  | 90000.00 |
| 3  | Charlie    | Doe       | charlie@example.com | 28  | 75000.00 |
| 4  | John       | Lee       | john@example.com    | 40  | 95000.00 |
| 5  | Diana      | Clark     | diana@example.com   | 32  | 85000.00 |

## Primary Key Indexes

The `employees` table defines `id` as its primary key. In PostgreSQL, indexes are automatically created to support `PRIMARY KEY` and `UNIQUE` constraints, so queries that filter on `id` are efficient without any additional setup:

```sql
SELECT *
FROM employees
WHERE id = 3;
```

Even with millions of rows, a primary key lookup runs efficiently because the database uses the primary key index rather than scanning the entire table.

## Creating Indexes

Other columns — including foreign key referencing columns — are not indexed automatically and require explicit index creation. Without an index, a query filtering on `last_name` must scan every row:

```sql
SELECT *
FROM employees
WHERE last_name = 'Smith';
```

To speed up this query, create an index:

```sql
CREATE INDEX idx_last_name ON employees(last_name);
```

With this index in place, the database can locate matching rows directly instead of examining every row in the table.

## Dropping Indexes

To remove an index that is no longer needed:

```sql
DROP INDEX idx_last_name;
```

Dropping unused indexes reduces write overhead and frees storage space.

## Verifying Index Usage with EXPLAIN

After creating an index, use `EXPLAIN` to verify that the database actually uses it. `EXPLAIN` shows the estimated execution plan for a query without running it. `EXPLAIN ANALYZE` goes further — it executes the query and reports actual timing and row counts alongside the estimates.

| Command                      | Description                                                            |
| ---------------------------- | ---------------------------------------------------------------------- |
| `EXPLAIN`                    | Displays the estimated execution plan without executing the statement  |
| `EXPLAIN ANALYZE`            | Executes the statement and reports actual execution statistics          |
| `EXPLAIN (ANALYZE, BUFFERS)` | Explicitly requests execution statistics and buffer usage information   |

> **Note:** Starting with PostgreSQL 18, `EXPLAIN ANALYZE` includes buffer usage information by default.

Re-create the index on `last_name`:

```sql
CREATE INDEX idx_last_name ON employees(last_name);
```

To see the execution plan for a query filtering on `last_name`:

```sql
EXPLAIN
SELECT *
FROM employees
WHERE last_name = 'Smith';
```

```text
                         QUERY PLAN
------------------------------------------------------------
 Seq Scan on employees  (cost=0.00..1.06 rows=1 width=482)
   Filter: ((last_name)::text = 'Smith'::text)
```

The first line of the plan tells you which **scan type** the database chose — in this case, `Seq Scan` (sequential scan). The scan type is how the database decides to find the rows your query needs. PostgreSQL picks the scan type it estimates will be cheapest based on the query, the available indexes, and table statistics.

The following section covers the most common scan types and when PostgreSQL chooses each one.

## Scan Types

### Sequential Scan

A sequential scan reads table pages in order and applies the filter condition to each row. In the `EXPLAIN` example above, PostgreSQL chose `Seq Scan` even though an index exists on `last_name`. With only 5 rows, scanning the entire table is cheaper than looking up the index. Sequential scans can also be the fastest approach on large tables when a query retrieves a significant proportion of the rows.

### Index Scan

An index scan finds matching entries in the index, then fetches their corresponding table rows. On a larger table, if the query matches relatively few rows, PostgreSQL may choose an index scan:

```text
                                    QUERY PLAN
----------------------------------------------------------------------------------
 Index Scan using idx_last_name on employees  (cost=0.13..8.15 rows=1 width=482)
   Index Cond: ((last_name)::text = 'Smith'::text)
```

### Bitmap Scan

A bitmap scan collects matching row locations from the index before accessing the relevant table pages. This approach is efficient when the query matches a moderate number of rows — more than ideal for a plain index scan, but fewer than would justify a full sequential scan:

```sql
CREATE INDEX idx_age ON employees(age);
```

```text
                                      QUERY PLAN
------------------------------------------------------------------------------------
 Bitmap Heap Scan on employees  (cost=4.18..13.65 rows=8 width=482)
   Recheck Cond: (age > 25)
   ->  Bitmap Index Scan on idx_age  (cost=0.00..4.18 rows=8 width=0)
         Index Cond: (age > 25)
```

### Index-Only Scan

An index-only scan retrieves the required column values directly from the index, potentially avoiding access to the table heap. This is possible when the index type supports index-only scans and the index provides all the data required by the query:

```sql
CREATE INDEX idx_salary ON employees(salary);
```

```text
                                        QUERY PLAN
--------------------------------------------------------------------------------------
 Index Only Scan using idx_salary on employees  (cost=0.13..8.15 rows=1 width=8)
   Index Cond: (salary > 90000)
```

PostgreSQL uses the **visibility map** to determine whether heap access is necessary to verify row visibility under MVCC. If a heap page is marked as all-visible, the corresponding heap fetch can be skipped. You can verify this in `EXPLAIN ANALYZE` output by checking the `Heap Fetches` count — a value of `0` means all data was served from the index alone.

> **Note:** The query planner evaluates table size, data distribution, and cost estimates to choose among these scan strategies. The illustrative query plans above demonstrate typical output formats; actual plans depend on table statistics and configuration.

## Index Types

PostgreSQL provides six built-in index types (also called index access methods), each suited to different query patterns and data types:

| Index Type | Full Name                    | Typical Use Case                                                              |
| ---------- | ---------------------------- | ----------------------------------------------------------------------------- |
| `BTREE`    | B-tree                       | Equality, range queries, sorting (default)                                    |
| `HASH`     | Hash                         | Equality comparisons                                                          |
| `GIN`      | Generalized Inverted Index   | Full-text search, arrays, JSONB                                               |
| `GIST`     | Generalized Search Tree      | Spatial data, range types, nearest-neighbor searches                          |
| `SPGIST`   | Space-Partitioned GiST       | Partitioned search structures such as quadtrees, k-d trees, and tries         |
| `BRIN`     | Block Range Index            | Very large tables with column values correlated with physical storage order   |

The indexes created so far are all **B-tree** indexes. In PostgreSQL, `CREATE INDEX` uses B-tree as the default index type unless another type is explicitly specified using the `USING` clause.

To create a non-default index type, use the `USING` clause:

```sql
CREATE INDEX idx_last_name_hash ON employees USING HASH(last_name);
```

The following two statements, for example, are equivalent:

```sql
CREATE INDEX idx_age ON employees(age);

-- Equivalent explicit syntax:
CREATE INDEX idx_age ON employees USING BTREE(age);
```

> **Note:** Not all index types support every data type or query operator. Additional index types are available through PostgreSQL extensions.

The rest of this chapter focuses on B-tree indexes, since they are the most widely used index type and support common relational database query patterns.

## How B-Tree Indexes Work

A B-tree (balanced tree) keeps data sorted in a hierarchical structure. This makes it efficient for both exact-match lookups and range-based queries. To understand why, let's first look at what a B-tree looks like, then examine its performance characteristics.

### B-Tree Structure

The following diagram shows a B-tree index on `first_name` for the sample data:

```sql
CREATE INDEX idx_first_name ON employees(first_name);
```

The five values — sorted alphabetically — are distributed across two leaf nodes, with a root node containing a separator key:

<img src="../pics/b-tree-example.png" alt="B-tree index structure" width="550">

A B-tree has three key parts:

- **Root (internal) node** — Contains separator keys that direct searches to the correct leaf node. Here, `'Charlie'` splits the tree: values before `'Charlie'` go left, values from `'Charlie'` onward go right.

- **Leaf nodes** — Contain the actual index entries, where each entry pairs an indexed value with a pointer to the corresponding table row. Leaf pages are linked in both directions, allowing the database to scan forward or backward without returning to the root.

- **Row pointers (TIDs)** — Each leaf entry stores a Tuple Identifier (TID) — a reference to the row's physical location in the table. The database follows this TID to retrieve the full row data.

> **Note:** With only 5 rows, a real database would likely fit everything in a single root/leaf node. The diagram splits the data across two leaf nodes for illustration. As a table grows to thousands or millions of rows, the tree adds more levels and leaf nodes.

> **Note:** This diagram illustrates PostgreSQL-style storage, where the index is a separate structure from the table data (stored in an unordered area called the **heap**). Other databases organize storage differently — for example, MySQL/InnoDB stores row data directly in its clustered (primary key) index, and secondary indexes reference primary key values rather than heap locations.

### B-Tree Performance

Because the tree is balanced and each internal node can point to many children (a high **branching factor**), the number of levels grows very slowly relative to the number of rows. Even an index containing millions of entries typically has only a few levels, so lookups require visiting only a few nodes.

This is expressed using **Big-O notation**, which describes how work scales with the size of the data:

| Operation                              | Simplified Complexity |
| -------------------------------------- | --------------------- |
| Full table scan                        | O(N)                  |
| B-tree lookup of a unique key          | O(log N)              |
| B-tree lookup returning K matches      | O(log N + K)          |
| B-tree range scan returning K matches  | O(log N + K)          |

Here, **N** is the number of rows in the table and **K** is the number of matching rows:

- **O(N)** — Work grows proportionally with the table size. Scanning a table twice as large takes roughly twice as long.
- **O(log N)** — Work grows logarithmically. Doubling the table size adds only one more level to traverse, not twice the work.
- **O(log N + K)** — The database finds the starting point in O(log N) time, then reads K matching entries sequentially.

These are simplified costs for in-memory operations. Actual performance also depends on disk I/O, row retrieval from the table, and other factors.

### Exact-Match Lookups

An exact-match lookup finds rows where a column equals a specific value using the `=` operator:

```sql
SELECT *
FROM employees
WHERE first_name = 'John';
```

Using the B-tree index above, the database handles this query as follows:

1. **Root node** — Compare `'John'` with the separator `'Charlie'`. Since `'John' >= 'Charlie'`, follow the right pointer.
2. **Leaf node** — Scan entries in the right leaf, find `'John'`, and follow the TID to retrieve row 4 from the table.

Instead of scanning every row, the database navigates directly to the matching entry. This takes O(log N) time for a unique value. If multiple rows match (duplicate values), the database reads all matching entries, making the cost O(log N + K) where K is the number of matches.

### Range Queries

Because B-tree leaf nodes are sorted and linked, the index also supports queries that match a range of values:

```sql
SELECT *
FROM employees
WHERE first_name BETWEEN 'Bob' AND 'Diana';
```

Using the B-tree index above, the database handles this query as follows:

1. **Root node** — Compare `'Bob'` with the separator `'Charlie'`. Since `'Bob' < 'Charlie'`, follow the left pointer.
2. **Left leaf** — Scan from `'Bob'` → match found (row 2).
3. **Follow link to right leaf** — Continue scanning: `'Charlie'` → match (row 3), `'Diana'` → match (row 5). `'John' > 'Diana'` → stop.

The database navigates to the starting point in O(log N) time, then follows the leaf-node links sequentially to collect all matching entries. The same mechanism applies to any range operator:

```sql
SELECT * FROM employees WHERE age BETWEEN 28 AND 35;
SELECT * FROM employees WHERE age > 35;
SELECT * FROM employees WHERE age <= 32;
```

### Sorted Results

Because B-tree index entries are already stored in sorted order, the database can use an index to satisfy an `ORDER BY` clause without performing a separate sorting step:

```sql
SELECT first_name, salary
FROM employees
ORDER BY salary DESC
LIMIT 10;
```

Using the `idx_salary` index created earlier, the database retrieves the ten highest-paid employees by reading entries from the end of the index — no need to scan the entire table and sort it afterward. Because leaf pages are linked in both directions, the database can read the index backward for `DESC` ordering just as efficiently as forward for `ASC`.

> **Note:** By default, PostgreSQL sorts NULL values last in ascending order and first in descending order. If a nullable column is used in an `ORDER BY ... DESC` query, NULL values appear before non-NULL values unless the query specifies `NULLS LAST` or filters them with `WHERE column IS NOT NULL`. In the example schema, `salary` is declared `NOT NULL`, so this does not apply here.

## Indexing Techniques

The indexes created so far each cover a single column. PostgreSQL supports several techniques that give you more control over what an index covers and how it behaves.

### Composite Indexes

A **composite index** covers multiple columns. It is useful when queries frequently filter or sort by the same combination of columns:

```sql
CREATE INDEX idx_name_age ON employees(first_name, age);
```

Queries that filter on both columns benefit from this index. The order of conditions in the `WHERE` clause does not matter — both of these queries can use the same index:

```sql
SELECT *
FROM employees
WHERE first_name = 'Alice' AND age = 30;

SELECT *
FROM employees
WHERE age = 30 AND first_name = 'Alice';
```

A composite B-tree index orders entries by the first indexed column, then by the second column within each group of equal first-column values, and so on. For example, entries in `idx_name_age` are ordered first by `first_name`, then by `age` within each `first_name` group.

This ordering explains the **leftmost prefix rule** — composite indexes are most effective when query conditions include the leading columns of the index:

| Query Condition                            | Index Effectiveness      |
| ------------------------------------------ | ------------------------ |
| `WHERE first_name = 'Alice'`               | Efficient                |
| `WHERE first_name = 'Alice' AND age = 30`  | Efficient                |
| `WHERE age = 30`                           | Generally less efficient |

```sql
-- Generally less efficient: does not constrain the leading column (first_name)
SELECT *
FROM employees
WHERE age = 30;
```

> **Note:** PostgreSQL 18 and later support B-tree **index skip scans**, which can efficiently use composite indexes without constraints on their leading columns in certain situations, particularly when the leading columns have few distinct values.

### Unique Indexes

A unique index enforces uniqueness across the indexed column or combination of columns:

```sql
CREATE UNIQUE INDEX idx_email ON employees(email);
```

This serves a dual purpose: it speeds up lookups on `email` and prevents duplicate email addresses from being inserted.

> **Note:** By default, PostgreSQL treats NULL values as distinct, so a unique index allows multiple rows with NULL in the indexed column. PostgreSQL 15 and later support `NULLS NOT DISTINCT` to treat NULL values as equal for uniqueness enforcement. In the example schema, `email` is declared `NOT NULL`, so this does not apply here.

### Partial Indexes

A partial index includes only rows that satisfy a specified condition, resulting in a smaller and more efficient index:

```sql
CREATE INDEX idx_high_salary
ON employees(salary)
WHERE salary > 90000;
```

The database can use this index when the query planner determines that the query condition implies the index predicate. The query condition does not need to be identical — it just needs to request a subset of the indexed rows:

| Query Condition      | Can Use This Index? | Why                                           |
| -------------------- | ------------------- | --------------------------------------------- |
| `salary > 90000`     | Yes                 | Matches the predicate exactly                 |
| `salary > 95000`     | Yes                 | Subset of `salary > 90000`                    |
| `salary = 100000`    | Yes                 | Subset of `salary > 90000`                    |
| `salary > 80000`     | No                  | Includes rows outside the predicate           |
| `salary < 90000`     | No                  | Entirely outside the predicate                |

### Expression Indexes

An expression index is built on the result of an expression rather than a plain column value:

```sql
CREATE INDEX idx_lower_email
ON employees(LOWER(email));
```

This index supports case-insensitive email lookups. Without it, a query like `WHERE LOWER(email) = 'alice@example.com'` cannot use a regular index on `email` because the index stores original values, not lowercased ones.

### Covering Indexes

In the [Index-Only Scan](#index-only-scan) section, we saw that the database can answer a query entirely from the index when it contains all the required columns. A **covering index** is any index designed to enable this — it includes all the data a particular query needs. A regular composite index can serve as a covering index if it happens to include all referenced columns. PostgreSQL's `INCLUDE` clause lets you add extra columns to an index specifically for retrieval, without making them part of the search key or sort order:

```sql
CREATE INDEX idx_name_covering
ON employees(first_name) INCLUDE (salary);
```

| Column       | Purpose                |
| ------------ | ---------------------- |
| `first_name` | Search key             |
| `salary`     | Included payload column |

A query that filters on `first_name` and retrieves only `salary` can be satisfied entirely from this index:

```sql
SELECT salary
FROM employees
WHERE first_name = 'Alice';
```

The database finds matching entries using the `first_name` search key and reads `salary` directly from the index — no need to fetch the corresponding table rows. As with any index-only scan, heap access may still be necessary for MVCC visibility checks.

## Indexing Considerations

Indexes are not free. Keep the following trade-offs in mind:

- **Write overhead** — Inserts, updates, and deletes can incur additional index maintenance costs. The amount and timing of this maintenance depend on the database engine and the operation. For example, PostgreSQL can avoid creating new B-tree index entries for certain updates using its Heap-Only Tuple (HOT) optimization.

- **Storage cost** — Index data can occupy significant disk space, especially on large tables with multiple indexes.

- **Low-cardinality columns** — Indexes on columns with few distinct values may be less beneficial, particularly when queries match a large proportion of the table. However, low cardinality alone does not make an index useless — for example, a `status` column where 99% of rows are `'completed'` and 1% are `'pending'` can benefit significantly from an index when searching for `'pending'` records.

---

[← Previous: Optimizing Database Performance](30_database_performance.md) | [Next: Application-Level Caching →](32_application_level_caching.md)
