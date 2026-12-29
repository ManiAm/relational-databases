# Optimizing Database Performance

This document covers common techniques for improving the performance of relational databases. The focus is on approaches that apply within a single database instance — scaling across multiple instances is covered in [Database Scaling](35_database_scaling.md).

| Technique              | Description                                                                |
| ---------------------- | -------------------------------------------------------------------------- |
| **Indexing**           | Create indexes on frequently queried columns to speed up lookups           |
| **Query optimization** | Analyze and rewrite queries to minimize execution time                     |
| **Caching**            | Store frequently accessed data in memory to reduce database load           |
| **Connection pooling** | Reuse database connections to avoid per-request connection overhead        |
| **Partitioning**       | Split large tables into smaller partitions to improve query and maintenance performance |
| **Denormalization**    | Store redundant data to reduce joins and speed up read-heavy queries       |

## Measure Before Optimizing

Before applying any optimization, establish a baseline and identify the actual bottleneck. Optimizing without measurement risks spending effort on the wrong problem. For a detailed guide on what to measure, which PostgreSQL tools to use, and how to benchmark, see [Performance Measurement](29_performance_measurement.md).

## Indexing

An **index** is a data structure that the database maintains alongside a table to speed up data retrieval. Without an index, the database must perform a **sequential scan** — reading every row to find matches. With an appropriate index, the database can jump directly to the relevant rows, reducing lookup time from O(N) to O(log N).

Key indexing concepts include B-tree indexes, primary key indexes, composite indexes, the leftmost prefix rule, and trade-offs around write overhead and storage cost. For a full explanation with examples, see [Indexing](31_indexing.md).

## Query Optimization

The examples in this section use two tables — `departments` and `employees`:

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

**Caching** stores frequently accessed data in faster-access storage, typically memory, to avoid redundant computation or retrieval. In the context of database performance, caching operates at two main levels:

**Database-level caching** is managed internally by the database engine. For example, PostgreSQL maintains **shared buffers** — an area of RAM that caches database pages so that repeated accesses to cached pages do not require physical disk I/O. This level of caching is automatic and requires no application code.

**Application-level caching** is managed by the application and can take two forms:

- **In-process cache** — data is stored in the application's own memory (e.g., Python's `functools.lru_cache` or Java Caffeine). This provides low-latency access but is local to a single process and is not shared across application instances.

- **External cache** — data is stored in a separate caching service such as [Redis](https://redis.io/) or [Memcached](https://memcached.org/). This allows multiple application instances to share cached data and is widely used to reduce database load at scale.

<img src="../pics/caching.png" alt="Caching taxonomy: application-level (in-process and external) and database-level (internal cache)" width="500">

One of the main challenges with application-level caching is **cache invalidation** — keeping cached data consistent with the underlying database when data changes. For a detailed guide — including caching patterns, cache-aside implementation, invalidation strategies, stampede prevention, and when to cache — see [Application-Level Caching](32_application_level_caching.md).

## Connection Pooling

Opening a new database connection for every request is expensive — it involves TCP handshake, authentication, and resource allocation on the server. **Connection pooling** maintains a pool of reusable connections, allowing requests to borrow an existing connection instead of creating a new one. For a detailed explanation of how connection pooling works, see [Connection Pooling](02_database_connectivity.md#connection-pooling).

## Partitioning

**Partitioning** divides a large table into smaller, more manageable pieces called **partitions**. Each partition holds a subset of the table's rows, but the database presents them as a single logical table to the application.

Partitioning improves performance in two main ways:

- **Partition pruning** — when a query filters on the partition key, the database scans only the relevant partitions instead of the entire table.
- **Maintenance efficiency** — operations like `VACUUM`, backups, and data archival can target individual partitions rather than the full table.

For a detailed explanation of partitioning strategies (range, list, hash), syntax, and best practices, see [Partitioning](33_partitioning.md).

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

[← Previous: Performance Measurement](29_performance_measurement.md) | [Next: Indexing →](31_indexing.md)
