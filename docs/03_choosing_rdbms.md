# Choosing an RDBMS

There is no single best relational database for every application. The right choice depends on the application architecture, workload, scalability requirements, available features, operational complexity, licensing costs, and existing technology ecosystem.

## RDBMS Comparison

The table below compares the most commonly used relational database systems across key technical characteristics.

| Feature                    | **Oracle**       | **SQL Server**                           | **MySQL**                                   | **PostgreSQL**       | **SQLite**                 | **MariaDB**                            |
|----------------------------|------------------|------------------------------------------|---------------------------------------------|----------------------|----------------------------|----------------------------------------|
| **Common Use Cases**       | Enterprise systems| Enterprise applications, BI             | Web and transactional applications          | General-purpose, complex queries | Embedded and local storage | General-purpose, MySQL-compatible apps |
| **Architecture**           | Client-server    | Client-server                            | Client-server                               | Client-server        | Embedded                   | Client-server                          |
| **License**                | Proprietary      | Proprietary                              | GPL / Commercial                            | PostgreSQL License   | Public Domain              | GPL (Community Server)                 |
| **Free Edition**           | Yes              | Yes                                      | Yes                                         | Yes                  | Yes                        | Yes                                    |
| **ACID Transactions**      | Yes              | Yes                                      | Yes (InnoDB)                                | Yes                  | Yes                        | Yes (InnoDB)                           |
| **User & Role Management** | Yes              | Yes                                      | Yes                                         | Yes                  | No built-in SQL users      | Yes                                    |
| **Stored Procedures**      | Yes              | Yes                                      | Yes                                         | Yes                  | No                         | Yes                                    |
| **Concurrent Writes**      | Yes              | Yes                                      | Yes                                         | Yes                  | One active writer per database file | Yes                             |
| **Replication**            | Data Guard (Enterprise Edition) | Availability Groups, replication  | Source-replica, Group Replication            | Streaming, logical   | No built-in replication    | Primary-replica, Galera Cluster        |

> **Note:** Feature availability may vary depending on the database version, edition, storage engine, and configuration.

## SQLite — Embedded & Local Storage

Choose SQLite when the database can run directly within the application without requiring a separate database server.

