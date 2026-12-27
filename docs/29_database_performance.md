# Optimizing Database Performance

This document covers common techniques for improving the performance of relational databases. The focus is on approaches that apply within a single database instance — scaling across multiple instances is covered in [Database Scaling](33_database_scaling.md).

| Technique              | Description                                                                |
| ---------------------- | -------------------------------------------------------------------------- |
| **Indexing**           | Create indexes on frequently queried columns to speed up lookups           |
| **Query optimization** | Analyze and rewrite queries to minimize execution time                     |
| **Caching**            | Store frequently accessed data in memory to reduce database load           |
| **Connection pooling** | Reuse database connections to avoid per-request connection overhead        |
| **Partitioning**       | Split large tables into smaller partitions to improve query and maintenance performance |
| **Denormalization**    | Store redundant data to reduce joins and speed up read-heavy queries       |

## Measure Before Optimizing

Before applying any optimization, establish a baseline and identify the actual bottleneck. Optimizing without measurement risks spending effort on the wrong problem. For a detailed guide on what to measure, which PostgreSQL tools to use, and how to benchmark, see [Performance Measurement](28_performance_measurement.md).

## Example Schema

The examples throughout this chapter use two tables — `departments` and `employees`:

```sql
CREATE TABLE departments (
    id INT PRIMARY KEY,
    name VARCHAR(50),
    region VARCHAR(50)
);

CREATE TABLE employees (
    id INT PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    email VARCHAR(100),
    age INT,
    department_id INT,
    FOREIGN KEY (department_id) REFERENCES departments(id),
    salary DECIMAL(10, 2)
);
```

**departments** (3 rows)

| id | name        | region        |
|----|-------------|---------------|
| 1  | Engineering | North America |
| 2  | Marketing   | North America |
| 3  | Sales       | Europe        |

**employees** (5 rows)

| id | first_name | last_name | email               | age | department_id | salary   |
|----|------------|-----------|---------------------|-----|---------------|----------|
| 1  | Alice      | Brown     | alice@example.com   | 30  | 1             | 80000.00 |
| 2  | Bob        | Smith     | bob@example.com     | 35  | 2             | 90000.00 |
| 3  | Charlie    | Doe       | charlie@example.com | 28  | 3             | 75000.00 |
| 4  | John       | Lee       | john@example.com    | 40  | 1             | 95000.00 |
| 5  | Diana      | Clark     | diana@example.com   | 32  | 2             | 85000.00 |

## Indexing

An **index** is a data structure that the database maintains alongside a table to speed up data retrieval. Without an index, the database must perform a **sequential scan** — reading every row in the table to find matches. With an index, the database can jump directly to the relevant rows, much like a book index lets you jump to a specific page instead of reading cover to cover.

### How Indexes Work

Most relational databases use **B-tree** (balanced tree) indexes by default. A B-tree keeps data sorted in a hierarchical structure that supports lookups, range scans, and ordering efficiently.

| Operation                      | Simplified complexity |
| ------------------------------ | --------------------- |
| Full table scan                | O(N)                  |
| B-tree point lookup            | O(log N)              |
| B-tree range scan (K matches)  | O(log N + K)          |

These are simplified costs for in-memory operations. Actual performance also depends on disk I/O, row retrieval from the table, and other factors.

### Primary Key Indexes

Primary keys are automatically indexed in most relational databases. Queries that filter on the primary key can use this index to locate matching rows efficiently:

```sql
SELECT *
FROM employees
WHERE id = 101;
```

Even with millions of rows, this query can run efficiently because the database can use the primary key index rather than scanning the entire table.

### Creating an Index

Non-key columns such as `first_name` are not indexed by default. A query filtering on `first_name` may require scanning every row:

```sql
SELECT *
FROM employees
WHERE first_name = 'John';
```

To speed up this query, create an index:

```sql
CREATE INDEX idx_first_name ON employees(first_name);
```

After creating the index, the database can use it to locate matching rows without scanning the entire table.

### Verifying Index Usage with EXPLAIN

Use `EXPLAIN` to view the estimated execution plan for a query without running it. `EXPLAIN ANALYZE` goes further — it executes the query and reports actual timing and row counts alongside the estimates:

| Command                        | Description                                                       |
| ------------------------------ | ----------------------------------------------------------------- |
| `EXPLAIN`                      | Shows the estimated execution plan without executing the query    |
| `EXPLAIN ANALYZE`              | Executes the query and reports actual execution statistics        |
| `EXPLAIN (ANALYZE, BUFFERS)`   | Additionally reports buffer usage to help analyze I/O behavior    |

```sql
EXPLAIN
SELECT *
FROM employees
WHERE first_name = 'John';
```

With only 5 rows in the table, PostgreSQL performs a sequential scan both before and after creating the index:

