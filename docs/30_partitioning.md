# Partitioning

As tables grow to millions or billions of rows, even well-indexed queries can slow down. Indexes become larger, maintenance operations take longer, and storage management becomes harder. **Partitioning** addresses this by splitting a single large table into smaller, physically separate pieces called **partitions**, while presenting them as one logical table to the application.

The database engine manages partitions transparently — applications query, insert, and update the parent table with ordinary SQL. The engine routes each row to the correct partition based on the **partition key**, which is one or more columns that determine where a row belongs.

<img src="../pics/postgres-paritioning.png" alt="Application sends SQL to a partitioned parent table, which routes rows to physical partitions based on the partition key" width="700">

> **Note:** The examples in this chapter use PostgreSQL declarative partitioning, where the parent table stores no rows of its own — all data lives in the partitions.

## Why Partition?

| Benefit                   | Explanation                                                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------------------------------- |
| **Faster queries**        | The query planner can skip partitions that cannot contain matching rows (see [Partition Pruning](#partition-pruning)) |
| **Easier maintenance**    | Old data can be removed by dropping an entire partition instead of deleting rows one by one                   |
| **Smaller indexes**       | Each partition has its own indexes, so a pruned query works with smaller index structures                     |
| **Targeted maintenance**  | Tasks such as `VACUUM` and `REINDEX` can run on one partition at a time                                       |

## Partitioning Strategies

PostgreSQL provides three partitioning methods. Choose the one that best matches how the data is queried and maintained.

| Strategy  | How rows are assigned                                                         | Best for                                                               |
| --------- | ----------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| **Range** | Partition key falls within a contiguous range                                 | Dates, timestamps, sequential IDs, and other ordered values            |
| **List**  | Partition key matches a discrete value listed for that partition              | Regions, status codes, product categories, and other finite categories |
| **Hash**  | Hash of the partition key maps to one of a chosen number of partitions        | Point lookups when the goal is to spread rows evenly across partitions |

A partition can itself be partitioned — a technique called **sub-partitioning** (covered [below](#sub-partitioning)).

<img src="../pics/partitioning.png" alt="Range, list, and hash partitioning" width="500">

### Range Partitioning

Range partitioning is the most common strategy for time-series data. Each row is routed to the partition whose defined range includes the row's partition-key value.

```sql
CREATE TABLE orders (
    id          SERIAL,
    order_date  DATE NOT NULL,
    customer_id INT,
    amount      DECIMAL(10, 2)
) PARTITION BY RANGE (order_date);

CREATE TABLE orders_2024 PARTITION OF orders
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

CREATE TABLE orders_2025 PARTITION OF orders
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

CREATE TABLE orders_2026 PARTITION OF orders
    FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');
```

The partition key here is `order_date`. PostgreSQL uses it to decide which partition stores each row. The `FROM` bound is inclusive and the `TO` bound is exclusive. A row with `order_date = '2024-12-31'` is stored in `orders_2024`. A row with `order_date = '2025-01-01'` is stored in `orders_2025`.

Insert a few rows to see the routing:

```sql
INSERT INTO orders (order_date, customer_id, amount) VALUES
    ('2024-06-10', 10, 15.00),
    ('2024-12-31', 11, 25.00),
    ('2025-01-01', 12, 35.00),
    ('2025-03-15', 42, 45.00),
    ('2025-11-20', 42, 55.00),
    ('2026-02-01', 13, 65.00);
```

Applications still query `orders`. PostgreSQL reads from the matching partitions automatically:

```sql
SELECT * FROM orders WHERE order_date = '2025-03-15';
```

This example has no default partition, so PostgreSQL rejects any row whose `order_date` falls outside 2024–2026. Create the next range before that data arrives — for example, add an `orders_2027` partition before inserting dates in 2027.

A range-partitioned table can also define a `DEFAULT` partition that catches rows not matched by any existing range:

```sql
CREATE TABLE orders_default PARTITION OF orders DEFAULT;
```

> **Note:** The [Partition Pruning](#partition-pruning) examples later in this chapter omit the default partition so the query plans are limited to the three yearly partitions.

### List Partitioning

List partitioning routes each row to a partition based on an exact match against a predefined set of values. In PostgreSQL, a list partition key must be a single column or expression.

```sql
CREATE TABLE customers (
    id      SERIAL,
    name    VARCHAR(100),
    region  VARCHAR(20) NOT NULL
) PARTITION BY LIST (region);

CREATE TABLE customers_americas PARTITION OF customers
    FOR VALUES IN ('US', 'CA', 'BR', 'MX');

CREATE TABLE customers_europe PARTITION OF customers
    FOR VALUES IN ('UK', 'DE', 'FR', 'ES');

CREATE TABLE customers_apac PARTITION OF customers
    FOR VALUES IN ('JP', 'AU', 'IN', 'SG');
```

The partition key here is `region`. PostgreSQL matches each row's `region` value against the lists to choose a partition. Each value belongs to exactly one partition. Inserting a row whose `region` is not listed in any partition produces an error, unless the table has a `DEFAULT` partition.

### Hash Partitioning

Hash partitioning distributes rows across a fixed number of partitions by applying a hash function to the partition key. This strategy is useful when the data has no natural range or category to split on.

```sql
CREATE TABLE sessions (
    id      SERIAL,
    user_id INT NOT NULL,
    data    JSONB
) PARTITION BY HASH (user_id);

CREATE TABLE sessions_p0 PARTITION OF sessions
    FOR VALUES WITH (MODULUS 4, REMAINDER 0);

CREATE TABLE sessions_p1 PARTITION OF sessions
    FOR VALUES WITH (MODULUS 4, REMAINDER 1);

CREATE TABLE sessions_p2 PARTITION OF sessions
    FOR VALUES WITH (MODULUS 4, REMAINDER 2);

CREATE TABLE sessions_p3 PARTITION OF sessions
    FOR VALUES WITH (MODULUS 4, REMAINDER 3);
```

The partition key here is `user_id`. PostgreSQL computes a hash of `user_id` and uses the remainder after dividing by 4 to choose `sessions_p0` through `sessions_p3`. Hash partitioning spreads rows evenly when partition-key values are diverse. If one `user_id` accounts for most rows, that key's partition will be larger than the others. Hash partitioned tables cannot have a `DEFAULT` partition.

### Sub-partitioning

A partition can itself be partitioned using any of the three strategies. This is useful when a single partitioning method is not enough — for example, range partitioning by date, then hash partitioning each date range by customer ID:

```sql
CREATE TABLE events (
    id          INT,
    event_date  DATE NOT NULL,
    customer_id INT NOT NULL
) PARTITION BY RANGE (event_date);

CREATE TABLE events_2025 PARTITION OF events
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01')
    PARTITION BY HASH (customer_id);

CREATE TABLE events_2025_p0 PARTITION OF events_2025
    FOR VALUES WITH (MODULUS 2, REMAINDER 0);

CREATE TABLE events_2025_p1 PARTITION OF events_2025
    FOR VALUES WITH (MODULUS 2, REMAINDER 1);
```

This example has two partition keys: `event_date` at the top level (range) and `customer_id` at the sub-partition level (hash). Rows inserted into `events` are first routed by `event_date`, then by `customer_id`. Use sub-partitioning sparingly — each additional level multiplies the total number of partitions, which increases planning overhead.

## Partition Pruning

**Partition pruning** is a query optimization where the planner skips partitions whose bounds rule out every matching row. PostgreSQL can prune at planning time and, in some cases, at execution time. Pruning uses partition bounds and works without an index on the partition key.

Using the range-partitioned `orders` table from the previous section (without a default partition):

```sql
EXPLAIN SELECT * FROM orders WHERE order_date = '2025-03-15';
```

```text
                             QUERY PLAN
--------------------------------------------------------------------
 Seq Scan on orders_2025 orders  (cost=0.00..28.12 rows=7 width=28)
   Filter: (order_date = '2025-03-15'::date)
```

Only `orders_2025` appears in the plan. The 2024 and 2026 partitions are pruned — PostgreSQL skips them entirely.

A query that filters only on a non-partition-key column cannot benefit from pruning:

```sql
EXPLAIN SELECT * FROM orders WHERE customer_id = 42;
```

```text
                                 QUERY PLAN
----------------------------------------------------------------------------
 Append  (cost=0.00..84.48 rows=21 width=28)
   ->  Seq Scan on orders_2024 orders_1  (cost=0.00..28.12 rows=7 width=28)
         Filter: (customer_id = 42)
   ->  Seq Scan on orders_2025 orders_2  (cost=0.00..28.12 rows=7 width=28)
         Filter: (customer_id = 42)
   ->  Seq Scan on orders_2026 orders_3  (cost=0.00..28.12 rows=7 width=28)
         Filter: (customer_id = 42)
```

The `Append` node means PostgreSQL combines results from every partition. An index on `customer_id` can speed up the scan inside each partition, but the planner still considers all partitions.

> **Note:** These plans come from the small sample table above. Exact costs and row estimates vary with PostgreSQL version, configuration, and table statistics. On a large table, pruning has a much greater impact — a query for one year of data can skip every other year entirely.

## Primary Keys, Unique Constraints, and Indexes

In PostgreSQL, a `PRIMARY KEY` or `UNIQUE` constraint on a partitioned table **must include every partition-key column**. This is because uniqueness is enforced within each partition separately, not across partitions. The constraint also requires a partition key made of plain columns — a partition key that uses an expression cannot have a parent-level `PRIMARY KEY` or `UNIQUE` constraint.

For the `orders` table, this primary key is valid:

```sql
PRIMARY KEY (id, order_date)
```

This guarantees that the combination of `id` and `order_date` is unique. The same `id` can appear with different `order_date` values. `PRIMARY KEY (id)` alone is rejected because `order_date` is missing from the constraint. The same rule applies to list and hash partitioning: a primary key on `customers` must include `region`, and a primary key on `sessions` must include `user_id`.

For sub-partitioned tables, the constraint must include partition-key columns from every level. For the `events` table:

```sql
PRIMARY KEY (id, event_date, customer_id)
```

Create indexes on the parent table. PostgreSQL automatically creates a matching index on each existing partition and on any partitions added later:

```sql
CREATE INDEX idx_orders_customer_id ON orders (customer_id);
```

## When to Partition

Partitioning adds complexity. PostgreSQL handles large, well-indexed tables effectively with ordinary indexes alone. Consider partitioning when queries or maintenance would benefit from working on a subset of the data:

| Scenario                                                                   | Recommendation                                                          |
| -------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Large table whose queries usually filter on a time range or category       | Consider partitioning on that column                                    |
| Queries frequently scan the entire table regardless of filters             | Partition pruning offers little benefit — focus on indexing first        |
| Old data needs to be dropped regularly (data retention)                    | Range partitioning — drop the partition instead of deleting rows        |
| Table is small (thousands of rows)                                         | Use an ordinary table with indexes                                      |
| Indexes are large and frequently accessed data no longer fits in cache     | Partitioning may improve performance                                    |
| Rows need to be spread by a specific key with point lookups on that key    | Consider hash partitioning — measure before adopting                    |

### Drawbacks of Partitioning

- Query planning can take longer when many partitions exist.
- Each partition adds memory overhead for sessions that touch it.
- Partition management adds operational work, such as creating future ranges and dropping old ones.
- Primary keys and unique constraints must include the partition-key columns.
- Queries that touch many partitions can be slower than the same query on a single table.

> **Takeaway:** Start with proper indexing (see [Optimizing Database Performance](29_database_performance.md)). Consider partitioning when the table is large enough that index maintenance, query performance, or data lifecycle management becomes a bottleneck.

For a hands-on walkthrough with range and hash partitioning examples, see [Partitioning Example](31_partitioning_example.md).

---

[← Previous: Optimizing Database Performance](29_database_performance.md) | [Next: Partitioning Example →](31_partitioning_example.md)
