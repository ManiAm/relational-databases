# Distributed SQL

The previous chapters introduced the building blocks of database scaling: [vertical and horizontal scaling](35_database_scaling.md), [replication](36_database_replication.md), and [sharding](37_sharding.md). Traditional relational databases like PostgreSQL and MySQL were designed for a single server. Scaling them horizontally requires external tools or extensions — read replicas, Citus, Vitess, ProxySQL — where distribution is an add-on layer built on top of a system that was not originally designed for it.

**Distributed SQL** databases take a different approach. Instead of adding distribution on top of an existing single-server database, they build horizontal scalability into the core architecture from the ground up. This category is commonly known as **NewSQL** — modern databases designed to offer the scalability of NoSQL systems while retaining the relational model and transactional guarantees of traditional SQL databases. The three defining characteristics are:

1. **Relational data model** — Tables, rows, columns, indexes, joins, and SQL
2. **ACID transactions** — Full transactional guarantees, even across multiple nodes
3. **Horizontal scalability** — Data is automatically distributed and rebalanced across nodes

By integrating distribution into the core database architecture, native Distributed SQL databases reduce the need for external sharding and replication infrastructure. This simplifies application-level complexity, but distributed systems still introduce their own operational complexity.

The table below compares three approaches to scaling relational databases:

| Characteristic          | Traditional RDBMS                      | Extension-Based Distributed SQL       | Native Distributed SQL                 |
| ----------------------- | -------------------------------------- | ------------------------------------- | -------------------------------------- |
| **Examples**            | PostgreSQL, MySQL                      | Citus                                 | CockroachDB, Spanner, TiDB             |
| **Data model**          | Relational                             | Relational                            | Relational                             |
| **Query language**      | SQL                                    | SQL (some distributed limitations)    | SQL (dialect varies)                   |
| **Transactions**        | ACID (single node)                     | Distributed ACID (with limitations)   | Distributed ACID                       |
| **Distribution**        | Not native                             | Added to an existing DBMS             | Built into the core architecture       |
| **High availability**   | Separately configured                  | Typically uses underlying DBMS replication | Integrated consensus-based replication |
| **Sharding**            | External or manual                     | Distribution-column-based             | Automatically managed                  |
| **Rebalancing**         | External or manual                     | Built-in rebalancing tools            | Automatic                              |

> **Note:** Distributed SQL is an architectural category, not an alternative to the relational model. Applications interact with these databases using standard SQL, tables, and transactions — the distribution happens transparently beneath this interface.

## Distributed SQL Databases

Four widely known databases belong to this category:

- **Google Spanner** (2012) — Globally distributed relational database; inspired many Distributed SQL systems
- **CockroachDB** (2015) — PostgreSQL-compatible distributed database
- **TiDB** (2015) — MySQL-compatible distributed database supporting transactional and analytical workloads (HTAP)
- **YugabyteDB** (2017) — PostgreSQL-compatible (YSQL) and Cassandra-compatible (YCQL) distributed database

> **Note:** These years represent different historical milestones rather than consistent production release dates. 2012 refers to the publication of the original Google Spanner research paper (Cloud Spanner became generally available in 2017). CockroachDB and TiDB both started development around 2015 and released version 1.0 in 2017. YugabyteDB released its first beta in November 2017.

These databases share common architectural principles but differ in SQL compatibility, replication protocols, and default isolation levels:

| Characteristic            | Google Spanner                   | CockroachDB               | TiDB                       | YugabyteDB                  |
| ------------------------- | -------------------------------- | ------------------------- | -------------------------- | --------------------------- |
| **Primary workload**      | OLTP                             | OLTP                      | HTAP²                      | OLTP                        |
| **Query language**        | GoogleSQL / PostgreSQL dialect   | PostgreSQL-compatible     | MySQL-compatible           | PostgreSQL-compatible       |
| **Replication**           | Paxos                            | Raft                      | Raft                       | Raft                        |
| **Automatic sharding**    | Yes                              | Yes                       | Yes                        | Yes                         |
| **Automatic rebalancing** | Yes                              | Yes                       | Yes                        | Yes                         |
| **Storage layout**        | Hybrid PAX¹, with optional columnar | Row-oriented              | Row-oriented + optional columnar replicas² | Primarily row-oriented      |
| **Storage engine**        | Proprietary                      | Pebble (LSM-tree)         | TiKV / RocksDB (LSM-tree)  | DocDB / RocksDB (LSM-tree)  |

