# Performance Measurement

Before optimizing a database, you need to know what is slow and why. A query that "feels slow" might be waiting on a lock, missing the buffer cache, or scanning a large table due to a missing index — each requiring a different fix. Measuring first ensures you spend effort on the actual bottleneck instead of guessing.

This chapter covers the key metrics to watch, the tools PostgreSQL provides for measurement, and how to use them in a systematic workflow. The optimization techniques themselves are covered in [Optimizing Database Performance](30_database_performance.md).

## Key Metrics

### Query Performance

How fast are queries running, and how many can the database handle?

| Metric                       | What it tells you                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------- |
| **Query execution time**     | How long individual queries take to complete                                             |
| **Throughput**               | How many queries or transactions the database handles per second                         |
| **Tail latency (p95, p99)**  | Performance experienced by the slowest requests, often hidden by averages                |
| **Row estimates vs actual**  | Whether the query planner's estimates match reality (mismatches cause poor plans)        |

**Why tail latency matters:**

An average (mean) latency of 8 ms can hide the fact that some requests take much longer. Percentile metrics reveal the full distribution:

| Percentile | Meaning                                              |
| ---------- | ---------------------------------------------------- |
| **p50**    | 50% of requests complete within this time (median)   |
| **p95**    | 95% of requests complete within this time            |
| **p99**    | 99% of requests complete within this time            |

<img src="../pics/latency.png" alt="Average latency vs tail latency" width="700">

In this example, the mean is 8 ms, but the p99 is 65 ms — meaning 1% of requests take longer than 65 ms, over 8× the average. Monitoring only the average would miss this entirely.

### Memory and I/O

Is data being served efficiently from memory, or is the database doing unnecessary disk work?

| Metric                       | What it tells you                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------- |
| **Buffer hit ratio**         | The proportion of block accesses satisfied by PostgreSQL's buffer cache                  |
| **I/O latency**              | Time spent performing or waiting for I/O operations                                      |
| **Temporary file usage**     | Whether sort or hash operations are spilling to disk when their memory budgets are exceeded |

### Table and Index Health

Are tables well-maintained and are indexes earning their keep?

| Metric                       | What it tells you                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------- |
| **Dead tuples**              | Estimated count of obsolete row versions that have not yet been reclaimed by VACUUM      |
| **Index usage**              | Whether indexes are actually being used, and how often                                   |

### Connections and Locking

Are sessions healthy, or are they blocking each other?

| Metric                       | What it tells you                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------- |
| **Lock contention**          | Whether queries are waiting on locks held by other transactions                          |
| **Connection utilization**   | Distribution of active, idle, and blocked database sessions                              |

## Setting Up

The examples throughout this document require a running PostgreSQL instance and a larger dataset than the [sample database](appendix_b_sample_database.md) from earlier chapters. See [Setting Up PostgreSQL](04_setting_up_postgresql.md) if you do not have a running instance yet.

Run the setup script to create and populate the database — an `orders` table with 10,000,000 rows and a `products` table with 10,000 rows:

```bash
python3 scripts/setup_perf_db.py                      # 10M rows — default
```

The default creates 10,000,000 orders, which is large enough to demonstrate different execution plans, parallel query execution, and the effects of memory caching and I/O. You can use a smaller dataset for faster setup:

```bash
NUM_ORDERS=1000000 python3 scripts/setup_perf_db.py   # 1M rows — faster setup, still useful for learning
NUM_ORDERS=100000 python3 scripts/setup_perf_db.py    # 100K rows — quick experimentation
```

See [Appendix C — Performance Database](appendix_c_performance_database.md) for details. Because the data is randomly generated, your output will differ from the examples shown below, but the queries and tools work the same way.

Connect to the `perf_db` database either from inside the Docker container or from the host:

```bash
# From inside the container
docker exec -it pg-container psql -U postgres -d perf_db

# Or from the host (if psql is installed locally)
psql -h localhost -p 5434 -U postgres -d perf_db
```

## Measurement Tools Overview

PostgreSQL provides measurement tools across five categories. The rest of this chapter covers each in detail.

<img src="../pics/perf-type.png" alt="Performance measurement tool categories" width="550">

## Individual Query Analysis

These tools let you measure and understand individual queries — how long they take and what the database does to execute them.

### Timing Queries with \\timing

