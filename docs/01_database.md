# Database

A **database** is an organized collection of data that is stored, managed, and accessed electronically. Databases are used in a wide range of applications, from simple data storage (e.g., contacts on a phone) to complex systems (e.g., banking, e-commerce, and cloud services).

## Database vs. DBMS

A **Database Management System (DBMS)** is the software used to create, manage, and interact with databases. While a database is the data itself, a DBMS is the tool that lets users and applications work with that data.

<img src="../pics/DBMS.png" alt="Database vs DBMS" width="650">

| Feature                 | Database                                          | DBMS                                                         |
|-------------------------|---------------------------------------------------|--------------------------------------------------------------|
| **Definition**          | An organized collection of data                   | Software that manages and interacts with databases           |
| **Function**            | Stores and organizes data                         | Facilitates data manipulation, retrieval, and management     |
| **Data Handling**       | Contains data and its associated structures       | Manages data and enforces supported integrity constraints    |
| **Query Execution**     | Cannot process queries directly                   | Supports a query language (such as SQL) for data operations  |
| **User Interaction**    | No direct user interaction                        | Users interact through queries, commands, or a GUI           |
| **Concurrency Control** | Not responsible for managing concurrency          | Coordinates concurrent access and transactions               |
| **Backup & Recovery**   | Data that needs protection and recovery           | May provide backup and recovery mechanisms                   |
| **Security**            | May contain sensitive data and security metadata  | Provides security mechanisms depending on the DBMS           |
| **Examples**            | Data tables, records, and files                   | MySQL, PostgreSQL, Oracle, SQL Server                        |

> **Note:** The capabilities listed above (concurrency control, backup, security, etc.) vary by DBMS implementation. For example, SQLite does not implement SQL-level user permissions through `GRANT` and `REVOKE` — it relies on operating system file permissions instead.

## Database Categories

Databases can be broadly classified into two categories.

| Category                   | Data Model                 | Examples                                          |
|----------------------------|----------------------------|---------------------------------------------------|
| **Relational**             | Tables with rows & columns | Oracle, SQL Server, PostgreSQL, MySQL, SQLite     |
| **Non-relational (NoSQL)** | Alternative data models    | Redis (Key-value), MongoDB (Document), Cassandra (Wide-column), Neo4j (Graph) |

> Some modern database systems support multiple data models.

