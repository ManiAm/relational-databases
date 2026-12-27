# Performance Database

The examples in [Performance Measurement](29_performance_measurement.md) and [Optimizing Database Performance](30_database_performance.md) use a larger dataset than the [sample database](appendix_b_sample_database.md) from the earlier chapters. Performance differences are difficult to observe with only a handful of rows — the tables below provide enough data for `EXPLAIN ANALYZE`, `pg_stat_statements`, and `pgbench` to produce meaningful results.

## Tables

The database has two tables:

- **`orders`** — 10,000,000 rows (default). Each order has an auto-generated `id`, a `customer_id` (1–100,000), an `order_date` (spanning 2020-01-01 to 2025-06-30), a `total_amount`, and a `status` (`completed` or `pending`).

- **`products`** — 10,000 rows (default). Each product has an auto-generated `id`, a `name`, a `category_id` (1–50), and a `price`.

## Data Distribution

The `orders` table provides several levels of selectivity, which is useful for demonstrating why PostgreSQL chooses different execution plans depending on how many rows match:

| Filter                       | Approximate matches | Selectivity |
| ---------------------------- | ------------------- | ----------- |
| `id = 42`                    | 1                   | 0.0001%     |
| `customer_id = 42`           | ~10                 | 0.001%      |
| `order_date = '2024-01-01'`  | ~498                | 0.05%       |
| `status = 'pending'`         | ~100,000            | 10%         |
| `status = 'completed'`       | ~900,000            | 90%         |

Exact counts vary with the generated data.

## Indexes

The script creates the following indexes after inserting data:

| Index              | Table      | Column        |
| ------------------ | ---------- | ------------- |
| `idx_order_date`   | `orders`   | `order_date`  |
| `idx_customer_id`  | `orders`   | `customer_id` |
| `idx_category_id`  | `products` | `category_id` |

The `status`, `total_amount`, and `price` columns are intentionally left unindexed so you can practice creating indexes and comparing before-and-after performance.

## Reproducibility

The script calls `setseed(0.42)` before generating data, so re-running it on the same PostgreSQL version produces the same dataset. Results may differ across PostgreSQL versions or platforms due to changes in the random number generator.

## Setting Up

A Python script ([setup_perf_db.py](../scripts/setup_perf_db.py)) creates the database, generates all data server-side using `generate_series`, creates indexes, and runs `VACUUM ANALYZE`. Before running it, make sure you have a PostgreSQL instance running (see [Setting Up PostgreSQL](04_setting_up_postgresql.md)):

```bash
pip install psycopg2-binary   # only needed once
python3 scripts/setup_perf_db.py
```

The script creates a database called `perf_db`. By default it connects to `127.0.0.1:5434` as user `postgres`. To change the connection settings, set environment variables before running:

```bash
PGHOST=localhost PGPORT=5434 PGUSER=myuser PGPASSWORD=mypass \
    python3 scripts/setup_perf_db.py
```

### Adjusting Dataset Size

The default is 10,000,000 orders and 10,000 products. You can use a smaller dataset for faster setup:

```bash
NUM_ORDERS=1000000 python3 scripts/setup_perf_db.py   # 1M rows — faster setup, still useful for learning
NUM_ORDERS=100000 python3 scripts/setup_perf_db.py    # 100K rows — quick experimentation
```

### Connecting

After the script finishes, connect to the database:

```bash
psql -h 127.0.0.1 -p 5434 -U postgres -d perf_db
```

Verify the data:

```sql
SELECT count(*) FROM orders;
--  10000000

SELECT count(*) FROM products;
--  10000
```

The script can be re-run to reset the database to its original state. It drops and recreates both tables each time.

> **Note:** Because the data is randomly generated, row counts in `EXPLAIN ANALYZE` output will not match the illustrative examples in the documentation exactly. The queries and tools work the same way.
