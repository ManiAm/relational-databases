# Database Connectivity

As described in [RDBMS Architecture](01_database.md#rdbms-architecture), relational databases follow one of two architectures: **client-server** (MySQL, PostgreSQL, SQL Server, Oracle) or **embedded** (SQLite). The way an application connects to and communicates with the database depends on which architecture the DBMS uses. In practice, database connectivity involves several layers stacked on top of each other:

| Layer                      | Purpose                                              | Examples                                    |
| -------------------------- | ---------------------------------------------------- | ------------------------------------------- |
| **ORM** (Object-Relational Mapping) | Maps relational data to programming language objects | SQLAlchemy ORM, Hibernate, Django ORM |
| **Database abstraction**   | Provides a higher-level query and schema interface   | SQLAlchemy Core, Doctrine DBAL              |
| **Database access API**    | Defines a standardized programming interface         | Python DB-API 2.0, JDBC, ODBC               |
| **Database driver**        | Implements connectivity to a specific database       | psycopg, pgJDBC                             |
| **Communication protocol** | Defines how clients and servers exchange messages    | PostgreSQL protocol, MySQL protocol         |
| **DBMS**                   | Executes queries and manages data                    | PostgreSQL, MySQL, SQL Server               |

This document focuses on **database drivers** and **database access APIs**, along with related topics such as connection strings and connection pooling. Communication protocols (wire protocols) are low-level details handled by the driver — they are outside the scope of this project. Working with the driver directly is covered in [Python Database Access](26_python_database_access.md). The top two layers (database abstraction and ORM) are covered in [SQLAlchemy and ORM](27_python_sqlalchemy.md).

## Why Drivers Are Needed

### Client-Server Databases

In a client-server database, the DBMS runs as a **separate server process** — often on a remote machine, or at least in a separate process on the same machine. The application runs as a separate process and needs to communicate with this server to read or write data.

The problem is that client-server databases communicate using database-specific **wire protocols** — structured message formats used to exchange commands, results, authentication information, and other data over a network or local communication channel. Some databases share compatible protocols (e.g., MySQL and MariaDB), while others use entirely distinct protocols.

| Database        | Wire Protocol                           |
| --------------- | --------------------------------------- |
| MySQL / MariaDB | MySQL client-server protocol            |
| PostgreSQL      | PostgreSQL frontend/backend protocol    |
| SQL Server      | Tabular Data Stream (TDS)               |
| Oracle          | Oracle Net / TTC                        |

Application languages like Python, Java, and C# have no built-in knowledge of these protocols. Without some intermediary, the application would have to:

- Open raw TCP sockets and construct protocol-level messages by hand
- Handle authentication, encryption (TLS — Transport Layer Security), and session management
- Serialize and deserialize data types between the programming language and the database
- Manage connection lifecycles, timeouts, and error recovery

This is where the **database driver** comes in. The driver handles all of the low-level communication details and exposes a simple, high-level API — typically methods like `connect()`, `execute()`, `fetch()`, and `close()`.

```text
Application Code
    │
    │  API calls (connect, execute, fetch)
    ▼
Driver
    │
    │  Database wire protocol (TCP/socket)
    ▼
DBMS Server
    │
    ▼
Database (tables, indexes, data files)
```

1. The application calls the driver's API to open a connection (providing host, port, credentials, and database name).
2. The driver establishes a network connection to the DBMS server.
3. The application sends SQL statements through the driver's `execute()` method.
4. The driver serializes the query into the DBMS wire protocol, sends it, and reads the response.
5. Results are returned to the application as language-native data structures (rows, objects, etc.).
6. The connection is closed when no longer needed, or returned to a connection pool for reuse.

### Embedded Databases

In an embedded database like SQLite, there is no separate server and no network communication. The database engine is a library linked directly into the application process, and queries are executed through local function calls. Applications can interact directly with the database engine's native API or through a language-specific driver or binding:

- A C or C++ application can call SQLite's native C API (e.g., `sqlite3_open()`, `sqlite3_exec()`) directly, without an additional driver.

- Applications in other languages typically use a **language binding** — a driver that wraps the native library and exposes it through the conventions of that language. For example, Python's `sqlite3` module provides an interface to the underlying C-based SQLite library.

```text
Application Code
    │
    │  API calls (connect, execute, fetch)
    ▼
Language Binding (e.g., Python sqlite3 module)
    │
    │  Local function calls
    ▼
Database Engine (e.g., SQLite C library)
    │
    │  Direct file I/O
    ▼
Database File (or in-memory database)
```

> **Note:** In C or C++, the application calls the SQLite library directly, so the "language binding" layer in the diagram above does not apply.

1. The application calls the driver's API (e.g., `sqlite3.connect()` in Python) to open or create a database file.
2. The language binding forwards the call to the embedded SQLite library as a local function call.
3. The application sends SQL statements through the driver's `execute()` method.
4. The SQLite library reads from and writes to the database file (or in-memory database) directly.
5. Results are returned to the application as language-native data structures.
6. The connection is closed when no longer needed.

## Database-Specific Drivers

A database-specific driver is built for one DBMS. It communicates using that system's wire protocol and provides access to database-specific features.

| Database   | Language | Driver Examples                                    |
| ---------- | -------- | -------------------------------------------------- |
| MySQL      | Python   | `mysql-connector-python`, `PyMySQL`                |
| MySQL      | Java     | MySQL Connector/J                                  |
| MySQL      | PHP      | `mysqli`, `PDO_MYSQL`                              |
| PostgreSQL | Python   | `psycopg`, `psycopg2`, `asyncpg`                   |
| PostgreSQL | Java     | pgJDBC                                             |
| SQL Server | Python   | `pymssql`                                          |
| SQL Server | .NET     | `Microsoft.Data.SqlClient`                         |
| Oracle     | Python   | `oracledb`                                         |
| MariaDB    | Python   | `mariadb`                                          |
| SQLite     | Python   | `sqlite3` (standard library; embedded, no network) |

> **Notes:**
> - `psycopg` (Psycopg 3) is the newer generation of `psycopg2` and is recommended for new projects.
> - `oracledb` (python-oracledb) is the successor to `cx_Oracle`.
> - `PDO_MYSQL` implements PHP's PDO database access interface.
> - The `sqlite3` module provides Python bindings to the embedded SQLite engine rather than a network driver.

## Standard Database Access APIs

Standard APIs define a common programming interface that reduces application dependency on a specific database driver. Each DBMS vendor (or community) provides a driver that implements the standard API.

Multiple drivers can implement the same standard API, making it easier to switch between databases. However, switching databases may still require application changes because SQL dialects, connection parameters, parameter placeholders, data types, transaction behavior, and database-specific features can differ. Standard APIs improve portability but do not guarantee complete database independence.

| Standard API / Framework | Ecosystem                    | Example Implementations                                 |
| ------------------------ | ---------------------------- | ------------------------------------------------------- |
| DB-API 2.0 (PEP 249)     | Python                       | `psycopg`, `PyMySQL`, `sqlite3`                         |
| ODBC                     | Language-independent (C API) | Microsoft ODBC Driver for SQL Server, MySQL ODBC Driver |
| JDBC (Java Database Connectivity) | Java / JVM              | MySQL Connector/J, pgJDBC                               |
| ADO.NET                  | .NET                         | Npgsql, Microsoft.Data.SqlClient                        |
| PDO (PHP Data Objects)   | PHP                          | PDO_MYSQL, PDO_PGSQL                                    |

### DB-API 2.0 (PEP 249)

**Python DB-API 2.0** is a standard specification for database access in Python, defined by [PEP 249](https://peps.python.org/pep-0249/). It defines a common set of classes and methods that compliant drivers must implement, so Python code that uses one DB-API driver looks nearly identical to code that uses another.

Key methods:

- `connect()` — establish a database connection
- `cursor()` — create a cursor for executing queries
- `execute()` — run a SQL statement through a cursor
- `fetchone()` — retrieve one result row
- `fetchall()` — retrieve all remaining result rows
- `commit()` — commit the current transaction
- `rollback()` — roll back the current transaction
- `close()` — close a cursor or connection

Examples of DB-API-compliant drivers include `sqlite3`, `psycopg`, `PyMySQL`, `mysql.connector`, and `pyodbc`.

DB-API standardizes the programming interface, not the underlying wire protocol or SQL dialect. Connection parameters, SQL syntax details, and database-specific features may still differ between drivers.

> **Note:** Not every Python database driver implements DB-API. For example, `asyncpg` provides its own asynchronous API.

### ODBC (Open Database Connectivity)

**ODBC** is a cross-platform, language-independent standard API (originally from Microsoft, now widely adopted) that allows an application to connect to any database that has an ODBC driver installed on the system.

```text
Application  →  ODBC Driver Manager  →  Database-Specific ODBC Driver  →  DBMS
```

- The application code is written against the ODBC API, not a specific database.
- An **ODBC Driver Manager** (built into Windows; `unixODBC` on Linux/macOS) routes calls to the correct driver.
- A **DSN (Data Source Name)** — a named configuration entry — or a connection string identifies which database to connect to.

<img src="../pics/python-ODBC.png" alt="ODBC architecture across languages" width="650">

> **Note:** The JDBC-ODBC Bridge shown above was removed in Java 8 (JDK 8). Modern Java applications use native JDBC drivers (e.g., MySQL Connector/J, pgJDBC) that communicate directly with the DBMS without going through ODBC.

**ODBC in Python**

In Python, the `pyodbc` library acts as a bridge between Python's DB-API 2.0 interface and the system's ODBC layer:

```python
import pyodbc

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=mydb;"
    "UID=user;PWD=password"
)
```

> **Notes:**
> - Installing `pyodbc` alone does not install the database-specific ODBC driver. The appropriate ODBC driver (e.g., Microsoft ODBC Driver for SQL Server) must be installed separately on the system.
> - ODBC Driver 18 for SQL Server enables encryption by default. The connection may fail if the server does not present a trusted certificate.

Although many modern applications prefer database-specific drivers or language-specific APIs such as JDBC and Python DB-API, ODBC remains widely used and actively supported — particularly in enterprise applications, business intelligence (BI) tools, data analytics, ETL (Extract, Transform, Load) pipelines, and cross-database integration. Modern tools such as Microsoft Excel, Power BI, and Python's `pyodbc` continue to rely on ODBC connectivity, and major database vendors continue to maintain their ODBC drivers. ODBC is a mature technology, not an obsolete one.


## Example: Bundled Connectors

DBMS vendors often bundle connectors (drivers) for multiple programming languages as part of their installation package. For example, the MySQL Installer for Windows includes the database server along with connectors for ODBC, C++, Java (Connector/J), .NET, and Python:

<img src="../pics/mysql_installer.png" alt="MySQL Installer showing bundled connectors" width="650">

Each connector allows applications written in that language to connect to the MySQL server. The application and database server can be on the same machine or communicate across the network. Other database systems distribute their connectors similarly — PostgreSQL drivers such as `psycopg` and pgJDBC are available through language-specific package managers (pip, Maven), while SQL Server drivers are available through NuGet, pip, and direct downloads from Microsoft.

## Connection Strings

A **connection string** is a text value that provides all the parameters needed to establish a database connection — such as the server address, database name, and credentials. The exact format varies by technology. Drivers may also accept individual parameters, configuration objects, or other mechanisms.

For client-server databases, typical parameters include:

| Parameter | Description                           | Example                                  |
| --------- | ------------------------------------- | ---------------------------------------- |
| Host      | The server address                    | `localhost`, `10.0.1.50`                 |
| Port      | The network port the DBMS listens on  | `3306` (MySQL), `5432` (PostgreSQL)      |
| Database  | The target database name              | `mydb`                                   |
| User      | The authentication username           | `app_user`                               |
| Password  | The authentication password           | *(use environment variables or secrets)* |
| Driver    | (ODBC) Which driver to use; JDBC selects the driver based on the URL scheme | `ODBC Driver 18 for SQL Server` |
| Options   | TLS, timeout, charset, pool size, etc.| `sslmode=verify-full`                    |

> **Notes:**
> - The **Database** parameter selects which database to connect to. In PostgreSQL, tables are further organized into [schemas](05_relational_database_concepts.md#schemas) within that database — the schema is selected separately (via `search_path` or dot notation in queries), not through the connection string.
> - Embedded databases like SQLite do not use these parameters — a connection requires only a file path (e.g., `sqlite3.connect('mydb.db')`).

Example connection strings and API calls:

| Technology         | Connection String / API Example                                      |
| ------------------ | -------------------------------------------------------------------- |
| psycopg (Python)   | `host=localhost port=5432 dbname=mydb user=user password=pass`       |
| PyMySQL (Python)   | `pymysql.connect(host='localhost', port=3306, database='mydb', ...)` |
| sqlite3 (Python)   | `sqlite3.connect('mydb.db')` or `sqlite3.connect(':memory:')`        |
| JDBC / MySQL       | `jdbc:mysql://localhost:3306/mydb`                                   |
| JDBC / MySQL (TLS) | `jdbc:mysql://db.example.com:3306/mydb?sslMode=VERIFY_IDENTITY`     |
| ODBC / SQL Server  | `DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=mydb;UID=user;PWD=pass` |
| ADO.NET (C#)       | `Server=localhost;Database=mydb;User Id=user;Password=pass;`         |

> **Notes:**
> - MySQL's `sslMode=VERIFY_IDENTITY` requires encryption and validates the server's certificate and hostname.
> - PostgreSQL's `sslmode=verify-full` is the equivalent — it requires encryption, verifies the certificate chain, and verifies the server hostname. Use `verify-full` (not just `require`) for production deployments with correctly configured certificates.
> - Avoid hardcoding passwords in source code.

## Default Ports

Each client-server DBMS listens on a well-known default TCP port. Knowing default ports is useful when configuring connection strings and firewall rules.

| DBMS            | Default TCP Port | Notes                       |
| --------------- |:----------------:| --------------------------- |
| MySQL / MariaDB | 3306             | Standard client connections |
| PostgreSQL      | 5432             | Standard client connections |
| SQL Server      | 1433             | Default instance            |
| Oracle          | 1521             | Oracle Net Listener         |
| SQLite          | N/A              | Embedded; no network port   |

> **Note:** SQL Server named instances may use dynamic ports by default. All ports listed above are configurable — the DBMS installer or configuration file typically allows changing the default port.

**Example: MySQL Port Configuration**

The MySQL Installer allows configuring the port during setup:

<img src="../pics/mysql_port.png" alt="MySQL Installer port configuration" width="650">

- **Port 3306** is the default port for the classic MySQL client-server protocol. It is used by the `mysql` client, MySQL Connectors, and utilities such as `mysqldump` and `mysqlpump`.

- **Port 33060** is the default port for MySQL's **X Protocol** — a newer protocol designed to support asynchronous operations, CRUD-style access, and JSON document handling alongside traditional SQL. The X Protocol port is calculated by multiplying the classic protocol port by 10 (e.g., 3306 × 10 = 33060). X Protocol is used by MySQL Shell, MySQL Connectors, and MySQL Router.

## Connection Pooling

For client-server databases, opening a new connection is expensive — it involves a TCP handshake, authentication, and session setup. Creating a fresh connection for every query would waste time and resources. **Connection pooling** solves this by maintaining a set of open, reusable connections.

Returning a connection to the pool releases the application's logical handle without closing the underlying physical database connection. The pool may roll back unfinished transactions and perform other cleanup before making the connection available to another task. The exact reset behavior depends on the pool implementation.

- When a task needs a connection, it **borrows** one from the pool instead of opening a new one.
- When the task is done, it **returns** the connection to the pool rather than closing it.

<img src="../pics/connection-pooling.png" alt="Connection pooling diagram" width="500">

Additional considerations:

- Connections may be created lazily (on demand) rather than all at startup.
- When the pool is exhausted, new requests may wait or time out.
- Maximum connection counts must be configured carefully to avoid overwhelming the database server.
- Health checks, idle timeouts, connection recycling, and reset behavior depend on the pool implementation.

> **Note:** Connection pooling can also be used with embedded databases. For example, SQLAlchemy uses a connection pool by default for file-based SQLite databases. However, pooling does not remove SQLite's single-writer limitation — it only manages the reuse of connection objects.

Common pooling mechanisms:

| Technology               | Pooling Mechanism                                                         |
| ------------------------ | ------------------------------------------------------------------------- |
| HikariCP (Java)          | JDBC connection pooling library                                           |
| Psycopg 3                | `psycopg_pool` package                                                    |
| asyncpg                  | Built-in asynchronous connection pool                                     |
| PgBouncer                | External PostgreSQL connection pooler (runs as a separate process)        |
| Microsoft.Data.SqlClient | Built-in connection pooling, enabled by default                           |

---

[← Previous: Database](01_database.md) | [Next: Choosing an RDBMS →](03_choosing_rdbms.md)