> ¹ **PAX (Partition Attributes Across)** — Spanner uses a PAX-like storage layout and also supports a columnar storage engine for analytical queries.
>
> ² TiDB can combine row-based TiKV storage with column-oriented **TiFlash** replicas and select either storage representation during query execution. This enables **HTAP (Hybrid Transactional/Analytical Processing)** — supporting analytical workloads alongside OLTP.

The rest of this chapter uses **CockroachDB** as a detailed case study to illustrate how a Distributed SQL database works internally — from its layered architecture and Raft-based replication to its LSM-tree storage engine and SQL-to-key-value mapping.

## Architecture Overview

A CockroachDB cluster consists of multiple **nodes** — individual servers (or processes) that together form the cluster. Every node runs the same executable and plays the same architectural role. Any node can accept client connections and serve both reads and writes.

The following diagram shows how these pieces fit together at a high level:

<img src="../pics/CockroachDB-example.png" alt="High-level overview" width="650">

Here is what happens when an application runs a SQL query:

1. The application connects to **any node** in the cluster. That node becomes the **SQL gateway** for the session

2. The SQL gateway parses the query, plans its execution, and translates the SQL operations into **key-value (KV) reads and writes**

3. These KV operations are routed to the appropriate **ranges** — contiguous slices of the key space, each stored on a group of nodes

4. Within each range, one replica is the **leaseholder** — the replica that serves reads and coordinates writes. The other replicas are **followers** that stay in sync through the **Raft consensus protocol**. In the diagram, Range R1 has Node 1 as its leaseholder and Nodes 2 and 3 as followers

5. Each replica persists its data locally using the **Pebble** storage engine

The result is one logical SQL database, spread across multiple independently replicated key ranges. The sections below explain each of these layers in detail.

## Node Architecture

Each node in the cluster runs the same layered architecture. The following diagram shows a simplified view of a single node:

<img src="../pics/CockroachDB-node.png" alt="Layered architecture of a single CockroachDB node showing the SQL layer on top and the distributed key-value layers beneath" width="600">

For this chapter, we group these layers into two conceptual halves: the **SQL layer** (which applications interact with) and the **distributed key-value layers** beneath it (which handle transactions, distribution, replication, and storage).

### SQL Layer

The SQL layer is what applications interact with. It accepts connections using the **PostgreSQL wire protocol** — the binary message format that PostgreSQL clients and servers use to exchange queries and results over the network.

Because CockroachDB speaks this same protocol and supports much of PostgreSQL's SQL syntax, most PostgreSQL drivers, ORMs, and tools work with little or no modification. However, some PostgreSQL-specific features, extensions, and behaviors are unsupported or differ.

This layer handles:

- **Parsing** SQL statements
- **Planning and optimizing** query execution (cost-based optimizer)
- **Executing** queries by translating SQL operations into reads and writes on the distributed key-value layers below

### Distributed Key-Value Layers