The simplest way to measure query execution time in `psql` is the `\timing` command. It reports wall-clock time after each query:

```text
perf_db=# \timing
Timing is on.

perf_db=# SELECT count(*) FROM orders;
  count
----------
 10000000
(1 row)

Time: 168.415 ms
```

This measures wall-clock time — the total elapsed time from when the query is sent to when the result is received, including both server-side execution and result transfer. It is a quick sanity check but does not reveal *why* a query is slow.

### EXPLAIN

`EXPLAIN` shows the query planner's chosen execution plan **without running the query**. It displays estimated costs and row counts:

```sql
EXPLAIN
SELECT *
FROM orders
WHERE order_date = '2025-03-15';
```

```text
                                   QUERY PLAN
---------------------------------------------------------------------------------
 Bitmap Heap Scan on orders  (cost=58.87..15635.98 rows=4959 width=27)
   Recheck Cond: (order_date = '2025-03-15'::date)
   ->  Bitmap Index Scan on idx_order_date  (cost=0.00..57.63 rows=4959 width=0)
         Index Cond: (order_date = '2025-03-15'::date)
(4 rows)
```

Key fields:

| Field                        | Meaning                                                                                        |
| ---------------------------- | ---------------------------------------------------------------------------------------------- |
| `cost=58.87..15635.98`      | Estimated startup and total cost (in arbitrary planner units, not milliseconds)                 |
| `rows=4959`                 | Estimated number of rows the planner expects to return                                          |
| `width=27`                  | Estimated average width of each output row in bytes                                             |

An execution plan is a tree of operations — child nodes produce results that their parent nodes consume. In this example, the **Bitmap Index Scan** identifies which table blocks contain matching rows, and the **Bitmap Heap Scan** retrieves those rows from the table. This is more efficient than scanning all 10 million rows sequentially.

### EXPLAIN ANALYZE

`EXPLAIN ANALYZE` goes further — it **actually executes the query** and reports real timing, row counts, and buffer usage alongside the estimates:

```sql
EXPLAIN ANALYZE
SELECT *
FROM orders
WHERE order_date = '2025-03-15';
```

```text
                                                           QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------
 Bitmap Heap Scan on orders  (cost=58.87..15635.98 rows=4959 width=27) (actual time=1.437..17.595 rows=4919 loops=1)
   Recheck Cond: (order_date = '2025-03-15'::date)
   Heap Blocks: exact=4770
   Buffers: shared hit=829 read=3948
   ->  Bitmap Index Scan on idx_order_date (cost=0.00..57.63 rows=4959 width=0) (actual time=0.749..0.750 rows=4919 loops=1)
         Index Cond: (order_date = '2025-03-15'::date)
         Index Searches: 1
         Buffers: shared read=7
 Planning:
   Buffers: shared hit=11 read=2
 Planning Time: 0.141 ms
 Execution Time: 17.986 ms
(12 rows)
```

Additional fields from `EXPLAIN ANALYZE`:

| Field                       | Meaning                                                                                        |
| --------------------------- | ---------------------------------------------------------------------------------------------- |
| `actual time=1.437..17.595` | Measured startup and total execution time of this node in milliseconds (per-loop average)      |
| `rows=4919`                 | Actual number of output rows (per-loop average)                                                |
| `loops=1`                   | Number of times this plan node was executed                                                    |
| `Buffers: shared hit=829`   | Block accesses satisfied by PostgreSQL's shared buffer cache (includes child nodes)            |
| `Buffers: shared read=3948` | Blocks not found in shared buffers, read in from outside the cache (includes child nodes)      |
| `Planning Time`             | Time spent analyzing the query and choosing a plan                                             |
| `Execution Time`            | Time spent executing the plan (does not include result transfer to the client)                 |

In this example, the planner estimated 4,959 rows and the actual count was 4,919 — a close match, indicating good statistics.

A significant gap between estimated and actual row counts indicates a **cardinality estimation error**, which may be caused by stale or insufficient statistics, correlated columns, or limitations in the planner's estimation model. Running `ANALYZE` on the table updates the statistics the planner uses:

```sql
ANALYZE orders;
```

<img src="../pics/perf-measurement.png" alt="PostgreSQL buffer and cache layers" width="500">

