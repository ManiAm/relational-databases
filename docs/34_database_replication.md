# Database Replication

When a single database server handles all traffic, it can become a performance bottleneck and a single point of failure. **Replication** addresses these challenges by maintaining copies of data across multiple database servers — similar to keeping backup copies of an important document in several offices so that work can continue even if one office becomes unavailable.

## Replication Topologies

A replication topology defines which nodes accept writes and how changes flow between them.

### Single Primary (Primary–Replica)

The most widely used replication topology. A single **primary** node handles all write operations and may also serve read queries, while one or more **replicas** (also called followers) receive copies of the data. Replicas can serve read queries, act as failover candidates, or both.

<img src="../pics/replication-single-primary-new.png" alt="Single primary node sends WAL/binlog streams to multiple read replicas" width="350">

**Advantages:**

- Simple to configure and operate.
- No cross-node write conflicts — all writes go through one authoritative node.

**Limitations:**

- Write throughput is limited to the capacity of one server.
- Failure of the primary interrupts writes until a replica is promoted, even with automated failover.

**Examples:** MySQL source-replica replication, PostgreSQL streaming replication, SQL Server Always On Availability Groups.

### Multi-Primary (Active-Active)

When a single primary becomes a bottleneck or an availability risk — particularly in geo-distributed deployments — multi-primary replication allows two or more nodes to accept both reads and writes. Changes are propagated between primary nodes, and the system must coordinate concurrent writes or provide conflict detection and resolution to maintain consistency.

<img src="../pics/replication-dual-primary-new.png" alt="Two primary nodes replicate changes bidirectionally to each other" width="350">

**Advantages:**

- Multiple nodes can accept write operations.
- Potentially lower write latency for geographically distributed users, depending on the replication protocol.
- Improved write availability when individual nodes fail, subject to quorum and coordination requirements.

**Limitations:**

- Concurrent writes to the same data — such as the same row or duplicate primary keys — can cause **conflicts** that require detection and resolution mechanisms.
- Adding primaries does not necessarily increase aggregate write throughput, because every replicated change still consumes resources on every participating node.
- More complex to operate and debug than single-primary setups.

**Examples:** Galera Cluster (MySQL/MariaDB), MySQL Group Replication in multi-primary mode, EDB Postgres Distributed (BDR).

> **Note:** Because of the coordination complexity involved in multi-primary replication, [sharding](35_sharding.md) — splitting data across independent servers — is generally a more effective way to horizontally scale write throughput.

## Benefits of Replication

| Benefit                  | Explanation                                                                              |
| ------------------------ | ---------------------------------------------------------------------------------------- |
| **High availability**    | If the primary fails, a replica can be promoted to take over                             |
| **Read scalability**     | Replicas handle read-heavy workloads like reporting and analytics, offloading the primary |
| **Disaster recovery**    | Replicas in other regions provide resilience against datacenter outages                   |

> **Note:** Replication is not a substitute for backups. Accidental deletions, incorrect updates, and other unwanted changes also propagate to replicas.

## How Replication Works

At a high level, the primary records every data change in a log. Those log records are then transferred to replicas, which apply them to keep their data synchronized. When a new replica is created, it first receives a consistent copy of the current data before it begins applying subsequent log records.

Replication mechanisms fall into two broad categories:

| Mechanism                  | Description                                                                     |
| -------------------------- | ------------------------------------------------------------------------------- |
| **Physical replication**   | Replicates low-level storage changes, such as PostgreSQL WAL records            |
| **Logical replication**    | Replicates changes at the logical level — row-level changes or SQL statements   |

PostgreSQL physical streaming replication ships **[Write-Ahead Log (WAL)](24_concurrency_and_wal.md#write-ahead-logging-wal)** records to replicas. MySQL uses its **binary log (binlog)**, which supports row-based, statement-based, or mixed logging. Both databases also support logical replication for more selective data distribution.

> **Note:** Replication may be selective — not all tables or change types are necessarily replicated. For example, PostgreSQL logical replication does not automatically replicate DDL changes or sequence values.

## Replication Modes

The replication mode controls the trade-off between data safety and performance. Specifically, it determines how long the primary waits before reporting a commit as successful to the application:

| Mode                             | Description                                                                          | Trade-off                                                |
| -------------------------------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------- |
| **Synchronous replication**      | Commit success is reported only after replicas acknowledge a specified synchronization stage. | Stronger replication guarantees, higher commit latency   |
| **Asynchronous replication**     | Primary commits without waiting for replica acknowledgment.                          | Lower commit latency, possible replica lag and data loss during failover |
| **Semi-synchronous replication** | Primary waits for one or more replicas to acknowledge *receipt* of changes, but not necessarily their application. | Reduced risk of data loss, though replica reads may still be stale |

> **Note:** "Synchronous" does not automatically mean changes are *durably stored* or *visible to queries* on a replica — the actual guarantee depends on the synchronization stage the primary requires before acknowledging a commit. For example, PostgreSQL offers several `synchronous_commit` levels: `remote_write` (written to the OS but not durable against an OS crash), `on` (flushed to durable storage), and `remote_apply` (durably stored *and* visible to queries on the replica).

> **Note:** In MySQL semi-synchronous replication, a replica acknowledges a transaction after writing it to the relay log, not after executing it. If acknowledgment times out, MySQL falls back to asynchronous replication, so semi-synchronous mode does not unconditionally guarantee that every transaction reaches a replica.

## Operational Challenges

Replication improves availability and read scalability, but it also introduces operational challenges that grow with scale:

- **Replica lag** — Replicas may serve stale data when they fall behind the primary in receiving or applying changes. This is possible even with synchronous replication if acknowledgment does not require changes to be applied.
- **Failover orchestration** — Promoting a replica to primary must be fast and coordinated to minimize downtime.
- **Split-brain** — Network failures or incorrect failover decisions may result in multiple nodes acting as independent primaries. Quorum, fencing, and coordination mechanisms help prevent divergent writes.
- **Data consistency** — Applications reading from replicas must tolerate or account for replication delay.
- **Write availability** — Synchronous replication may block or reject writes when the required replicas become unavailable, depending on the configuration.
- **Read-after-write consistency** — An application that writes to the primary and immediately reads from a replica may not see its own changes if the replica has not yet applied the transaction. This is a common pitfall when using read/write splitting.
- **Replication overhead** — Maintaining additional copies consumes network bandwidth, storage, and processing resources.

Tools such as Patroni (for PostgreSQL), Orchestrator (for MySQL), and VTOrc (within Vitess) automate replication monitoring, failover, and topology management.

---

[← Previous: Database Scaling](33_database_scaling.md) | [Next: Sharding →](35_sharding.md)