This guide focuses on relational databases. For an introduction to NoSQL databases, see [NoSQL Databases](https://github.com/ManiAm/nosql-databases).

## Relational Databases

A **relational database** organizes data into tables made up of rows and columns, similar to a spreadsheet. Each table represents a *relation* in the relational data model — the term "relational" comes from this mathematical concept, not from relationships between tables. Tables can be associated with one another using keys, such as primary keys and foreign keys. See [Relational Database Concepts](05_relational_database_concepts.md) for details.

A DBMS designed for relational databases is called a **Relational Database Management System (RDBMS)**. Examples include MySQL, PostgreSQL, Oracle, SQL Server, and SQLite. Throughout this guide, the terms DBMS and RDBMS are used depending on context.

**[SQL (Structured Query Language)](06_sql.md)** is the standard language used to create, modify, and retrieve data from relational databases, as well as manage user access and permissions. Individual RDBMSs implement different SQL dialects with vendor-specific extensions.

Relational databases have been around for decades, resulting in a mature ecosystem with extensive tooling and large communities.

### Popular Relational DBMS

These are traditional single-node relational databases. Each handles all data storage, queries, and transactions on one machine — either as a separate server process (e.g., MySQL, PostgreSQL) or as a library embedded in the application (e.g., SQLite). See [RDBMS Architecture](#rdbms-architecture) for the difference. They are the most widely used type of database and cover the majority of application needs.

| DBMS                    | Initial Release |                                                             |
|-------------------------|:---------------:|:-----------------------------------------------------------:|
| Oracle DB               | 1979            | <img src="../pics/db/oracle.png" width="100"/>              |
| IBM DB2                 | 1983            | <img src="../pics/db/ibm_db2.png" width="80"/>              |
| Microsoft SQL Server    | 1989            | <img src="../pics/db/ms_sql_server.png" width="120"/>       |
| Microsoft Access (JET)  | 1992            | <img src="../pics/db/access.png" width="90"/>               |
| MySQL                   | 1995            | <img src="../pics/db/MySQL.png" width="120"/>               |
| PostgreSQL              | 1996 *          | <img src="../pics/db/postgresql.png" width="120"/>          |
| SQLite                  | 2000            | <img src="../pics/db/sqlite.png" width="120"/>              |
| MariaDB                 | 2009            | <img src="../pics/db/mariadb.png" width="110"/>             |

> \* PostgreSQL's predecessor, POSTGRES, was first released in 1989 at UC Berkeley. SQL support was introduced in its successor, Postgres95, before the project was renamed PostgreSQL in 1996.

These are **distributed SQL** (also called NewSQL) databases. They use the same relational model and SQL, but are designed from the ground up to run across multiple nodes with built-in replication, distribution, and survivability. See [Distributed SQL](38_distributed_sql.md) for details.

| DBMS                    | Initial Release |                                                             |
|-------------------------|:---------------:|:-----------------------------------------------------------:|
| Google Spanner          | 2012 *          | <img src="../pics/db/google_spanner.png" width="95"/>       |
| CockroachDB             | 2015 **         | <img src="../pics/db/cockroachdb.png" width="200"/>         |
| TiDB                    | 2015            | <img src="../pics/db/tidb.png" width="90"/>                 |
| YugabyteDB              | 2017            | <img src="../pics/db/yugabytedb.png" width="90"/>           |

> \* 2012 refers to the publication of the original Google Spanner research paper. Cloud Spanner became generally available in 2017.

> \*\* CockroachDB was first released in 2015, with the production-ready v1.0 following in May 2017.

The databases listed above use **row-oriented storage** — they store each row's columns together on disk, a layout optimized for transactional workloads. A different approach, **column-oriented storage**, stores each column separately and is designed for analytical workloads. These databases are purpose-built for scanning large volumes of data quickly. See [Column-Oriented Storage](41_column_oriented_storage.md) for details.

| DBMS                    | Initial Release |                                                             |
|-------------------------|:---------------:|:-----------------------------------------------------------:|
| Google BigQuery         | 2011            | <img src="../pics/db/bigquery.png" width="90"/>             |
| Apache Druid            | 2011            | <img src="../pics/db/druid.png" width="120"/>               |
| Amazon Redshift         | 2012            | <img src="../pics/db/redshift.png" width="150"/>            |
| Snowflake               | 2014            | <img src="../pics/db/snowflake.png" width="100"/>           |
| ClickHouse              | 2016            | <img src="../pics/db/click_house.png" width="120"/>         |
| DuckDB                  | 2019            | <img src="../pics/db/duckDB.png" width="100"/>              |


## RDBMS Architecture

Most relational databases use a **client-server** architecture. SQLite is a notable exception — it uses an **embedded** architecture. Understanding the difference is key to choosing the right database for a project.

<img src="../pics/rdb-arch.png" alt="Client-server vs embedded architecture" width="800">

### Client-Server Architecture

In a client-server database (MySQL, PostgreSQL, Oracle, SQL Server, MariaDB), the database engine runs as a **separate server process** — often on a dedicated machine. Applications connect to it over a network (TCP/IP) or a local socket.

**How it works:**

1. The application uses a database driver to open a connection to the server (see [Database Connectivity](02_database_connectivity.md)).
2. The application sends SQL statements over the connection.
3. The server parses, optimizes, and executes the query.
4. Results are sent back to the application over the same connection.
5. The server manages all storage, locking, and recovery internally.

**Key characteristics:**

- Multiple applications and users can connect at the same time.
- The server coordinates concurrent reads and writes.
- Built-in user authentication, roles, and permissions.
- Requires installation, configuration, and ongoing administration.
- Process isolation provides better protection against client-side software bugs. Transaction management and recovery mechanisms help protect database consistency when applications crash.

### Embedded Architecture

In an embedded database (SQLite), there is **no separate server process**. The database engine is a library linked directly into the application. When the application executes a query, it is a local function call — not a network request.

**How it works:**

1. The application calls the SQLite library directly (e.g., `sqlite3_open()`, `sqlite3_exec()`).
2. The library reads from and writes to a database file on the local disk.
3. No network connection or separate database server is required.

**Key characteristics:**

- Zero configuration — no server to install, start, or administer.
- A persistent database is normally stored in a single main file, with auxiliary files depending on journaling mode. SQLite also supports in-memory databases using `:memory:`.
- Avoids network round trips and client-server communication overhead.
- No built-in user authentication — security depends on file system permissions.
- A bug in the application (e.g., a stray pointer) could potentially corrupt the database, since they share the same memory space.

### How They Handle Concurrency

Client-server databases generally support multiple concurrent read and write transactions, with the server coordinating access through concurrency control mechanisms. SQLite also supports multiple concurrent connections and readers, but allows only **one active write transaction per database file** at a time. In WAL mode, readers and a writer can operate concurrently.

> For a deeper look at how databases manage concurrent access, see [Database Internals: Concurrency & WAL](24_concurrency_and_wal.md).

### Summary

| Aspect                | Client-Server (MySQL, PostgreSQL, etc.) | Embedded (SQLite)                        |
|-----------------------|-----------------------------------------|------------------------------------------|
| **Server process**    | Separate, long-running process          | Library inside the application           |
| **Connection method** | Network (TCP/IP) or local socket        | Direct function calls, local file I/O    |
| **Concurrent readers**| Yes                                     | Yes                                      |
| **Concurrent writers**| Yes (coordinated by the server)         | One active writer per database file      |
| **Crash recovery**    | Built-in transaction recovery           | Rollback journal or WAL ([details](24_concurrency_and_wal.md)) |
| **User management**   | Built-in (SQL `GRANT`/`REVOKE`)         | None (relies on OS file permissions)     |
| **Administration**    | Required (installation, backups, tuning)| Minimal; file-based or online backups via Backup API / `VACUUM INTO` |
| **Best for**          | Multi-user, server-based applications   | Mobile, desktop, IoT, embedded systems   |

---

[Next: Database Connectivity →](02_database_connectivity.md)
