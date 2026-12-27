# Sharding

Sharding is a horizontal scaling technique that distributes data across multiple database instances. The data is divided into smaller subsets called **shards**, each containing a portion of the total dataset. A database instance may host one or more shards.

Unlike local table [partitioning](31_partitioning.md), which divides a table within a single database instance, sharding distributes data across multiple nodes — enabling scalability beyond the capacity of a single machine. See [Local Partitioning vs Sharding](#local-partitioning-vs-sharding) for a detailed comparison.

## Common Solutions

Sharding can be managed by application logic, database middleware, database extensions, or natively by a distributed database engine. Common solutions include:

- **Vitess** — A distributed database platform for MySQL.
- **[Citus](#citus)** — A PostgreSQL extension that provides distributed storage and query execution.
- **ProxySQL** — A database proxy that supports rule-based shard routing.
- **CockroachDB** — A distributed SQL database with built-in automatic data distribution.

## Shard Key

The **shard key** is the column (or set of columns) used to determine which shard stores a given row. For example, in a multi-tenant application, `tenant_id` might serve as the shard key — all rows for tenant 42 go to one shard, while rows for tenant 73 go to another.

Choosing a good shard key is critical — it directly affects how evenly data is distributed and whether queries can be routed to a single shard or must fan out across all of them. A poorly chosen shard key can cause **data skew** (uneven distribution) and **hotspots** (one shard receiving disproportionate traffic).

## Sharding Strategies

| Strategy                    | Description                                                      | Example                                                   |
| --------------------------- | ---------------------------------------------------------------- | --------------------------------------------------------- |
| **Range sharding**          | Assign non-overlapping key ranges to each shard                  | IDs 1–1,000,000 → Shard 1, 1,000,001–2,000,000 → Shard 2 |
| **Hash sharding**           | Hash the shard key to determine shard assignment                 | `shard_id = hash(user_id) % N`                            |
| **Directory-based sharding** | Use a lookup table to map keys to shards                        | Customer ID → Shard ID via lookup service                 |
| **Geo sharding**            | Route data by geographic region                                  | US customers → us-east shard, EU customers → eu-west shard |

> **Note:** Hash sharding generally promotes even distribution but does not guarantee balanced workloads — if one key value accounts for most rows, that shard will be larger than the others. Modulo-based hashing (`hash(key) % N`) is a simplified example; changing `N` can require extensive data redistribution.

## Advantages

- **Horizontal scalability** — Add more shards as data or traffic grows, without upgrading a single machine.
- **Fault isolation** — A failure in one shard affects only a subset of the data and workload. Full high availability still requires replication and failover within each shard.
- **Massive capacity** — Supports datasets in the billions of rows and petabytes of storage.

## Limitations

- **Cross-shard queries** — Queries that span multiple shards require coordination (fan-out and merge), which adds latency and complexity.
- **Global constraints** — Foreign keys and unique constraints across shards are difficult or impossible to enforce at the database level. Applications often handle cross-shard uniqueness through globally unique identifiers (such as UUIDs) or centralized ID generators.
- **Operational overhead** — Each shard must be provisioned, monitored, backed up, and migrated independently.
- **Rebalancing** — Adding or removing shards requires redistributing data, which can be disruptive. Some systems (such as CockroachDB and Citus) automate rebalancing.

## Local Partitioning vs Sharding

Local partitioning and sharding both split data into smaller pieces, but they operate at different levels:

| Aspect                    | Local Partitioning                                | Sharding                                                           |
| ------------------------- | ------------------------------------------------- | ------------------------------------------------------------------ |
| **Scope**                 | Within a single database instance                 | Across multiple database instances                                 |
| **Managed by**            | The database engine                               | Application logic, middleware, or a database extension              |
| **Transparency**          | Transparent — same SQL, same transactions         | Varies — some tools (e.g., Citus) are transparent; others are not  |
| **Cross-partition query** | Native — the query planner handles it             | May require distributed query execution and result merging         |
| **Main purpose**          | Query performance and data management             | Horizontal scalability beyond one machine                          |

> **Note:** Local table partitioning alone does not constitute horizontal scaling — data still resides on a single server. Sharding is a form of distributed horizontal partitioning. See [Partitioning](31_partitioning.md) for details.

## Citus

Citus is an open-source extension that adds distributed database capabilities to PostgreSQL. Originally developed by Citus Data (acquired by Microsoft in 2019), it is available as a self-managed extension and through managed cloud services such as Azure Database for PostgreSQL Elastic Clusters.

Citus turns a single PostgreSQL instance into a distributed cluster by sharding tables across multiple **worker nodes**, while a **coordinator node** accepts queries and routes them to the appropriate workers. Applications connect to the coordinator using standard PostgreSQL clients and SQL — no protocol changes are required.

<img src="../pics/citus-architecture.png" alt="Citus cluster architecture showing a coordinator node routing queries to worker nodes, each holding multiple shards" width="700">

### Key Concepts

- **Coordinator node** — The entry point for application queries. It maintains cluster metadata, generates distributed query plans, dispatches tasks to worker nodes, and combines results. The coordinator also stores regular (local) PostgreSQL tables and other database objects.

- **Worker nodes** — PostgreSQL instances running the Citus extension. Each worker hosts one or more shards and executes queries against its local data. Workers manage their own local indexes, constraints, and storage.

- **Distributed tables** — Tables whose rows are spread across multiple worker nodes. Citus hashes a designated column — the **distribution column** (shard key) — to assign each row to a logical shard, and uses placement metadata to locate that shard on a specific worker. A query that filters on a single distribution-column value is routed directly to one worker. A query that spans multiple values, or omits the distribution column, triggers a scatter-gather across workers.

- **Reference tables** — Small, frequently joined tables (such as lookup or configuration tables) that are replicated in full to every worker node. Joins between a distributed table and a reference table can be resolved locally on each worker, avoiding network round-trips.

- **Local tables** — Ordinary PostgreSQL tables that remain undistributed. These exist only on the node where they are created.

- **Colocation** — The practice of placing related shards on the same worker node. Tables that share a compatible distribution column and belong to the same colocation group have their matching shards colocated. This enables efficient local joins and foreign key constraints between colocated tables, without cross-node data movement.

> **Note:** Since Citus 12.0, **schema-based sharding** is also supported — all tables within a schema are placed on the same node, eliminating the need for a distribution column on each table. This model is well suited for multi-tenant applications where each tenant has its own schema.

### Advantages

- Extends PostgreSQL — no need to learn a new database or change application code significantly.
- Transparent query routing for single-shard queries; scatter-gather for cross-shard queries.
- Supports PostgreSQL features such as transactions, indexes, JSON, and extensions on each worker.
- Reference tables and colocation minimize cross-node communication for common query patterns.
- Distributed metadata allows worker nodes to coordinate queries directly, reducing coordinator bottlenecks.

### Limitations

- Cross-shard transactions and distributed joins on non-colocated tables add latency and complexity.
- Not all PostgreSQL features work identically in distributed mode (for example, some DDL operations require extra steps).
- Schema changes must be propagated to all workers, which Citus handles but which can be slower than on a single instance.
- Choosing an effective distribution column requires understanding the query workload upfront.

---

[← Previous: Database Replication](35_database_replication.md) | [Next: Column-Oriented Storage →](37_column_oriented_storage.md)
