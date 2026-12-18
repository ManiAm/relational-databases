# Partitioning Example

This chapter provides a hands-on walkthrough of range and hash partitioning in PostgreSQL. For the concepts behind partitioning, see [Partitioning](30_partitioning.md).

## Connect to PostgreSQL

These examples use the PostgreSQL container from [Setting Up PostgreSQL](04_setting_up_postgresql.md). Open an interactive `psql` session:

```bash
docker exec -it pg-container psql -U postgres
```

Create a dedicated database for the examples and connect to it:

```sql
CREATE DATABASE partitioning_example;
\c partitioning_example
```

## Range Partitioning

Create a `sales` table partitioned by `sale_date`. The partition key is `sale_date` — PostgreSQL uses it to route each row to the correct partition:

```sql
CREATE TABLE sales (
    id        SERIAL,
    sale_date DATE NOT NULL,
    amount    DECIMAL(10, 2),
    PRIMARY KEY (id, sale_date)
) PARTITION BY RANGE (sale_date);

CREATE TABLE sales_2022 PARTITION OF sales
    FOR VALUES FROM ('2022-01-01') TO ('2023-01-01');

CREATE TABLE sales_2023 PARTITION OF sales
    FOR VALUES FROM ('2023-01-01') TO ('2024-01-01');

CREATE TABLE sales_2024 PARTITION OF sales
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

CREATE TABLE sales_default PARTITION OF sales DEFAULT;
```

Each partition covers one year. The `FROM` bound is inclusive and the `TO` bound is exclusive. The `DEFAULT` partition catches any rows whose `sale_date` falls outside the defined ranges.

<img src="../pics/db-view-partition.png" alt="DBeaver showing the sales table with its partitions: sales_2022, sales_2023, sales_2024, and sales_default" width="300">

> **Note:** The primary key includes `sale_date` because PostgreSQL requires the partition key to be part of any primary key or unique constraint on a partitioned table (see [Primary Keys, Unique Constraints, and Indexes](30_partitioning.md#primary-keys-unique-constraints-and-indexes)).

Insert sample data:

```sql
INSERT INTO sales (sale_date, amount) VALUES
    ('2022-12-31', 100.00),
    ('2023-07-04', 250.50),
    ('2024-01-15',  75.25),
    ('2028-09-09', 999.99);
```

Query the parent table — PostgreSQL returns rows from all partitions:

```sql
SELECT * FROM sales ORDER BY sale_date;
```

```text
 id | sale_date  | amount
----+------------+--------
  1 | 2022-12-31 | 100.00
  2 | 2023-07-04 | 250.50
  3 | 2024-01-15 |  75.25
  4 | 2028-09-09 | 999.99
(4 rows)
```

In PostgreSQL, you query a specific partition by using its table name directly:

```sql
SELECT * FROM sales_2022;
```

```text
 id | sale_date  | amount
----+------------+--------
  1 | 2022-12-31 | 100.00
(1 row)
```

The row for `2028-09-09` has no matching yearly partition, so PostgreSQL routed it to `sales_default`:

```sql
SELECT * FROM sales_default;
```

```text
 id | sale_date  | amount
----+------------+--------
  4 | 2028-09-09 | 999.99
(1 row)
```

### Partition Pruning in Action

Use `EXPLAIN` to confirm that PostgreSQL skips irrelevant partitions when the query filters on the partition key:

```sql
EXPLAIN SELECT * FROM sales WHERE sale_date = '2023-07-04';
```

```text
                                  QUERY PLAN
-------------------------------------------------------------------------------
 Bitmap Heap Scan on sales_2023 sales  (cost=15.93..26.09 rows=8 width=24)
   Recheck Cond: (sale_date = '2023-07-04'::date)
   ->  Bitmap Index Scan on sales_2023_pkey  (cost=0.00..15.93 rows=8 width=0)
         Index Cond: (sale_date = '2023-07-04'::date)
(4 rows)
```

Only `sales_2023` appears in the plan. PostgreSQL pruned the 2022, 2024, and default partitions entirely.

## Hash Partitioning

Create an `employees` table partitioned by `department_id`. The partition key is `department_id` — PostgreSQL hashes this value to decide which partition stores each row:

```sql
CREATE TABLE employees (
    id              SERIAL,
    name            VARCHAR(50),
    department_id   INT NOT NULL,
    salary          DECIMAL(10, 2),
    PRIMARY KEY (id, department_id)
) PARTITION BY HASH (department_id);

CREATE TABLE employees_p0 PARTITION OF employees
    FOR VALUES WITH (MODULUS 4, REMAINDER 0);

CREATE TABLE employees_p1 PARTITION OF employees
    FOR VALUES WITH (MODULUS 4, REMAINDER 1);

CREATE TABLE employees_p2 PARTITION OF employees
    FOR VALUES WITH (MODULUS 4, REMAINDER 2);

CREATE TABLE employees_p3 PARTITION OF employees
    FOR VALUES WITH (MODULUS 4, REMAINDER 3);
```

This creates four partitions (`employees_p0` through `employees_p3`). PostgreSQL computes a hash of `department_id` and uses the remainder after dividing by 4 to choose a partition.

Insert sample data:

```sql
INSERT INTO employees (name, department_id, salary) VALUES
    ('Alice', 1, 80000),
    ('Bob',   2, 90000),
    ('Carol', 3, 75000),
    ('Dave',  4, 88000);
```

Query the parent table:

```sql
SELECT * FROM employees ORDER BY id;
```

```text
 id | name  | department_id |  salary
----+-------+---------------+----------
  1 | Alice |             1 | 80000.00
  2 | Bob   |             2 | 90000.00
  3 | Carol |             3 | 75000.00
  4 | Dave  |             4 | 88000.00
(4 rows)
```

Query a specific partition to see which rows landed there:

```sql
SELECT * FROM employees_p0;
```

```text
 id | name  | department_id |  salary
----+-------+---------------+----------
  1 | Alice |             1 | 80000.00
(1 row)
```

The hash function determined that `department_id = 1` maps to `employees_p0`. Other values map to different partitions — the distribution depends on PostgreSQL's internal hash function, not on the numeric value of the key.

### Partition Pruning in Action

```sql
EXPLAIN SELECT * FROM employees WHERE department_id = 2;
```

```text
                                   QUERY PLAN
---------------------------------------------------------------------------------
 Bitmap Heap Scan on employees_p2 employees  (cost=7.75..13.09 rows=2 width=142)
   Recheck Cond: (department_id = 2)
   ->  Bitmap Index Scan on employees_p2_pkey  (cost=0.00..7.75 rows=2 width=0)
         Index Cond: (department_id = 2)
(4 rows)
```

PostgreSQL prunes to `employees_p2` only — the other three partitions are skipped.

## Cleanup

Drop the example database when finished:

```sql
\c postgres
DROP DATABASE partitioning_example;
```

---

[← Previous: Partitioning](30_partitioning.md) | [Next: Row-Oriented Storage in Relational Databases →](32_storage_layout.md)
