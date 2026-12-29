# DuckDB

> **In brief:** DuckDB is an embedded, in-process analytical database — often described as "the SQLite of analytics." It requires no server, runs inside your application, and is optimized for fast analytical queries on columnar data.

The [previous chapter](41_column_oriented_storage.md) introduced column-oriented storage and the landscape of analytical databases. This chapter focuses on **DuckDB** — an embedded OLAP database that brings columnar analytics to a single process with no external infrastructure to set up or manage.

## Core Characteristics

| Characteristic | Description |
| --- | --- |
| **Embedded (in-process)** | No server to install or manage. DuckDB runs as a library inside your application (Python, R, Java, Node.js) or as a standalone CLI binary. |
| **Column-oriented storage** | Data is stored by column rather than by row, enabling efficient analytical scans. See [Column-Oriented Storage](41_column_oriented_storage.md) for details. |
| **Vectorized execution** | Queries process data in batches (called vectors) rather than one row at a time. This reduces per-row overhead and improves CPU cache utilization. |
| **Parallel execution** | Uses multiple CPU cores within a single process to accelerate analytical queries. |
| **Rich SQL support** | PostgreSQL-inspired SQL dialect supporting joins, window functions, CTEs, transactions, constraints, and advanced analytical operations. |
| **ACID transactions** | Provides atomicity, consistency, isolation, and durability for both in-memory and persistent databases. |
| **Flexible persistence** | Can operate as an in-memory database (data lost on exit) or store data in a persistent file. |

## DuckDB vs SQLite

DuckDB and SQLite share the same deployment model — embedded, serverless, single-file — but are optimized for opposite workloads:

| Aspect | SQLite | DuckDB |
| --- | --- | --- |
| **Primary workload** | OLTP (transactional) | OLAP (analytical) |
| **Storage layout** | Row-oriented | Column-oriented |
| **Execution model** | Row-at-a-time, bytecode VM | Vectorized batch execution |
| **Query parallelism** | Primarily single-threaded | Multithreaded |
| **Optimized for** | Point lookups and small transactions | Scans, aggregations, joins, and bulk operations |
| **Direct Parquet querying** | Not built in | Supported natively |
| **Typical use** | Mobile apps, desktop software, IoT | Data analytics, ETL, data science |

Both databases support in-memory and file-based persistence, ACID transactions, and require no external server.

> DuckDB is to data analytics what SQLite is to applications.

## Key Features

### Direct File Querying

DuckDB can query external data files — including Parquet, CSV, and JSON — directly, without first importing them into database tables. Through extensions, it also supports open table formats such as Apache Iceberg and Delta Lake.

This means you can run SQL against files on disk as if they were database tables, which is especially useful for quick exploration and one-off analysis.

### In-Memory Data Integration

DuckDB integrates directly with Pandas, Polars, NumPy, and Apache Arrow, allowing you to query in-memory data structures with SQL — no import step required. When the data format is compatible (e.g., Apache Arrow), DuckDB can access it without copying, which reduces memory usage and speeds up queries.

### Processing Datasets Larger Than Memory

DuckDB can handle datasets that exceed available RAM by temporarily writing intermediate results to disk. This allows analytical workloads to run on machines with limited memory, although very complex queries with large intermediate states may still encounter memory constraints.

## Limitations

| Limitation | Details |
| --- | --- |
| **Not designed for OLTP** | Optimized for analytical queries and bulk operations, not frequent small transactions or single-row lookups. |
| **Single-writer per file** | A persistent database file supports read-write access from one process at a time. Multiple threads within that process can perform concurrent operations. |
| **Single-node only** | The embedded engine does not distribute query execution across multiple machines. |
| **Shared resources** | Because DuckDB runs inside your application process, analytical queries consume the application's CPU and memory. |

## Common Use Cases

| Use Case | Example |
| --- | --- |
| **Local data analysis** | Exploring and aggregating large datasets on a laptop using SQL instead of Pandas |
| **ETL/ELT pipelines** | Reading raw CSV files, transforming with SQL, and writing compressed Parquet output |
| **Serverless functions** | Running fast analytics inside AWS Lambda or other short-lived environments |
| **Data science** | Querying Parquet files and joining with in-memory DataFrames in a Jupyter notebook |

## Getting Started

### Installation

```bash
pip install duckdb pandas
```

> **Note:** The `pandas` package is needed for `.fetchdf()` used in the examples below. If you prefer to skip the Pandas dependency, use `.fetchall()` instead to retrieve results as plain Python lists.

### In-Memory and Persistent Databases

```python
import duckdb

# In-memory database (data is lost when the process exits)
con = duckdb.connect()

# Persistent database (data is saved to a file on disk)
con = duckdb.connect("mydb.duckdb")
```

### Querying External Files

One of DuckDB's most powerful features is querying files directly without loading them into tables first:

```python
import duckdb

# Query a CSV file directly
duckdb.sql("SELECT count(*) FROM 'my_data.csv'").show()

# Query multiple Parquet files using a glob pattern
duckdb.sql("""
    SELECT * FROM read_parquet('logs/*.parquet')
    WHERE level = 'ERROR'
""").show()
```

### Loading Data into a Table

For repeated queries, loading data into a persistent table avoids re-reading files each time:

```python
import duckdb

with duckdb.connect("mydb.duckdb") as con:
    # Load Parquet files into a persistent table
    con.execute("""
        CREATE OR REPLACE TABLE sales AS
        SELECT * FROM read_parquet('sales/*.parquet')
    """)

    # Run an analytical query on the table
    result = con.execute("""
        SELECT region, SUM(amount) AS total_sales
        FROM sales
        GROUP BY region
    """).fetchdf()

    print(result)
```

---

[← Previous: Column-Oriented Storage](41_column_oriented_storage.md) | [Next: Database Migrations →](43_database_migrations.md)
