#!/usr/bin/env python3
"""
Set up the performance measurement database used in the Performance chapters.

Creates an 'orders' table and a 'products' table with configurable row counts,
along with indexes. The larger dataset makes performance differences visible
when using EXPLAIN ANALYZE, pg_stat_statements, and pgbench.

Usage:
    python3 scripts/setup_perf_db.py

Configuration — edit the defaults below, or override with environment variables:

    export PGHOST=127.0.0.1
    export PGPORT=5434
    export PGUSER=postgres
    export PGPASSWORD=mysecretpassword
    export PGDATABASE=perf_db

Dataset size (default: 10,000,000 orders + 10,000 products):

    export NUM_ORDERS=100000     # quick experimentation
    export NUM_ORDERS=1000000    # faster setup, still useful for learning
"""

import os
import sys
import time

# ── Connection settings (edit here or set env vars) ──────────────────────────
DB_HOST     = os.environ.get("PGHOST",     "127.0.0.1")
DB_PORT     = os.environ.get("PGPORT",     "5434")
DB_USER     = os.environ.get("PGUSER",     "postgres")
DB_PASSWORD = os.environ.get("PGPASSWORD", "mysecretpassword")
DB_NAME     = os.environ.get("PGDATABASE", "perf_db")

NUM_ORDERS   = int(os.environ.get("NUM_ORDERS",   "10000000"))
NUM_PRODUCTS = int(os.environ.get("NUM_PRODUCTS",  "10000"))
# ─────────────────────────────────────────────────────────────────────────────

TABLES = ["orders", "products"]

SCHEMA_SQL = """
CREATE TABLE orders (
    id           SERIAL        PRIMARY KEY,
    customer_id  INTEGER       NOT NULL,
    order_date   DATE          NOT NULL,
    total_amount NUMERIC(10,2) NOT NULL,
    status       VARCHAR(20)   NOT NULL DEFAULT 'completed'
);

CREATE TABLE products (
    id          SERIAL        PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    category_id INTEGER       NOT NULL,
    price       NUMERIC(10,2) NOT NULL
);
"""

# {num_orders} and {num_products} are substituted safely in main() — both
# are validated integers, not user-supplied strings.
#
# random(min, max) for integer arguments requires PostgreSQL 17+.
# round(random() * ...) is used for NUMERIC columns (no numeric overload).
# setseed() makes the generated data reproducible within the same PG version.
DATA_SQL_TEMPLATE = """
-- orders: {num_orders} rows
--   customer_id : 1 – 100,000
--   order_date  : 2020-01-01 – 2025-06-30 (~2,007 days)
--   total_amount: 5.00 – 505.00
--   status      : 90% 'completed', 10% 'pending'
INSERT INTO orders (customer_id, order_date, total_amount, status)
SELECT
    random(1, 100000),
    DATE '2020-01-01' + random(0, 2007),
    round((random() * 500 + 5)::numeric, 2),
    CASE WHEN random() < 0.9 THEN 'completed' ELSE 'pending' END
FROM generate_series(1, {num_orders});

-- products: {num_products} rows
--   category_id : 1 – 50
--   price       : 1.00 – 101.00
INSERT INTO products (name, category_id, price)
SELECT
    'Product ' || gs,
    random(1, 50),
    round((random() * 100 + 1)::numeric, 2)
FROM generate_series(1, {num_products}) AS gs;
"""

INDEX_SQL = """
CREATE INDEX idx_order_date  ON orders (order_date);
CREATE INDEX idx_customer_id ON orders (customer_id);
CREATE INDEX idx_category_id ON products (category_id);
"""


def connect(dbname):
    """Open a connection with autocommit enabled."""
    import psycopg2
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=dbname,
    )
    conn.autocommit = True
    return conn


def ensure_database():
    """Create the target database if it doesn't already exist."""
    from psycopg2 import sql

    print(f"Ensuring database '{DB_NAME}' exists ...")
    conn = connect("postgres")
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (DB_NAME,))
    if cur.fetchone():
        print(f"  database '{DB_NAME}' already exists")
    else:
        cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME)))
        print(f"  created database '{DB_NAME}'")
    cur.close()
    conn.close()


def main():
    try:
        import psycopg2  # noqa: F401
    except ImportError:
        print("psycopg2 is not installed. Install it with:")
        print("  pip install psycopg2-binary")
        sys.exit(1)

    print(f"Connecting to PostgreSQL at {DB_HOST}:{DB_PORT} as {DB_USER} ...")
    try:
        ensure_database()
        conn = connect(DB_NAME)
        cur = conn.cursor()
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

    # 1. Drop existing tables
    print("Dropping existing tables (if any) ...")
    for table in TABLES:
        cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE;")
        print(f"  dropped {table}")

    # 2. Create tables
    print("Creating tables ...")
    cur.execute(SCHEMA_SQL)
    print("  tables created")

    # 3. Seed the random number generator for reproducibility
    cur.execute("SELECT setseed(0.42);")

    # 4. Insert data (server-side generation with generate_series)
    data_sql = DATA_SQL_TEMPLATE.format(
        num_orders=NUM_ORDERS, num_products=NUM_PRODUCTS
    )
    print(f"Generating data ({NUM_ORDERS:,} orders + {NUM_PRODUCTS:,} products) ...")
    start = time.perf_counter()
    cur.execute(data_sql)
    elapsed = time.perf_counter() - start
    print(f"  data inserted in {elapsed:.1f}s")

    # 5. Create indexes
    print("Creating indexes ...")
    start = time.perf_counter()
    cur.execute(INDEX_SQL)
    elapsed = time.perf_counter() - start
    print(f"  indexes created in {elapsed:.1f}s")

    # 6. VACUUM ANALYZE — updates planner statistics and the visibility map
    #    (the visibility map is needed for index-only scans)
    print("Running VACUUM ANALYZE ...")
    cur.execute("VACUUM ANALYZE orders;")
    cur.execute("VACUUM ANALYZE products;")
    print("  statistics updated")

    # 7. Verify row counts
    print("\nVerification — row counts:")
    for table in TABLES:
        cur.execute(f"SELECT count(*) FROM {table};")
        count = cur.fetchone()[0]
        print(f"  {table:15s} {count:>10,} rows")

    cur.close()
    conn.close()
    print(f"\nDone! Connect with: psql -h {DB_HOST} -p {DB_PORT} -U {DB_USER} -d {DB_NAME}")


if __name__ == "__main__":
    main()
