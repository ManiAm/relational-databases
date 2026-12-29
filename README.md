# Relational Databases

A ground-up walkthrough of relational databases and SQL using PostgreSQL — data modeling, the SQL language, querying, database programming, Python access, and how databases perform, scale, and serve analytical workloads.

## Databases and Data Modeling

| # | Topic | Description |
| -- | --- | --- |
| 01 | [Database](docs/01_database.md) | What a database and a DBMS are, and how the major relational systems compare |
| 02 | [Database Connectivity](docs/02_database_connectivity.md) | Drivers, connection strings, and how applications talk to a database |
| 03 | [Choosing an RDBMS](docs/03_choosing_rdbms.md) | Comparing relational databases and selecting PostgreSQL for this guide |
| 04 | [Setting Up PostgreSQL](docs/04_setting_up_postgresql.md) | Running PostgreSQL in Docker, connecting from the host, Python, and GUI tools |
| 05 | [Relational Database Concepts](docs/05_relational_database_concepts.md) | Tables, keys, relationships, and entity-relationship diagrams |

## The SQL Language

| # | Topic | Description |
| -- | --- | --- |
| 06 | [SQL (Structured Query Language)](docs/06_sql.md) | SQL standards, terminology, statements, clauses, and how commands are written |
| 07 | [SQL Data Types](docs/07_sql_data_types.md) | How core and specialized types differ across database systems |

## Defining and Manipulating Data

| # | Topic | Description |
| -- | --- | --- |
| 08 | [SQL Data Definition Language (DDL)](docs/08_sql_ddl.md) | Creating and altering tables, constraints, and cross-database schema differences |
| 09 | [SQL Data Manipulation Language (DML)](docs/09_sql_dml.md) | `INSERT`, `UPDATE`, `DELETE`, defaults, auto-generated values, and constraint enforcement |

## Querying Data

| # | Topic | Description |
| -- | --- | --- |
| 10 | [SQL Data Query Language (DQL)](docs/10_sql_dql.md) | The sample schema and `SELECT`, including `DISTINCT`, `LIMIT`, and comments |
| 11 | [Sorting Retrieved Data](docs/11_sorting_retrieved_data.md) | `ORDER BY` on one column or several |
| 12 | [Filtering Data](docs/12_filtering_data.md) | `WHERE`, comparison operators, `AND` / `OR` / `NOT`, `IN`, `BETWEEN`, and `NULL` |
| 13 | [Wildcard Filtering](docs/13_wildcard_filtering.md) | `LIKE` patterns with `%` and `_` |
| 14 | [Creating Calculated Fields](docs/14_calculated_fields.md) | Concatenation and arithmetic expressions in `SELECT` |
| 15 | [Data Manipulation Functions](docs/15_data_manipulation_functions.md) | Text, numeric, and date functions |
| 16 | [Grouping Data](docs/16_grouping_data.md) | Aggregate functions, `GROUP BY`, and `HAVING` |
| 17 | [Joining Tables](docs/17_joining_tables.md) | Inner, outer, cross, self, and natural joins |
| 18 | [Subqueries](docs/18_subqueries.md) | Nested queries used for filtering and calculation |
| 19 | [Combining Queries](docs/19_combining_queries.md) | `UNION` and combining multiple `SELECT` results |

## Database Programming

| # | Topic | Description |
| -- | --- | --- |
| 20 | [Using Views](docs/20_views.md) | Virtual tables built from stored queries |
| 21 | [Stored Routines](docs/21_stored_procedures.md) | Functions, procedures, parameters, and loops |
| 22 | [Triggers](docs/22_triggers.md) | Automatic actions on insert, update, and delete events |
| 23 | [Transaction Processing](docs/23_transactions.md) | ACID, commit and rollback, savepoints, and isolation levels |
| 24 | [Concurrency & WAL](docs/24_concurrency_and_wal.md) | Concurrency control (MVCC) and write-ahead logging (WAL) |
| 25 | [Using Cursors](docs/25_cursors.md) | Cursor lifecycle, SQL-level and PL/pgSQL cursors, FOR loops, and scroll directions |

## Python and SQLAlchemy

| # | Topic | Description |
| -- | --- | --- |
| 26 | [Python Database Access](docs/26_python_database_access.md) | Using Psycopg directly — CRUD operations, parameterized queries, transactions, and error handling |
| 27 | [SQLAlchemy and ORM](docs/27_python_sqlalchemy.md) | ORM concepts, abstraction layers, and the SQLAlchemy toolkit |
| 28 | [SQLAlchemy with PostgreSQL](docs/28_sqlalchemy_example.md) | Hands-on example: models, CRUD, and Core usage |

## Performance

| # | Topic | Description |
| -- | --- | --- |
| 29 | [Performance Measurement](docs/29_performance_measurement.md) | Key metrics, PostgreSQL diagnostic views, EXPLAIN, pgbench, and measurement workflow |
| 30 | [Optimizing Database Performance](docs/30_database_performance.md) | Query plans, caching, connection pooling, and other techniques |
| 31 | [Indexing](docs/31_indexing.md) | B-tree indexes, composite indexes, EXPLAIN, and indexing trade-offs |
| 32 | [Application-Level Caching](docs/32_application_level_caching.md) | Cache-aside with Redis, invalidation strategies, stampede prevention, and what to cache |
| 33 | [Partitioning](docs/33_partitioning.md) | Partition pruning, range/list/hash strategies, and when to partition |
| 34 | [Partitioning Example](docs/34_partitioning_example.md) | Range and hash partitioning in PostgreSQL |

## Scaling & High Availability

| # | Topic | Description |
| -- | --- | --- |
| 35 | [Database Scaling](docs/35_database_scaling.md) | Vertical scaling versus horizontal scaling |
| 36 | [Database Replication](docs/36_database_replication.md) | Single-primary and multi-primary replication |
| 37 | [Sharding](docs/37_sharding.md) | Distributing data across multiple database instances, with a Citus deep-dive |
| 38 | [Distributed SQL](docs/38_distributed_sql.md) | Distributed SQL (NewSQL), CockroachDB architecture, Pebble and LSM-tree storage, Raft consensus, and comparison with traditional relational databases |

## Storage Internals

| # | Topic | Description |
| -- | --- | --- |
| 39 | [Row-Oriented Storage in Relational Databases](docs/39_storage_layout.md) | Row-oriented storage, pages, tuples, and why this layout suits transactions but not analytics |
| 40 | [Storing Binary Data](docs/40_binary_data.md) | Binary data, BLOBs, and storage strategies — relational databases, filesystems, and object storage |

## Analytical Workloads

| # | Topic | Description |
| -- | --- | --- |
| 41 | [Column-Oriented Storage](docs/41_column_oriented_storage.md) | OLTP vs OLAP workloads, HTAP, and dedicated analytical databases |
| 42 | [DuckDB](docs/42_duckdb.md) | Embedded, columnar analytics in-process |

## Schema Evolution

| # | Topic | Description |
| -- | --- | --- |
| 43 | [Database Migrations](docs/43_database_migrations.md) | Schema migration tools, versioned up/down scripts, cross-DBMS migration, and zero-downtime strategies |

## Appendices

| # | Topic | Description |
| -- | --- | --- |
| A | [Normalization](docs/appendix_a_normalization.md) | Normal forms and database design |
| B | [Sample Database](docs/appendix_b_sample_database.md) | The small toy-store dataset used in Chapters 10–28 |
| C | [Performance Database](docs/appendix_c_performance_database.md) | The larger dataset (10M orders, 10K products) used in the Performance chapters |
