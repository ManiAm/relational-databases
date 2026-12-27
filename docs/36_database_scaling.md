# Database Scaling

As the volume of data or the number of users grows, a single database server may no longer keep up. **Scaling** is the process of increasing a database system's capacity to handle more load. Think of it like a restaurant — you can either upgrade to a bigger kitchen (vertical scaling) or open additional locations (horizontal scaling).

<img src="../pics/db_scaling.jpg" alt="Vertical scaling upgrades one server with more CPU, RAM, and disk; horizontal scaling adds more servers" width="700">

## At a Glance

| Aspect                | Vertical Scaling (Scale Up)                    | Horizontal Scaling (Scale Out)                          |
| --------------------- | ---------------------------------------------- | ------------------------------------------------------- |
| **Approach**          | Add more resources to one server               | Add more servers                                        |
| **Complexity**        | Low — no distributed-system concerns           | Higher — requires coordination across servers           |
| **Cost curve**        | Grows steeply at the high end                  | More linear with commodity hardware                     |
| **Fault tolerance**   | Single point of failure                        | Can tolerate individual server failures                 |
| **Typical first step**| Yes                                            | When vertical limits are reached                        |

## Vertical Scaling (Scaling Up)

Vertical scaling means adding more resources — CPU, RAM, storage, or faster networking — to the existing database server.

**Advantages:**

- Simpler to implement — no distributed-system complexity is introduced.
- The application architecture stays unchanged because the database remains on a single server.

**Limitations:**

- A single machine has a physical ceiling for CPU, RAM, and storage.
- High-end hardware becomes significantly more expensive for each incremental gain.
- A single server remains a single point of failure.

Vertical scaling is often the first step because it requires fewer architectural changes. When it reaches practical, physical, or economic limits, horizontal scaling becomes necessary.

## Horizontal Scaling (Scaling Out)

Horizontal scaling means adding more servers and distributing the workload across them.

**Advantages:**

- Supports larger datasets by distributing data across servers.
- Can be more cost-effective at large scale by using commodity hardware.
- Improves availability and fault tolerance when combined with redundancy and failover mechanisms.

**Limitations:**

- More complex to implement and operate.
- Requires managing data distribution, consistency, and coordination across servers.

### Common Techniques

Horizontal scaling in relational databases is typically achieved through two complementary techniques:

| Technique                                     | What It Scales                     | Description                                                          |
| --------------------------------------------- | ---------------------------------- | -------------------------------------------------------------------- |
| **[Replication](37_database_replication.md)** | Primarily read throughput          | Copy data to multiple servers to spread read queries across replicas |
| **[Sharding](38_sharding.md)**                | Storage, read and write throughput | Distribute subsets of data across independent database instances     |

These techniques can be combined — each shard can have its own replicas to provide both scalability and high availability.

---

[← Previous: Row-Oriented Storage in Relational Databases](35_storage_layout.md) | [Next: Database Replication →](37_database_replication.md)