> **Note:** PostgreSQL's I/O statistics do not distinguish between physical disk reads and reads satisfied by the operating system's page cache. A `shared read` means the block was not found in PostgreSQL's shared buffers, but it may have been served from the OS page cache without touching physical storage, as the diagram above illustrates.

> **Note:** Starting with PostgreSQL 18, `EXPLAIN ANALYZE` implicitly includes buffer statistics. On earlier versions, use `EXPLAIN (ANALYZE, BUFFERS)` to see buffer information. The explicit `BUFFERS` option still works on all versions.

> **Note:** `EXPLAIN ANALYZE` actually executes the query and introduces measurement overhead. For `INSERT`, `UPDATE`, or `DELETE` statements, wrap it in a transaction and roll back to avoid modifying data. Note that rolling back does not undo every side effect — for example, sequence increments are not reversed.
>
> ```sql
> BEGIN;
> EXPLAIN ANALYZE DELETE FROM orders WHERE order_date < '2020-01-01';
> ROLLBACK;
> ```

## Real-time Monitoring

These views show what the database is doing right now — active queries, lock waits, and blocking sessions.

### pg_stat_activity

This view shows the current state of every connection — what query it is running, how long it has been running, and whether it is waiting on a lock. It is the first place to look when investigating long-running queries:

```sql
SELECT
    pid,
    state,
    wait_event_type,
    wait_event,
    clock_timestamp() - query_start AS duration,
    left(query, 80) AS query
FROM pg_stat_activity
WHERE state = 'active'
    AND datname = current_database()
    AND pid <> pg_backend_pid()
ORDER BY duration DESC;
```

The query uses `clock_timestamp()` instead of `now()` for accurate duration (since `now()` returns the transaction start time), filters to the current database, and excludes its own session with `pid <> pg_backend_pid()`. An empty result set means no other queries were active at that instant — in a busy database, you would see active queries listed here.

Queries with a long `duration` are currently executing and may need investigation. A `wait_event_type` of `Lock` indicates the query is waiting for another transaction to release a lock — note that an active session is not necessarily using the CPU; it could be waiting for a lock, I/O, or another resource.

> **Note:** Use `WHERE state = 'active'` to focus on currently executing queries. The broader filter `WHERE state != 'idle'` also includes `idle in transaction` sessions, which may be relevant when investigating lock contention or connection exhaustion.

### Identifying Lock Contention

When you suspect lock contention, start by inspecting `pg_locks` to see which locks are requested but not yet granted:

```sql
SELECT
    pid,
    locktype,
    relation::regclass AS relation,
    mode,
    granted
FROM pg_locks
WHERE NOT granted;
```

An empty result set means no sessions are currently waiting for locks. When contention is present, use `pg_blocking_pids()` to identify which sessions are responsible for the blocking:

```sql
SELECT
    pid AS blocked_pid,
    pg_blocking_pids(pid) AS blocking_pids,
    wait_event,
    left(query, 60) AS query
FROM pg_stat_activity
WHERE wait_event_type = 'Lock';
```

The output shows the blocked session's `pid`, the array of `blocking_pids` holding the lock, and the blocked query. You can then inspect the blocking sessions in `pg_stat_activity` to decide whether to wait or terminate them with `pg_terminate_backend(pid)`.

## Cumulative Statistics

These views accumulate statistics over the lifetime of the database (or until explicitly reset). They contain several kinds of values:

- **Cumulative counters** — totals that only grow, such as `xact_commit`, `seq_scan`, and `blks_hit`. To determine recent activity, compare two snapshots taken at different times.
- **Current-state values** — point-in-time readings, such as `numbackends` (current connection count).
- **Estimated values** — approximate figures maintained by the system, such as `n_live_tup` and `n_dead_tup`.
- **Timestamps** — when an event last occurred, such as `last_autovacuum`.

Note that cumulative statistics may lag slightly behind ongoing activity.

### pg_stat_database

This view provides database-level statistics for transactions, buffer cache activity, temporary files, and deadlocks:

```sql
SELECT
    datname,
    numbackends,
    xact_commit,
    xact_rollback,
    round(
        100.0 * blks_hit /
        NULLIF(blks_hit + blks_read, 0),
        2
    ) AS buffer_hit_ratio_pct,
    temp_files,
    pg_size_pretty(temp_bytes) AS temp_size,
    deadlocks
FROM pg_stat_database
WHERE datname = current_database();
```

