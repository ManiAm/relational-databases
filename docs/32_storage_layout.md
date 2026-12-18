# Row-Oriented Storage in Relational Databases

Every SQL query — whether it reads one row or scans a million — ultimately depends on how the database engine stores data on disk. This chapter explains the row-oriented storage layout used by traditional relational databases, why it was designed the way it was, and what that design means for different types of workloads.

> **Note:** This chapter uses PostgreSQL's default heap storage engine to illustrate the physical storage and operation of a traditional row-oriented relational database. Other database engines may use different page layouts, indexing structures, and concurrency mechanisms. Key differences are called out where relevant.

## From Logical Tables to Physical Storage

In PostgreSQL's default storage engine, table data is organized into an unordered collection of fixed-size **pages** (also called **blocks**). These pages form the table's **heap**, which is physically stored in one or more files on disk — a small table may fit in a single file, while larger tables are divided into file segments (typically 1 GB each).

> **Note:** Not all row-oriented databases use heap storage. MySQL InnoDB, for example, stores table rows in the leaf pages of a **clustered index** (a B-tree ordered by primary key) rather than in an unordered heap.

### The Heap

A heap is simply the collection of all pages that belong to a table. Rows are not stored in any guaranteed order within the heap — they go wherever there is free space. (PostgreSQL's `CLUSTER` command can physically reorder rows once according to an index, but the ordering is not maintained as new rows are inserted.)

### Pages

A **page** is the fundamental unit of table and index storage. During normal table and index access, the database transfers data between disk and its in-memory **buffer cache** in units of pages — it never reads a single row directly from disk. In PostgreSQL, each page is **8 KB** by default (MySQL InnoDB uses 16 KB pages). Not every operation causes physical disk I/O — pages that have been recently accessed may already be cached in the buffer cache.

As you insert more rows, the database allocates additional pages to hold them.

### Inside a Page

The diagram below shows how PostgreSQL organizes a table's data — from the heap level down to the internal layout of a single page:

<img src="../pics/heap.png" alt="PostgreSQL heap structure: a table heap contains multiple 8 KB pages, and each page contains a header, item pointers, free space, and tuples" width="600">

Each page has the following structure, from top to bottom:

- **Page Header** (24 bytes) — Fixed-size metadata about the page, including pointers to the start of free space and the start of tuple data.
- **Item Pointers** (4 bytes each) — A small array of entries that point to the tuples stored in the page. New item pointers are appended **downward** from the top.
- **Free Space** — The unallocated gap in the middle of the page, between the item pointers above and the tuples below.
- **Tuples** — The actual row data, stored at the bottom of the page. Each **tuple** is the physical representation of a row version — it contains the row's column values (or references to externally stored values), a tuple header with **MVCC** (Multi-Version Concurrency Control) metadata, and an optional null bitmap. Under MVCC, multiple tuple versions of the same logical row may coexist. New tuples are added **upward** from the bottom.

As rows are inserted, item pointers grow downward and tuples grow upward until the free space in the middle is used up and the page is full.

> **Note:** This page layout is specific to PostgreSQL — other databases organize pages differently — but the core idea of fixed-size pages containing row data is shared by all traditional row-oriented systems.

> **Note:** PostgreSQL uses a mechanism called **TOAST** (The Oversized-Attribute Storage Technique) to compress or store large column values outside the main tuple. As a result, reading one heap page does not necessarily retrieve every value of a row — large values may require additional I/O from a separate TOAST table.

## Row-Oriented Storage

Traditional general-purpose relational databases — PostgreSQL, MySQL, Oracle, SQL Server, SQLite, MariaDB — primarily use **row-oriented storage**. In this layout, the column values belonging to a row are generally stored together within the same page, although large values may be stored separately (as with PostgreSQL's TOAST mechanism described above).

When a heap page is loaded into the buffer cache, the database can access the tuples stored on that page, including their inline column values:

```
Heap page contents (conceptual):

  [ id=1, name='Alice', region='East',  salary=500  ]   ← Row 1
  [ id=2, name='Bob',   region='West',  salary=750  ]   ← Row 2
  [ id=3, name='Carol', region='East',  salary=620  ]   ← Row 3
  [ id=4, name='Dave',  region='North', salary=480  ]   ← Row 4
```

Because a row's inline column values are stored together, retrieving a complete row from a single heap page is efficient.

### Why Row-Oriented?

This design was not arbitrary. When these databases were created (from the late 1970s through the 2000s), the dominant workload was **transactional** — applications that process many small, fast operations throughout the day:

- An e-commerce site **looking up a customer** by ID
- A banking system **inserting a new transaction**
- A mobile app **updating a user profile**

These operations typically work with **complete rows** or small subsets of a row's columns. Row-oriented storage makes this efficient because a single page access retrieves all columns of the target row, whether the operation needs every column or just a few.

### How Common Operations Work

Let's trace how the database handles typical operations on a row-oriented layout.

#### Reading a Single Row (Point Lookup)

```sql
SELECT * FROM employees WHERE id = 42;
```

1. The database traverses the primary key's **B-tree index** to find a matching **tuple identifier** (TID) for `id = 42`. A TID consists of a heap block number and an item pointer index within that block — it tells the database exactly where to find the row.
2. Using the TID, the database accesses the corresponding **heap page** and follows the item pointer to the target tuple.
3. It checks the tuple's **visibility** under MVCC (to ensure the row is visible to the current transaction).
4. It returns the requested column values — all columns are already present in the tuple.

This is efficient because only a small number of pages need to be accessed, and many of them may already be cached in the **buffer cache**.

<img src="../pics/reading-row.png" alt="Point lookup: the database traverses the B-tree index to find the TID, then accesses the corresponding heap page to retrieve the row" width="550">

> **Note:** MySQL InnoDB works differently: its **clustered primary key index** stores the row data directly in the index leaf pages, so a primary key lookup does not require a separate heap access.

#### Inserting a Row

```sql
INSERT INTO employees (id, name, region, salary)
VALUES (5, 'Eve', 'South', 580);
```

1. The database finds a page with sufficient free space (using the **free space map** in PostgreSQL).
2. The new tuple is written into a page in the **buffer cache**.
3. The relevant **indexes** are updated to reference the new tuple.
4. **WAL** (write-ahead log) records describing the heap and index changes are generated.
5. The WAL records are flushed to durable storage **before** the corresponding modified data pages are written to disk.

This is the core WAL guarantee: the log records are always persisted before the corresponding data changes, ensuring durability even if the system crashes. The modified data pages themselves do not need to be flushed at transaction commit — PostgreSQL only requires that the commit WAL record is durable before acknowledging a successful commit. See [Concurrency & WAL](24_concurrency_and_wal.md) for details.

Because all columns are written together as a single tuple, inserts are efficient.

#### Updating a Row

```sql
UPDATE employees SET salary = 600 WHERE id = 42;
```

In PostgreSQL (which uses MVCC), an update creates a **new tuple version** containing the updated values. The previous version may remain visible to transactions with older snapshots until it can safely be reclaimed by **page pruning** (which happens during normal operations) or **VACUUM**. The new tuple still contains all columns — even the ones that did not change — stored contiguously in a page.

> **Note:** PostgreSQL supports an optimization called **HOT (Heap-Only Tuple)** updates. When sufficient space exists on the same heap page and the update does not affect any indexed columns, PostgreSQL can create the new tuple version without adding new index entries — reducing both I/O and index bloat.

> **Note:** Other databases handle updates differently. MySQL InnoDB modifies the row in place and stores the old version in an **undo log**. Oracle similarly uses undo segments. The key point is the same: the row (all columns) is the fundamental unit of storage.

#### Deleting a Row

```sql
DELETE FROM employees WHERE id = 42;
```

In PostgreSQL, deletion records the deleting transaction's ID in the tuple's `xmax` field. Once the deletion is committed, the tuple becomes invisible to new snapshots. As with updates, the physical space is eventually reclaimed by page pruning or VACUUM once no active transaction needs the old version. Because storage is row-oriented, deletion always applies to the entire tuple.

## The Role of Indexes

Row-oriented databases rely heavily on **indexes** to avoid reading unnecessary pages. Without an index, the database must perform a **sequential scan** — reading every page in the table to find matching rows.

```sql
-- With an index on 'id': accesses a few index pages + one heap page
SELECT * FROM employees WHERE id = 42;

-- Without an index on 'region': reads every page (sequential scan)
SELECT * FROM employees WHERE region = 'East';
```

In PostgreSQL, a B-tree index maps column values to TIDs (described in [Reading a Single Row](#reading-a-single-row-point-lookup) above), allowing the database to jump directly to the right heap page instead of scanning the entire table.

> **Note:** As described [above](#reading-a-single-row-point-lookup), MySQL InnoDB has no separate heap — row data lives in the clustered primary key index. Its secondary indexes reference rows by primary key value rather than by physical page location (TID).

| Access Path | Pages Accessed | When Used |
| --- | --- | --- |
| **Index scan** | Index pages + matching heap pages | Highly selective queries returning relatively few rows |
| **Index-only scan** | Index pages, visibility map, and possibly heap pages | The index contains all data required by the query |
| **Bitmap heap scan** | Index pages, then matching heap pages in block order | Queries returning a moderate number of rows |
| **Sequential scan** | All heap pages of the table | Large scans or queries without an efficient index access path |

The existence of an index does not guarantee that PostgreSQL will use it — the query planner selects an access path based on estimated cost. For a detailed discussion of indexes and query optimization, see [Optimizing Database Performance](29_database_performance.md).

> **Note:** In PostgreSQL, an **index-only scan** also consults the **visibility map** to determine whether a heap page access can be avoided for each tuple. A **covering index** (one that includes all columns the query needs) enables this optimization, but it does not guarantee zero heap accesses — recently modified pages may still require a heap check.

## Why This Layout Works Well for Transactions

The operations we traced above — reading a row by primary key, inserting a new record, updating a column, deleting a record — are all typical **transactional** operations. This type of workload has a formal name: **OLTP (Online Transaction Processing)**. Row-oriented storage is a natural fit for each of these operations:

| OLTP Operation | Why Row-Oriented Storage Helps |
| --- | --- |
| **Read a complete record** | Inline column values are stored together, providing good data locality. |
| **Insert a new record** | All column values are stored together as a single tuple. |
| **Update a record** | Row-based organization allows the engine to locate and modify individual records efficiently. |
| **Delete a record** | The engine can logically delete a record as a unit. |
| **Point lookup** | Index-based access can efficiently retrieve individual records. |
| **High concurrency** | Row-level locking and MVCC complement row-oriented storage for concurrent transactional workloads. |

This is why databases like PostgreSQL, MySQL, Oracle, and SQL Server have been the backbone of transactional applications for decades — their storage layout is a natural fit for the workloads they were designed to serve.

## Where Row-Oriented Storage Struggles

The same design that makes row-oriented storage efficient for transactions becomes a disadvantage for a different kind of workload: **analytics**.

Consider this analytical query:

```sql
-- Total salary expenditure by region
SELECT region, SUM(salary)
FROM employees
GROUP BY region;
```

This query needs only **two columns** (`region` and `salary`) out of a table that might have 20 or 50 columns. Without a covering index, the database performs a **sequential scan** — reading **entire rows**, including every column it does not need, from every heap page in the table.

```
What the query needs:          What the database reads from each page:

  region  │  salary              id │ name │ region │ salary │ dept │ hire_date │ ...
  ────────┼─────────             ───┼──────┼────────┼────────┼──────┼───────────┼─────
  East    │  500                 (all columns of every row on the page)
  West    │  750
  East    │  620
```

On a table with millions of rows and dozens of columns, this means the database reads vastly more data from disk than the query actually needs. The wasted I/O adds up:

| Scenario | Columns Needed | Columns Read | Wasted I/O |
| --- | --- | --- | --- |
| Point lookup (`WHERE id = 42`) | All columns | All columns | None — the full row is what the query wants |
| Analytical scan (`SUM(salary) GROUP BY region`) | 2 columns | All columns (e.g., 20) | If all 20 columns occupy roughly equal storage, ~90% of the column data fetched is unnecessary for this query |

> **Note:** Covering indexes and index-only scans can sometimes avoid reading unnecessary column data, even for large analytical scans. However, maintaining covering indexes for many different combinations of analytical columns increases storage requirements and write overhead. Column-oriented storage addresses this problem more naturally.

## Column-Oriented Storage

The fundamental solution to this problem is **column-oriented storage** — a different physical layout where values are organized by column rather than by row. Instead of reading entire rows, a column-oriented database reads only the columns the query needs, dramatically reducing I/O for analytical workloads. Purpose-built analytical databases such as DuckDB, ClickHouse, Redshift, and Snowflake are designed around this model. See [Column-Oriented Storage](36_column_oriented_storage.md) for a detailed discussion.

Before the rise of these dedicated analytical engines, traditional row-oriented databases introduced their own adaptations to handle analytical workloads.

## How Traditional Databases Adapted

Recognizing the analytical limitations of row-oriented storage, major database vendors added features that bring columnar, parallel, or in-memory processing into their existing engines — allowing analytics to run directly on the operational database without copying data to a separate system. This approach is sometimes called **HTAP (Hybrid Transactional/Analytical Processing)**.

| RDBMS | Analytical Feature | How It Works |
| --- | --- | --- |
| **Oracle** | In-Memory Column Store (since 12c, 2014) | Maintains a columnar representation of selected data in memory alongside the row-based buffer cache. The optimizer chooses the appropriate representation for each query — no application changes required. |
| **SQL Server** | Columnstore Indexes (since 2012) | Clustered columnstore indexes store entire tables in columnar format for data warehouse fact tables. Nonclustered columnstore indexes add a columnar copy alongside the row-based table, enabling real-time analytics on OLTP tables. Batch-mode execution processes groups of rows at a time instead of one by one. |
| **MySQL** | HeatWave (since 2020) | A separate, massively parallel, in-memory analytical engine that runs alongside MySQL. Eligible queries against data loaded into the accelerator can be automatically offloaded to HeatWave nodes, which store data in a hybrid columnar format. Available as a managed cloud service on Oracle Cloud and AWS. |
| **MariaDB** | ColumnStore | A columnar storage engine for MariaDB with massively parallel processing (MPP). Different tables can use the ColumnStore engine for analytics or InnoDB for transactions, with cross-engine queries supported when appropriately configured. Designed for data warehousing and OLAP at petabyte scale. |
| **PostgreSQL** | Parallel Query, Columnar Extensions | Supports parallel sequential scans, parallel joins, parallel aggregation, and table partitioning natively. These features improve analytical performance but do not, by themselves, make PostgreSQL a specialized HTAP engine. Extensions such as Citus columnar offer per-table columnar storage with limitations, including unsupported `UPDATE` and `DELETE` operations on columnar tables. |

<img src="../pics/adaptation.png" alt="segment" width="600">

> **Note:** These features can be effective for moderate analytical workloads, but they add columnar capabilities on top of an engine originally designed for row-oriented transactional processing. For workloads that are primarily analytical — large-scale scans, complex aggregations, high-volume data warehousing — purpose-built column-oriented databases offer a fundamentally different storage design.

---

[← Previous: Partitioning Example](31_partitioning_example.md) | [Next: Database Scaling →](33_database_scaling.md)