```text
                         QUERY PLAN
------------------------------------------------------------
 Seq Scan on employees  (cost=0.00..1.06 rows=1 width=482)
   Filter: ((first_name)::text = 'John'::text)
```

`Seq Scan` indicates that every row is examined. For a 5-row table this is effectively instant, but for large tables it becomes the slowest approach. PostgreSQL chose `Seq Scan` even with the index because the table is so small that scanning it is cheaper than using the index.

On a larger table, the same query would produce an `Index Scan` — the database uses the index to jump directly to matching rows instead of examining every one:

```text
                                    QUERY PLAN
----------------------------------------------------------------------------------
 Index Scan using idx_first_name on employees  (cost=0.13..8.15 rows=1 width=482)
   Index Cond: ((first_name)::text = 'John'::text)
```

> **Note:** The query planner considers table size, data distribution, and cost estimates when choosing between a sequential scan and an index scan. It may choose a sequential scan even when an index exists — for example, on very small tables or when the query matches a large proportion of rows — because it estimates that scanning the table is cheaper than using the index.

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

Composite B-tree indexes generally follow the **leftmost prefix rule** — they are most efficient when query conditions include the leading columns of the index. A query filtering only on a non-leading column is generally less efficient:

```sql
-- Generally less efficient: does not constrain the leading column (first_name)
SELECT *
FROM employees
WHERE age = 30;
```

> **Note:** Some database systems support optimizations such as index skip scans that can make non-leading column queries more efficient under certain conditions.

### Indexing Considerations

Indexes are not free. Keep the following trade-offs in mind:

- **Write overhead** — Inserts, updates, and deletes may require additional index maintenance, increasing write overhead. Tables with many indexes may see slower write performance.

- **Storage cost** — Index data can occupy significant disk space, especially on large tables with multiple indexes.

- **Low-cardinality columns** — Indexes on columns with few distinct values may be less beneficial, particularly when queries match a large proportion of the table. However, low cardinality alone does not make an index useless — for example, a `status` column where 99% of rows are `'completed'` and 1% are `'pending'` can benefit significantly from an index when searching for `'pending'` records.

- **Sorting** — An appropriate index can satisfy an `ORDER BY` clause without an additional sorting operation, which can improve performance for queries that sort by specific columns.

## Query Optimization

### Batch Inserts

Inserting rows one at a time means a separate round trip to the database for each statement:

```sql
INSERT INTO employees (id, first_name, last_name, department_id, salary)
VALUES (1, 'Alice', 'Brown', 1, 80000.00);

INSERT INTO employees (id, first_name, last_name, department_id, salary)
VALUES (2, 'Bob', 'Smith', 2, 90000.00);

INSERT INTO employees (id, first_name, last_name, department_id, salary)
VALUES (3, 'Charlie', 'Doe', 3, 75000.00);
```

Combining the rows into a single `INSERT` reduces the number of network round trips and allows the database to process them more efficiently:

```sql
INSERT INTO employees (id, first_name, last_name, department_id, salary)
VALUES
    (1, 'Alice', 'Brown', 1, 80000.00),
    (2, 'Bob', 'Smith', 2, 90000.00),
    (3, 'Charlie', 'Doe', 3, 75000.00);
```

The benefits grow with the number of rows — batch inserts of hundreds or thousands of rows can be orders of magnitude faster than individual statements.

> **Note:** For very large data imports, database-specific bulk-loading mechanisms — such as PostgreSQL's [`COPY`](https://www.postgresql.org/docs/current/sql-copy.html) command — provide significantly better performance than regular `INSERT` statements.

### Select Only Required Columns

Avoid `SELECT *` when only specific columns are needed. Fetching unnecessary columns increases memory usage, network transfer, and can prevent the database from using a covering index.

```sql
-- Fetches all columns unnecessarily
SELECT *
FROM employees
WHERE department_id = 1;

-- Fetches only the needed columns
SELECT first_name, last_name, email
FROM employees
WHERE department_id = 1;
```

### Joins vs Subqueries

Joins and subqueries can often express similar operations. Modern optimizers may produce similar execution plans for both:

```sql
-- Subquery approach
SELECT first_name, last_name
FROM employees
WHERE department_id = (SELECT id FROM departments WHERE name = 'IT');

-- JOIN approach
SELECT e.first_name, e.last_name
FROM employees AS e
JOIN departments AS d ON e.department_id = d.id
WHERE d.name = 'IT';
```

> **Note:** These two queries are not always equivalent. The scalar subquery raises an error if multiple departments match the condition, while the join returns rows for all matching departments. They produce the same result only when the subquery returns at most one row.

Neither form is inherently faster. Use `EXPLAIN` or `EXPLAIN ANALYZE` to compare execution plans when performance matters. Choose the form that best expresses the intended operation.

### EXISTS vs IN

