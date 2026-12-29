# Column-Oriented Storage

The [Row-Oriented Storage](39_storage_layout.md) chapter explained how traditional databases store data row by row — a design that suits transactions but reads unnecessary columns during analytical scans. This chapter explores **column-oriented storage**, the alternative designed for analytical workloads, and the broader landscape of OLTP and OLAP systems.

> **Note:** Several related but independent concepts are often confused:
>
> | Concept | What It Describes | Examples |
> | --- | --- | --- |
> | **Relational vs non-relational** | Data model | PostgreSQL (relational) vs MongoDB (non-relational) |
> | **OLTP vs OLAP** | Workload type | Transactions vs analytics |
> | **Row-oriented vs column-oriented** | Physical storage layout | PostgreSQL (row) vs DuckDB (column) |
> | **Single-node vs distributed** | Deployment architecture | SQLite (single-node) vs CockroachDB (distributed) |
>
> These are separate architectural dimensions, although certain combinations are more common than others. A relational database can be designed for either OLTP or OLAP — DuckDB, for example, is a fully relational database optimized for analytical workloads.

## How Column-Oriented Storage Works

In a row-oriented database, values belonging to the same row are typically stored together. In a **column-oriented** database, values are organized by column instead. Data is often divided into groups of rows — called **row groups**, **data parts**, or other engine-specific names — within which column values are stored separately in column-specific chunks or segments.

Consider the analytical query from the [Row-Oriented Storage](39_storage_layout.md#where-row-oriented-storage-struggles) chapter. In a row-oriented database, this query requires a table scan that reads pages containing both the required and unneeded columns:

```sql
-- Total salary expenditure by region
SELECT region, SUM(salary)
FROM employees
GROUP BY region;
```

A column-oriented database reads **only the `region` and `salary` columns**, skipping `id`, `name`, and every other column entirely.

<img src="../pics/storage-compare.png" alt="Row-oriented layout stores complete rows together on each page, while column-oriented layout stores each column's values separately within row groups" width="600">

### Advantages for Analytical Workloads

| Advantage | How It Helps |
| --- | --- |
| **Reduced I/O** | Only the columns a query needs are read from storage, skipping all unrelated column data. |
| **Better compression** | Values of the same type stored together tend to be similar (e.g., many repeated region names), enabling efficient compression techniques such as run-length encoding. |
| **CPU efficiency** | Contiguous same-type values are well suited to vectorized processing and SIMD CPU instructions. |
| **Parallel processing** | Independent row groups or data chunks can be processed concurrently by the execution engine. |

The trade-off is that single-row operations — frequent small inserts, updates, and full-row lookups — are often less efficient than in a row-oriented layout. Column-oriented databases perform best with batched writes and queries that scan many rows but only a few columns.

## Row-Oriented vs Column-Oriented

| Characteristic | Row-Oriented | Column-Oriented |
| --- | --- | --- |
| **Physical layout** | Values grouped by row | Values grouped by column |
| **Primary workload** | OLTP (transactional) | OLAP (analytical) |
| **Single-record retrieval** | Efficient | Less efficient |
| **Individual inserts** | Well suited | Less efficient |
| **Individual updates** | Well suited | More expensive |
| **Bulk inserts** | Supported | Well suited |
| **Large analytical scans** | Less efficient for narrow projections | Highly efficient |
| **Compression potential** | Generally lower | Generally higher |
| **Examples** | PostgreSQL, MySQL InnoDB, SQLite | DuckDB, ClickHouse, Redshift, Snowflake |

This is why the database world has two dominant storage models: **row-oriented** for transactional workloads, and **column-oriented** for analytical workloads.

## Dedicated Analytical Databases

When analytical workloads outgrow what a traditional row-oriented database can handle, organizations move to purpose-built analytical engines. These systems are designed around the columnar model and the [advantages described above](#advantages-for-analytical-workloads), often adding **massively parallel processing (MPP)** to distribute work across multiple nodes.

<img src="../pics/analytical-db.png" alt="Analytical databases categorized by deployment model: embedded, operational, and cloud data warehouses" width="600">

Although these engines expose data through tables and SQL, they vary widely in relational feature support, constraint enforcement, transaction guarantees, and row-level modification capabilities. The table below summarizes key differences:

| Feature | **Google BigQuery** | **Apache Druid** | **Amazon Redshift** | **Snowflake** | **ClickHouse** | **DuckDB** |
| --- | --- | --- | --- | --- | --- | --- |
| **SQL support** | GoogleSQL | SQL via Apache Calcite | PostgreSQL-derived SQL | SQL with extensions | ClickHouse SQL dialect | PostgreSQL-inspired SQL |
| **Data model** | Relational tables with nested types | Time-oriented datasources | Relational tables | Relational tables | Relational tables | Relational tables |
| **ACID transactions** | Yes (Snapshot Isolation) | Atomic ingestion and replacement at defined scopes | Yes (Snapshot or Serializable) | Yes (Read Committed) | Conditional insert guarantees; experimental multi-statement transactions | Yes (Snapshot Isolation) |
| **Constraint enforcement** | NOT NULL supported; keys informational | No traditional relational key enforcement | NOT NULL enforced; keys informational | NOT NULL, CHECK enforced; key enforcement on hybrid tables | CHECK supported; no PK uniqueness or FK enforcement | Standard relational constraints enforced |
| **Physical storage** | Columnar (Capacitor) | Columnar segments with indexes | Compressed columnar storage with zone maps | Columnar micro-partitions (standard tables) | Columnar MergeTree parts | Columnar row groups and segments |
| **Deployment** | Google Cloud serverless | Self-hosted or managed | AWS managed service | Cloud SaaS | Self-hosted or managed | Embedded, in-process |
| **License** | Proprietary | Apache 2.0 | Proprietary | Proprietary | Apache 2.0 | MIT |
| **Distributed execution** | Yes | Yes | Yes | Yes | Supported | No (single-node) |
| **Best suited for** | Serverless large-scale analytics | Real-time event analytics, time series | Enterprise data warehousing | Cloud data warehousing, BI, ELT | High-throughput analytics, observability | Embedded analytics, data science, Parquet queries |

---

[← Previous: Storing Binary Data](40_binary_data.md) | [Next: DuckDB →](42_duckdb.md)