Sample output:

```text
 datname | numbackends | xact_commit | xact_rollback | buffer_hit_ratio_pct | temp_files | temp_size | deadlocks
---------+-------------+-------------+---------------+----------------------+------------+-----------+-----------
 perf_db |           1 |         135 |             1 |                98.75 |         10 | 1032 MB   |         0
(1 row)
```

| Field                  | What it tells you                                                                        |
| ---------------------- | ---------------------------------------------------------------------------------------- |
| `numbackends`          | Current number of connections to this database                                           |
| `xact_commit`          | Total committed transactions since the last statistics reset                             |
| `xact_rollback`        | Total rolled-back transactions — a high ratio to commits may indicate application errors |
| `buffer_hit_ratio_pct` | Percentage of block accesses served from PostgreSQL's buffer cache                       |
| `temp_files`           | Number of temporary files created for sort or hash operations that exceeded their memory budget |
| `deadlocks`            | Number of detected deadlocks — should be zero or very low in a healthy database          |

Guidance on key values:

- **Low `buffer_hit_ratio_pct`** — May indicate a large working set, scan-heavy queries, or insufficient cache size. Interpret alongside your workload characteristics and I/O statistics before adjusting `shared_buffers`.

- **High `temp_files`** — Sorts or hash joins are spilling to disk. Investigate the execution plans of the offending queries before increasing `work_mem`, which applies per operation, not per connection.

### pg_stat_user_tables

This view shows table-level activity — how many sequential scans vs index scans a table receives, and how many dead tuples have accumulated:

```sql
SELECT
    relname AS table_name,
    seq_scan,
    idx_scan,
    n_live_tup AS live_rows,
    n_dead_tup AS dead_rows,
    last_autovacuum
FROM pg_stat_user_tables
ORDER BY seq_scan DESC
LIMIT 10;
```

Sample output:

```text
 table_name | seq_scan | idx_scan | live_rows | dead_rows | last_autovacuum
------------+----------+----------+-----------+-----------+-----------------
 orders     |       11 |        1 |   9999884 |         0 |
 products   |        3 |        0 |     10000 |         0 |
(2 rows)
```

Things to watch:

- **High `seq_scan` with low `idx_scan`** — Sequential scans are frequent on this table. Examine the execution plans for queries against it to determine whether indexes could improve performance. Sequential scans are not necessarily a problem — they may be optimal for small tables or queries that retrieve a large proportion of rows.

- **High `n_dead_tup`** — The table has accumulated many dead row versions from updates and deletes. `VACUUM` reclaims this space for reuse. `VACUUM FULL` rewrites and compacts the table, potentially returning disk space to the OS, but requires an exclusive lock. If `last_autovacuum` is also stale, autovacuum may not be keeping up with the workload — investigate the autovacuum configuration and table activity. (A table that receives few updates or deletes may legitimately have an old `last_autovacuum` timestamp.)