- Ideal for mobile applications, desktop applications, IoT devices, embedded systems, and prototyping
- Also used internally by system tools (e.g., [RPM package manager](https://github.com/ManiAm/linux-package-management)) and web browsers (e.g., Chrome, Firefox) for local data storage
- Suitable for web applications with modest write concurrency
- Public domain — free to use with no licensing restrictions
- Supports ACID transactions, indexing, and full-text search
- Requires minimal installation, configuration, and administration
- Supports multiple concurrent readers but only one active write transaction per database file, making it unsuitable for high concurrent write throughput
- Does not provide built-in replication, database user management, or stored procedures

## PostgreSQL — General-Purpose & Advanced Workloads

Choose PostgreSQL when a general-purpose relational database with advanced SQL capabilities, extensibility, and strong data integrity is required.

- Free and open-source under the PostgreSQL License
- Supports ACID transactions, advanced SQL queries, and complex data types
- Provides native JSON and JSONB support, advanced indexing, and full-text search
- Supports specialized workloads through extensions such as PostGIS, TimescaleDB, and Citus
- Provides built-in physical and logical replication
- Well suited for transactional, analytical, and geospatial workloads
- A strong general-purpose choice for new client-server applications

## MySQL — Web Applications & Transactional Workloads

Choose MySQL when building general-purpose transactional applications, particularly when the existing application ecosystem is designed around MySQL.

- Widely adopted in web applications, e-commerce platforms, and content management systems
- Supports ACID transactions, row-level locking, and concurrent transactions through its default InnoDB storage engine
- Supports replication and high-availability configurations
- Commonly used with the LAMP stack (Linux, Apache, MySQL, PHP/Python/Perl)
- Well supported by hosting providers, cloud platforms, and application frameworks
- Available in free Community and commercial editions
- Suitable for both small applications and large-scale production systems

## MariaDB — MySQL-Compatible Alternative

Choose MariaDB when MySQL compatibility is desirable, but MariaDB-specific features, licensing, or clustering capabilities are preferred.

- An open-source fork of MySQL — created from MySQL's codebase and developed independently
- Maintains compatibility with many MySQL applications, connectors, and tools
- Provides additional storage engines (e.g., Aria, ColumnStore) and features beyond MySQL, such as system-versioned tables
- Supports replication and multi-primary clustering through Galera Cluster
- Available in community and commercial enterprise offerings
- Modern MySQL and MariaDB versions have diverged, so migrations require compatibility testing

## Microsoft SQL Server — Microsoft Ecosystem & Enterprise Applications

Choose SQL Server when integration with Microsoft technologies or its database management ecosystem is important.

- Well suited for transactional applications, enterprise systems, reporting, and business intelligence
- Integrates with .NET, Azure, Power BI, and other Microsoft technologies
- Provides advanced security, administration, and performance analysis tools
- Supports high-availability and disaster-recovery mechanisms, including Always On Availability Groups in supported editions
- Available in free Express and commercial editions
- Features, resource limits, and licensing costs vary by edition

## Oracle Database — Enterprise & Mission-Critical Applications

Choose Oracle Database when applications require Oracle-specific capabilities, enterprise support, or integration with an existing Oracle ecosystem.

- Widely used in banking, telecommunications, ERP (Enterprise Resource Planning), and large enterprise systems
- Supports complex transactional and analytical workloads
- Provides advanced security, partitioning, backup, and recovery capabilities
- Supports high-availability and disaster-recovery technologies such as Oracle RAC and Data Guard, depending on licensing and edition
- Integrates with Oracle enterprise applications and infrastructure
- Available in free and commercial editions
- Advanced features may require additional licensing and specialized administration

## Quick Selection Guide

| Application Requirement | Recommended RDBMS |
|---|---|
| Embedded, mobile, desktop, or IoT application | SQLite |
| Local storage without a separate database server | SQLite |
| General-purpose backend or API service | PostgreSQL or MySQL |
| Advanced SQL queries and complex data models | PostgreSQL |
| Geospatial applications | PostgreSQL with PostGIS |
| Web applications with an existing MySQL ecosystem | MySQL |
| MySQL-compatible applications with MariaDB-specific requirements | MariaDB |
| Galera-based multi-primary clustering | MariaDB |
| Applications integrated with .NET and Microsoft technologies | SQL Server |
| Existing Oracle enterprise applications or Oracle-specific requirements | Oracle Database |

## Key Decision Factors

| Factor | Questions to Consider |
|---|---|
| Architecture | Does the application require an embedded or client-server database? |
| Workload | Is the workload transactional, analytical, or a mixture of both? |
| Concurrency | How many concurrent readers and writers must be supported? |
| Scalability | How will the data volume and transaction rate grow? |
| Availability | Are replication, automatic failover, or disaster recovery required? |
| Features | Are specialized data types, indexing methods, or extensions required? |
| Security | What authentication, authorization, encryption, and auditing capabilities are needed? |
| Operational Complexity | How much administration, monitoring, backup, and maintenance is acceptable? |
| Ecosystem | Which programming languages, frameworks, and infrastructure are already in use? |
| Cost | What are the licensing, infrastructure, support, and administration costs? |

> **Note:** These recommendations are guidelines, not strict rules. Most client-server relational databases can support a wide range of workloads. Actual performance and suitability depend on schema design, indexing, query patterns, hardware, configuration, and operational requirements. Benchmark representative workloads before making production decisions.

## Relational Database Rankings

See the latest rankings at [DB-Engines Relational DBMS Ranking](https://db-engines.com/en/ranking/relational+dbms).

> DB-Engines ranks database management systems by **popularity**, not by performance, reliability, or technical capabilities. The ranking considers factors such as search trends, technical discussions, and job postings. See [their methodology](https://db-engines.com/en/ranking_definition) for details.

<img src="../pics/db/db_rankings.png" width="900"/>

## RDBMS Used in This Guide

This guide uses **PostgreSQL** as the primary database for SQL examples and hands-on exercises. The choice is based on the following reasoning:

| Factor | Why PostgreSQL |
|---|---|
| **SQL standards compliance** | PostgreSQL closely follows the SQL standard, making the SQL you learn here transferable to other databases |
| **General-purpose** | Handles transactional, analytical, and mixed workloads — a single database to learn a wide range of concepts |
| **Advanced features** | Supports window functions, CTEs, JSONB, full-text search, and advanced indexing out of the box |
| **Free and open-source** | No licensing restrictions, free to install and use on any platform |
| **Learning-friendly** | Clear error messages, extensive documentation, and a large community |
| **Industry adoption** | Widely used in production — from startups to large enterprises — so the skills are directly applicable |
| **Extensibility** | A rich extension ecosystem (PostGIS, TimescaleDB, pgvector) demonstrates how a single RDBMS can serve specialized needs |

Most SQL concepts covered in this guide — `SELECT`, `JOIN`, `GROUP BY`, transactions, indexing, and normalization — are standard SQL and apply across all relational databases. Where PostgreSQL-specific syntax or behavior differs from other systems, the differences are noted.

> **Note:** SQLite is also used in selected topics (such as [Database Internals](24_concurrency_and_wal.md)) where its embedded architecture provides a useful contrast to client-server databases.

---

[← Previous: Database Connectivity](02_database_connectivity.md) | [Next: Setting Up PostgreSQL →](04_setting_up_postgresql.md)