`EXISTS` and `IN` both check for the presence of matching rows in a subquery. Modern query optimizers (PostgreSQL, MySQL 8+) can often generate equivalent execution plans for both:

```sql
-- Using IN
SELECT * FROM employees
WHERE department_id IN (SELECT id FROM departments WHERE region = 'North America');

-- Using EXISTS
SELECT *
FROM employees AS e
WHERE EXISTS (SELECT 1 FROM departments AS d WHERE d.id = e.department_id AND d.region = 'North America');
```

Choose based on readability and intended semantics, and compare execution plans when performance matters.

> **Note:** Be particularly careful with `NOT IN` and `NOT EXISTS`, as their behavior differs when `NULL` values are present. `NOT IN` returns no rows if the subquery result contains any `NULL`, while `NOT EXISTS` is unaffected by `NULL` values.


## Caching

**Caching** stores frequently accessed data in memory to avoid redundant computation or retrieval. It operates at two levels:

| Level                         | Purpose                                                            |
| ----------------------------- | ------------------------------------------------------------------ |
| **Database-level caching**    | Caches data pages and internal structures to reduce disk I/O       |
| **Application-level caching** | Caches query results or computed data to reduce database requests  |

Database-level caching is managed internally by the database engine (e.g., PostgreSQL's shared buffers). Application-level caching uses an external in-memory data store such as [Redis](https://redis.io/) or [Memcached](https://memcached.org/), and typically follows the **cache-aside** pattern:

1. **Cache hit** — The requested data is found in the cache and returned immediately.
2. **Cache miss** — The data is not in the cache. The application queries the database, returns the result, and stores it for future requests.

<img src="../pics/DB-Cache.png" alt="segment" width="700">

The main challenge with caching is **cache invalidation** — ensuring the cache reflects current data when the database changes. Common strategies include:

- **Time-to-live (TTL)** — Cached entries expire after a fixed duration. This limits how long stale data can persist, but does not guarantee immediate consistency after a database update.
- **Explicit invalidation** — The application removes or updates specific cache keys when the underlying data changes.

## Connection Pooling

Opening a new database connection for every request is expensive — it involves TCP handshake, authentication, and resource allocation on the server. **Connection pooling** maintains a pool of reusable connections, allowing requests to borrow an existing connection instead of creating a new one. For a detailed explanation of how connection pooling works, see [Connection Pooling](02_database_connectivity.md#connection-pooling).

## Partitioning

**Partitioning** divides a large table into smaller, more manageable pieces called **partitions**. Each partition holds a subset of the table's rows, but the database presents them as a single logical table to the application.

Partitioning improves performance in two main ways:

- **Partition pruning** — when a query filters on the partition key, the database scans only the relevant partitions instead of the entire table.
- **Maintenance efficiency** — operations like `VACUUM`, backups, and data archival can target individual partitions rather than the full table.

For a detailed explanation of partitioning strategies (range, list, hash), syntax, and best practices, see [Partitioning](30_partitioning.md).

## Denormalization

**Denormalization** is the deliberate introduction of redundant data into a schema to reduce the number of joins required for read-heavy queries. While [normalization](appendix_a_normalization.md) organizes tables to eliminate redundancy and protect data integrity, denormalization trades some of that integrity for faster reads. Common denormalization techniques include:

- **Adding a precomputed column** — store a value that would otherwise require a join or aggregation (e.g., adding `department_name` directly to the `employees` table).
- **Summary tables** — maintain precomputed aggregates (e.g., total sales per region) that are refreshed periodically.

Denormalization is best applied selectively — start with a normalized schema and denormalize only where measured performance requirements justify the added complexity. For a full comparison of normalization and denormalization, see [Appendix A — Normalization](appendix_a_normalization.md#normalization-vs-denormalization).

## Other Techniques

The techniques above are the most common starting points. Other approaches covered elsewhere in this series include:

| Technique                | Description                                                                                    | Reference                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Materialized views       | Store precomputed query results to accelerate repeated reads, with a refresh and storage cost  | [Views — Materialized Views](20_views.md#materialized-views)                                  |
| Proper data types        | Use the smallest appropriate data type to reduce storage and I/O                               | [SQL Data Types](07_sql_data_types.md)                                                        |
| VACUUM                   | Reclaim space occupied by dead row versions for reuse                                          | [PostgreSQL documentation](https://www.postgresql.org/docs/current/routine-vacuuming.html)    |
| ANALYZE                  | Update table statistics used by the query optimizer                                            | [PostgreSQL documentation](https://www.postgresql.org/docs/current/sql-analyze.html)          |
| Transaction optimization | Keep transactions short, reduce lock contention, and acquire locks in a consistent order       | [Transactions](23_transactions.md)                                                            |

---

[← Previous: Performance Measurement](28_performance_measurement.md) | [Next: Partitioning →](30_partitioning.md)