Beneath the SQL layer, all data is stored as **key-value pairs**. The SQL layer translates tables, rows, and indexes into keys and values (see [How SQL Maps to Key-Value Storage](#how-sql-maps-to-key-value-storage)), but this translation is entirely internal — applications always interact through SQL.

The first question these layers answer is: *where does the data live?*

#### Ranges: How Data Is Distributed

A **range** is the fundamental unit of data distribution and replication. All key-value data lives in one sorted key space. CockroachDB automatically divides this key space into contiguous, non-overlapping ranges and assigns each range to a group of nodes. In the overview diagram, R1, R2, and R3 are three such ranges, each replicated across three nodes.

- Each range has a **leaseholder** — the single replica responsible for serving reads and coordinating writes. Only one replica holds the lease at a time
- By default, a range splits when it reaches approximately **512 MiB**. Ranges may also split based on workload patterns and merge when they become sufficiently small
- When nodes are added or removed, ranges are automatically **rebalanced** across the cluster

Unlike application-managed sharding (see [Sharding](37_sharding.md)), CockroachDB handles range splitting, placement, and rebalancing automatically. However, primary key and index design still matter for balanced workload distribution.

For example, monotonically increasing primary keys (such as auto-incrementing integers) direct all new inserts to the same range, creating a **write hotspot**. Hash-sharded indexes can help distribute sequential writes more evenly across ranges.

Data is now distributed across ranges. The next question is: *how are those ranges kept in sync across nodes?*

#### Raft Consensus: How Ranges Are Replicated

Each range is replicated using the **Raft consensus protocol**, which ensures all replicas agree on the same ordered sequence of writes:

1. A write request is routed to the range's **leaseholder**
2. The Raft leader appends the proposed command to its log and replicates it to followers
3. Once a **majority of voting replicas** (a quorum) have durably recorded the entry, it can be committed
4. Replicas apply the committed command to their local state machines

This majority-based approach means the cluster can tolerate the loss of a minority of replicas without losing data or availability. With the default replication factor of 3, the cluster survives the loss of any single node.

> **Note:** Raft was designed as a more understandable alternative to the Paxos consensus protocol. It is also used by etcd (the key-value store behind Kubernetes) and TiKV (the storage engine behind TiDB).

The write path above mentions several roles — SQL gateway, leaseholder, and Raft leader. How do they relate?

#### Roles: SQL Gateway, Leaseholder, and Raft Leader

| Role                | Responsibility                                                   |
| ------------------- | ---------------------------------------------------------------- |
| **SQL gateway**     | Accepts client connections and coordinates SQL execution         |
| **Leaseholder**     | Coordinates writes and serves most reads for a specific range    |
| **Raft leader**     | Coordinates consensus and replication within a specific range    |

These are **per-range** roles — a single node can be the leaseholder for one range and a follower for another. The leaseholder and Raft leader are normally colocated on the same node. Starting with CockroachDB v25.2, **leader leases** ensure these roles are held by the same replica, except briefly during lease transfers.

<img src="../pics/ralf-ex.png" alt="Raft replication example showing a leaseholder coordinating writes to follower replicas" width="600">

By default, reads are served by the leaseholder. However, CockroachDB also supports **follower reads**, which allow non-leaseholder replicas to serve read requests. Standard follower reads serve historical data that may be slightly behind the latest write — useful when the application can tolerate a small delay in freshness. For **GLOBAL tables**, CockroachDB supports strongly consistent follower reads that return up-to-date data.

So far, Raft keeps replicas of a *single* range in sync. But what happens when a SQL transaction touches *multiple* ranges?

#### Distributed Transactions

A SQL transaction can span **multiple ranges** — for example, updating two rows that live in different ranges. Raft alone does not provide atomic transactions across ranges; that requires a separate transaction layer.

CockroachDB uses a distributed transaction layer to coordinate such transactions. During a transaction, each write creates a provisional value called a **write intent** — a marker that indicates the write belongs to an in-progress transaction. A **transaction coordinator** manages the transaction's outcome and works with the participating ranges to ensure atomicity. To reduce commit latency, CockroachDB uses an optimized atomic commit protocol called **Parallel Commits**.

```
                    SQL Transaction
              (Update accounts A and B)
                         │
                         ▼
               Transaction Coordinator
            (Coordinates atomic outcome)
                    ┌────┴────┐
                    ▼         ▼
               Range A     Range B
            (Raft group)  (Raft group)
            (3 replicas)  (3 replicas)
```

> **Note:** Committing a Raft log entry and committing a distributed SQL transaction are different things. A single SQL transaction may span multiple ranges, requiring coordination beyond Raft consensus — both across the participating ranges and with the transaction coordinator.

## Storage Engine: Pebble

The previous sections covered the SQL layer (which accepts queries) and the distributed key-value layers (which handle ranges, replication, and transactions). At the bottom of the stack is the **storage engine** — the component on each node that persists data to disk.

Each CockroachDB node stores its local data using **Pebble**, an embedded key-value storage engine written in Go and developed by Cockroach Labs. Pebble is inspired by RocksDB (based on Google's LevelDB) and uses a **Log-Structured Merge-tree (LSM-tree)** as its core data structure.

> For background on LSM-trees and embedded key-value stores, see [Embedded Key-Value Databases](https://github.com/ManiAm/nosql-databases/blob/master/docs/03_embedded_key_value.md).

The LSM-tree's append-only write pattern is a natural fit for distributed databases:

- **Efficient write I/O** — Writes are buffered and flushed in batches as sorted files, reducing random page updates and often improving write throughput. The performance benefit depends on the storage device, workload, and compaction overhead.

- **Replication-friendly** — Raft maintains a replicated command log for each range, while Pebble provides local key-value persistence and crash recovery. (Note: the Pebble WAL and the Raft log are distinct mechanisms that serve different purposes.)

- **Snapshot-friendly** — Immutable SSTables make it straightforward to take local snapshots for backups or range transfers between nodes. Distributed snapshot consistency requires additional database-level coordination.

> **Note:** LSM-trees are not a requirement for distributed databases. Distributed consensus and the local storage data structure are independent architectural choices. CockroachDB chose an LSM-tree because its write characteristics align well with distributed workloads.


## How SQL Maps to Key-Value Storage

CockroachDB translates SQL tables into key-value entries internally. Understanding this mapping clarifies how a familiar relational interface can sit on top of a key-value storage engine.

### Row Encoding

By default, CockroachDB encodes all columns of a row into a **single key-value pair**:

- **Key:** Encodes the table ID, index ID, primary key column values, and column family ID
- **Value:** Encodes the remaining (non-primary-key) column values

```
Key:   /Table/52/1/42/0      ← table 52, primary index 1, pk value 42, family 0
Value: [name='Alice', region='East', salary=500]
```

> **Note:** This is a simplified conceptual encoding. Actual keys and values use binary encoding. Each key also includes an internal MVCC timestamp that tracks the version of the data — this is managed by the database, not by the application.

A primary key lookup therefore retrieves the entire row in a single logical key-value read — conceptually similar to how PostgreSQL retrieves all columns from a single heap tuple. A single logical key-value read does not necessarily correspond to a single physical disk read, since the storage engine may consult multiple LSM-tree levels.

### Column Families

CockroachDB also supports **column families**, which allow a row's columns to be split across multiple key-value pairs:

```sql
CREATE TABLE sensors (
    id       INT PRIMARY KEY,
    metadata JSONB,
    reading  FLOAT,
    FAMILY f_meta (id, metadata),
    FAMILY f_data (reading)
);
```

With this schema, `metadata` and `reading` are stored as separate key-value entries under the same primary key. This can improve performance when queries frequently access only a subset of columns, because the storage engine reads fewer bytes per lookup. Column families also reduce write amplification when frequently updated columns are separated from large, rarely changed columns.

> **Note:** Column families split a row across multiple key-value pairs — but CockroachDB is still a **row-oriented** database, not a column-oriented one. Each column family stores its columns together in a single value. This is different from true column-oriented databases (see [Column-Oriented Storage](41_column_oriented_storage.md)), which store every value of a single column contiguously on disk.

### Secondary Indexes

Secondary indexes are stored as additional key-value entries, mapping the indexed column values back to the primary key:

```
Key:   /Table/52/2/'East'/42     ← index 2, indexed value 'East', pk 42
Value: (empty or additional columns if STORING clause is used)
```

An index lookup finds the matching entries, extracts the primary keys, and then retrieves the full rows from the primary index. This is conceptually similar to how **MySQL InnoDB** secondary indexes work — both InnoDB and CockroachDB secondary indexes point to primary keys rather than to physical storage locations. PostgreSQL, by contrast, uses **TIDs (Tuple IDs)** that reference physical heap tuple locations directly.

> **Note:** The example above shows a simplified non-unique secondary index. Unique secondary indexes use a different encoding. A **covering index** (one that includes all columns a query needs via a `STORING` clause) can satisfy a query entirely from the index without fetching the primary row.

## Comparison with Traditional Relational Databases

| Aspect                   | PostgreSQL                            | MySQL (InnoDB)                     | SQLite                              | CockroachDB                              |
| ------------------------ | ------------------------------------- | ---------------------------------- | ----------------------------------- | ---------------------------------------- |
| **Data model**           | Relational                            | Relational                         | Relational                          | Relational                               |
| **Storage**              | Row-oriented (heap + B-tree indexes)  | Row-oriented (clustered B+ tree)   | Row-oriented (B-tree)               | Row-oriented (LSM-tree / Pebble)         |
| **Client access**        | Client-server                         | Client-server                      | Embedded (library)                  | Client-server                            |
| **Deployment**           | Single-server                         | Single-server                      | Single-node (local database)        | Distributed cluster                      |
| **Concurrency control**  | MVCC¹                                 | MVCC¹                              | Locking and snapshots               | MVCC¹                                    |
| **Default isolation**    | Read Committed                        | Repeatable Read                    | Serializable                        | Serializable (also supports Read Committed) |
| **Durability**           | WAL                                   | Redo log                           | Rollback journal or WAL²            | Raft log + storage-engine WAL            |
| **Built-in sharding**    | No                                    | No                                 | No                                  | Yes (automatic range splitting)          |
| **Native replication**   | Yes (streaming, async or sync)        | Yes (Group Replication or async)   | No                                  | Yes (Raft consensus, synchronous majority) |
| **Primary workload**     | General-purpose OLTP³                 | General-purpose OLTP³              | Embedded / edge                     | Distributed OLTP³, multi-region          |

> ¹ **MVCC (Multi-Version Concurrency Control)** — A concurrency technique that maintains multiple versions of data so that transactions can read consistent snapshots without blocking concurrent writers. MVCC does not eliminate all blocking or write-write conflicts. See [Concurrency and WAL](24_concurrency_and_wal.md) for details.
>
> ² SQLite uses rollback journaling by default; WAL mode is available as an option.
>
> ³ **OLTP (Online Transaction Processing)** — Workloads dominated by many short read/write transactions (inserts, updates, lookups), as opposed to large analytical scans. See [Row-Oriented Storage](39_storage_layout.md) for more on OLTP workloads.

## When to Use CockroachDB

CockroachDB is designed for workloads where **distribution, survivability, and strong consistency** matter:

- **Multi-region applications** — Data can be placed close to users in different geographic regions, with automatic replication across regions
- **High availability requirements** — The cluster can survive node, rack, or even data center failures, depending on the replication factor and how replicas are placed across failure domains
- **Horizontal write scaling** — Adding nodes increases aggregate write throughput, provided the workload is distributed across multiple ranges (a single hot range can still limit scalability)
- **Strong consistency** — Serializable isolation by default eliminates an entire class of concurrency bugs

Important trade-offs to consider:

- **Network and consensus overhead** — Every write requires Raft consensus across replicas, adding latency compared to a single-node database
- **Transaction retries** — Serializable isolation may require applications to handle transaction retry errors under contention
- **Storage costs** — Each range is replicated (by default, 3 copies), multiplying storage requirements
- **Cross-region latency** — Transactions that span regions incur higher latency due to consensus round-trips

CockroachDB is **not** the best fit when:

- The workload is **analytical (OLAP — Online Analytical Processing)** — column-oriented databases like [DuckDB](42_duckdb.md), ClickHouse, or Snowflake are better suited for scanning large volumes of data
- The application runs on a **single server** and does not need distribution — PostgreSQL or MySQL is simpler and avoids the operational overhead of a distributed cluster
- **Latency-sensitive single-row reads** are the dominant workload — even small distributed coordination overhead may matter compared to a single-node database

> **Tip:** Consider CockroachDB when an application requires horizontal write scalability, distributed transactions, high availability, or multi-region deployment beyond what a traditional single-server relational database architecture provides.

---

[← Previous: Sharding](37_sharding.md) | [Next: Row-Oriented Storage →](39_storage_layout.md)