> **Note:** `n_dead_tup` is an *estimated* count of dead tuples, not a direct measurement of table bloat. For more detailed information about dead tuples and free space within a table, see the [`pgstattuple`](https://www.postgresql.org/docs/current/pgstattuple.html) extension.

### pg_stat_user_indexes

This view shows how often each index is used:

```sql
SELECT
    indexrelname AS index_name,
    relname AS table_name,
    idx_scan AS index_scans,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
ORDER BY idx_scan ASC
LIMIT 10;
```

Sample output:

```text
   index_name    | table_name | index_scans | index_size
-----------------+------------+-------------+------------
 orders_pkey     | orders     |           0 | 214 MB
 products_pkey   | products   |           0 | 240 kB
 idx_customer_id | orders     |           0 | 68 MB
 idx_category_id | products   |           0 | 88 kB
 idx_order_date  | orders     |           1 | 67 MB
(5 rows)
```

Indexes with consistently low scan counts over a representative monitoring period are candidates for review. Note that `idx_scan` counts the number of index scans initiated, not the number of queries — a single query with a nested-loop join can trigger many index scans. Before removing an index, verify that it is not required for primary key or unique constraint enforcement, and that it is not used by infrequent but critical queries (such as periodic reporting workloads).

### pg_stat_statements

The `pg_stat_statements` extension collects aggregated execution statistics for SQL statements. It groups structurally equivalent queries and maintains a configurable number of statement entries (controlled by `pg_stat_statements.max`). It is the most important tool for identifying slow queries in a production database.

Enable it by adding to `postgresql.conf`:

```text
shared_preload_libraries = 'pg_stat_statements'
```

This change requires a **PostgreSQL restart** (not just a configuration reload), because the extension allocates shared memory during server startup.

After restarting, create the extension in the database where you want to access the statistics:

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

After the database has been running and processing queries, you can find the queries with the highest cumulative execution time:

```sql
SELECT
    calls,
    round(total_exec_time::numeric, 2) AS total_ms,
    round(mean_exec_time::numeric, 2) AS avg_ms,
    round(max_exec_time::numeric, 2) AS max_ms,
    round(
        100 * total_exec_time::numeric /
        NULLIF(sum(total_exec_time) OVER (), 0)::numeric,
        2
    ) AS pct,
    query
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY total_exec_time DESC
LIMIT 10;
```

Sample output:

```text
 calls | total_ms | avg_ms | max_ms |  pct  |                              query
-------+----------+--------+--------+-------+------------------------------------------------------------------
     1 |   370.04 | 370.04 | 370.04 | 54.33 | SELECT count(*) FROM orders
     1 |   264.25 | 264.25 | 264.25 | 38.79 | SELECT avg(total_amount) FROM orders WHERE status = $1
     2 |     1.99 |   1.00 |   1.41 |  0.29 | SELECT * FROM orders WHERE order_date = $1 LIMIT $2
     3 |     1.30 |   0.43 |   0.82 |  0.19 | SELECT count(*) FROM orders WHERE customer_id = $1
     1 |     0.59 |   0.59 |   0.59 |  0.09 | SELECT * FROM orders WHERE order_date BETWEEN $1 AND $2 LIMIT $3
     2 |     0.56 |   0.28 |   0.55 |  0.08 | SELECT * FROM products WHERE category_id = $1 LIMIT $2
```

This tells you that `SELECT count(*) FROM orders` accounts for 54% of the cumulative execution time — counting all visible rows in a 10-million-row table is expensive regardless of the execution plan chosen. It ran only once, but that single execution dominated the workload. Meanwhile, `customer_id` lookups ran 3 times but each was fast (0.43 ms average), so their total impact is small. In a production database with thousands of calls, a frequently executed fast query can accumulate more total time than an infrequently executed slow query.

> **Note:** `pg_stat_statements` normalizes queries by replacing literal values with `$1`, `$2`, etc. Each entry is identified by a combination of database, user, query identifier, and whether it is a top-level statement — so the same query run by different users is tracked separately. Statistics are collected across all databases; the `WHERE dbid = ...` filter restricts results to the current database.

To reset the statistics:

```sql
SELECT pg_stat_statements_reset();
```

> **Note:** `pg_stat_statements_reset()` without arguments resets statistics across the entire PostgreSQL instance, not just the current database. Avoid casually resetting in production — the accumulated data represents a valuable history of query performance over time.

## Server-side Logging

PostgreSQL can log queries that exceed a time threshold. This captures slow queries in production without requiring `pg_stat_statements`. Add to `postgresql.conf`:

```text
log_min_duration_statement = 500ms  # Log statements taking 500 ms or longer
```

After reloading the configuration (`SELECT pg_reload_conf();`), any query taking 500 ms or longer is written to the PostgreSQL log with its full text and execution time. In a Docker-based setup, view the logs with:

```bash
docker logs --tail 100 pg-container
```

## Workload Benchmarking

**pgbench** is a benchmarking tool that ships with PostgreSQL. It runs a configurable workload against the database and reports throughput and latency statistics.

> **Note:** Use a dedicated benchmark environment. The initialization step drops and recreates pgbench tables, and benchmark workloads can interfere with production traffic. The examples below use a separate `mydb` database for pgbench's standard tables, keeping them isolated from the `perf_db` performance database.

### Initializing pgbench

First, create a separate database for pgbench if it does not already exist:

```bash
docker exec pg-container psql -U postgres -c "CREATE DATABASE mydb;"
```

Then initialize the benchmark tables (`pgbench_accounts`, `pgbench_branches`, `pgbench_tellers`, and `pgbench_history`). Since `pgbench` ships with the PostgreSQL server, run it from inside the Docker container:

```bash
docker exec pg-container pgbench -i -s 10 -U postgres mydb
```

`-s 10` sets the scale factor to 10, creating 1,000,000 rows in `pgbench_accounts` (100,000 per scale factor).

### Running a Benchmark

Run the default TPC-B-like workload — inspired by the TPC-B benchmark, it simulates simple banking transactions (debits, credits, and balance updates) but is not an official TPC-B implementation — for 60 seconds with 4 concurrent clients:

```bash
docker exec pg-container pgbench -c 4 -j 2 -T 60 -U postgres mydb
```

| Flag   | Meaning                                     |
| ------ | ------------------------------------------- |
| `-c 4` | Number of concurrent client connections      |
| `-j 2` | Number of worker threads                     |
| `-T 60`| Duration of the test in seconds              |

Sample output:

```text
pgbench (19.0 (Debian 19.0-2.pgdg13+1))
starting vacuum...end.
transaction type: <builtin: TPC-B (sort of)>
scaling factor: 10
query mode: simple
number of clients: 4
number of threads: 2
maximum number of tries: 1
duration: 60 s
number of transactions actually processed: 104638
number of failed transactions: 0 (0.000%)
latency average = 2.295 ms
initial connection time = 4.987 ms
tps = 1742.628996 (without initial connection time)
```

Key results:

- **tps (transactions per second)** — The primary throughput metric. Compare before and after an optimization to measure its impact.
- **latency average** — Mean time per transaction.

When comparing benchmark runs, keep the data, concurrency, workload, cache conditions, and database configuration consistent across runs.

### Custom Benchmarks

You can benchmark specific queries by writing a pgbench script. Use the `\set` command with `random()` to generate random parameter values for each iteration:

```sql
-- bench_orders.sql
\set random_id random(1, 100000)
SELECT * FROM orders WHERE customer_id = :random_id;
```

Copy the script into the container and run it:

```bash
docker cp bench_orders.sql pg-container:/tmp/bench_orders.sql
docker exec pg-container pgbench -n -f /tmp/bench_orders.sql -c 4 -T 30 -U postgres perf_db
```

The `-n` flag skips pgbench's automatic pre-benchmark vacuum of its standard tables, which do not exist in `perf_db`. A new random `customer_id` between 1 and 100,000 is generated for each execution of the script, simulating a realistic read workload. Make sure the range corresponds to actual values in your dataset.

## Measurement Workflow

A practical step-by-step process for diagnosing a performance problem:

**1. Establish a baseline.** Before changing anything, measure the current state — query latency, throughput (`tps` from `pgbench`), and buffer hit ratio (`pg_stat_database`). This gives you a point of comparison after optimization.

**2. Identify the bottleneck.** Check `pg_stat_statements` for queries with the highest cumulative execution time, or enable slow query logging to capture them in production. Check `pg_stat_activity` and `pg_blocking_pids()` for lock contention.

**3. Analyze the cause.** Run `EXPLAIN ANALYZE` on the slow query. Look for:
- Sequential scans on large tables — examine whether an index could help
- Large gaps between estimated and actual row counts — may indicate stale statistics or a cardinality estimation problem
- High `shared read` counts — data is not in PostgreSQL's buffer cache (may still be in the OS page cache)
- High dead tuple counts in `pg_stat_user_tables` — may need `VACUUM`
- Unused indexes in `pg_stat_user_indexes` — adding write overhead without benefiting reads

**4. Apply one optimization.** Based on the evidence, apply a single change — create an index, rewrite the query, run `ANALYZE`, adjust a configuration parameter, or run `VACUUM`. Changing one variable at a time makes it possible to attribute any improvement to a specific change. See [Optimizing Database Performance](30_database_performance.md).

**5. Measure again.** Re-run `EXPLAIN ANALYZE` and compare. If benchmarking throughput, re-run `pgbench` with the same parameters and compare the `tps` result. Repeat under comparable conditions (same data, same concurrency, same cache state).

**6. Compare results.** Confirm the optimization improved the target metric without introducing regressions elsewhere. Check both throughput and latency — an optimization that improves average latency but increases tail latency may not be a net win.

---

[← Previous: SQLAlchemy with PostgreSQL](28_sqlalchemy_example.md) | [Next: Optimizing Database Performance →](30_database_performance.md)
