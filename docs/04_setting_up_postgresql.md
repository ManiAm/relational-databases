# Setting Up PostgreSQL

This document walks through running PostgreSQL in Docker, connecting from the host machine, connecting with Python, and using database GUI tools. By the end, you will have a working PostgreSQL instance and know how to interact with it from the command line, Python code, and a graphical interface.

## Running PostgreSQL in Docker

Docker is the quickest way to get PostgreSQL running without installing it directly on your system. If you do not already have Docker installed, follow the [official installation guide](https://docs.docker.com/get-docker/) for your platform.

Pull the official PostgreSQL image:

```bash
docker pull postgres:19
```

Create and start a PostgreSQL container with port publishing and a named volume from the start. This ensures the database is accessible from the host and that data persists across container restarts:

```bash
docker run --name pg-container \
  -e POSTGRES_PASSWORD=mysecretpassword \
  -d \
  -p 127.0.0.1:5432:5432 \
  -v pgdata:/var/lib/postgresql \
  postgres:19
```

- `-e POSTGRES_PASSWORD=mysecretpassword` — sets the password for the initial `postgres` superuser. This is required when initializing a new database with the default authentication configuration.
- `-d` — runs the container in detached (background) mode.
- `-p 127.0.0.1:5432:5432` — publishes port 5432 on the host's loopback interface, allowing connections from the host via `localhost`.
- `-v pgdata:/var/lib/postgresql` — mounts a Docker-managed named volume for data persistence (see [Data Persistence](#data-persistence) below).

Check if the container is running:

```bash
docker ps
```

You should see `pg-container` listed with status `Up`.

To verify that PostgreSQL is ready to accept connections (not just that the container is running):

```bash
docker exec pg-container pg_isready -h 127.0.0.1 -U postgres
```

### Environment Variables

The following environment variables configure the database during its **first initialization only**. If the container is restarted or recreated with an existing data directory (from a named volume), these variables are ignored — they do not modify existing users, passwords, or databases.

| Variable            | Default                  | Description                                           |
|---------------------|--------------------------|-------------------------------------------------------|
| `POSTGRES_PASSWORD` | Required for default initialization | Password for the initial superuser     |
| `POSTGRES_USER`     | `postgres`               | Name of the initial superuser                         |
| `POSTGRES_DB`       | Same as `POSTGRES_USER`  | Name of the database created during initialization    |

### Accessing the PostgreSQL Shell

Use `docker exec` to open an interactive `psql` session inside the running container:

```bash
docker exec -it pg-container psql -U postgres
```

`psql` is the standard PostgreSQL command-line client. The `-it` flags allocate an interactive terminal so you can type commands directly. Once connected, you can run SQL commands:

```sql
-- List existing databases
\l

-- Create a new database
CREATE DATABASE mydb;

-- Connect to it
\c mydb

-- Create a table
CREATE TABLE greeting (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    message TEXT
);

-- Insert a row
INSERT INTO greeting (message) VALUES ('Hello, PostgreSQL!');

-- Query the table
SELECT * FROM greeting;

-- Exit psql
\q
```

> **Note:** Commands starting with a backslash (`\l`, `\c`, `\q`) are **psql meta-commands** — they are interpreted by the `psql` client, not the database server. All other commands above (`CREATE DATABASE`, `CREATE TABLE`, `INSERT`, `SELECT`) are standard SQL statements processed by the PostgreSQL server.

### Port Publishing

The `-p` flag in `docker run` controls how the container's internal port is made accessible on the host machine:

| Port Mapping                | Accessibility                                              |
|-----------------------------|------------------------------------------------------------|
| No `-p`                     | No published host port; accessible only from within Docker |
| `-p 5432:5432`              | Published on all host network interfaces                   |
| `-p 127.0.0.1:5432:5432`   | Published on the host's IPv4 loopback interface only       |

For local development, binding to `127.0.0.1` is recommended to prevent unintended network exposure.

### Data Persistence

By default, the official PostgreSQL Docker image creates an anonymous volume for the data directory. An anonymous volume is tied to a specific container and is not automatically reused if the container is removed and recreated. Using a **named volume** ensures that data survives container removal and can be reattached to a new container:

```bash
-v pgdata:/var/lib/postgresql
```

> **Note:** Starting with PostgreSQL 18, the official Docker image uses a version-specific data directory under `/var/lib/postgresql/` (e.g., `/var/lib/postgresql/19/docker` for PostgreSQL 19). The named volume should be mounted at `/var/lib/postgresql` — not at `/var/lib/postgresql/data`, which was the convention for PostgreSQL 17 and earlier.

| PostgreSQL Image Version | Volume Mount             | Default `PGDATA`                       |
|--------------------------|--------------------------|----------------------------------------|
| 17 and earlier           | `/var/lib/postgresql/data` | `/var/lib/postgresql/data`           |
| 18                       | `/var/lib/postgresql`    | `/var/lib/postgresql/18/docker`        |
| 19                       | `/var/lib/postgresql`    | `/var/lib/postgresql/19/docker`        |

## Connecting from the Host

Since the container was started with `-p 127.0.0.1:5432:5432`, PostgreSQL is accessible from the host machine on `localhost` port `5432`. The previous section used `docker exec` to run `psql` *inside* the container. This section shows how to connect *from the host* using a locally installed client.

### Using psql from the Host

Install the PostgreSQL client tools on the host. For example, on Ubuntu/Debian:

```bash
sudo apt-get update
sudo apt-get install postgresql-client
```

Then connect to the server:

```bash
psql -h localhost -p 5432 -U postgres
```

Enter the password (`mysecretpassword`) when prompted. Once connected, you have the same `psql` prompt as when using `docker exec`, and can run the same SQL commands and meta-commands.

> **Note:** If you need to connect from a different machine on the same network, the container must be published on all interfaces (`-p 5432:5432` instead of `-p 127.0.0.1:5432:5432`), and you must use the IP address of the host machine running the Docker container.

## Connecting with Python

As described in [Database Connectivity](02_database_connectivity.md), Python applications use a **database driver** to communicate with a database server. The recommended driver for PostgreSQL is **Psycopg 3** (`psycopg`), which implements Python's DB-API 2.0 standard (PEP 249).

### Installing the Driver

```bash
pip install "psycopg[binary]"
```

The `[binary]` extra installs a precompiled C implementation of Psycopg along with the required client libraries, including `libpq`. No separate system-level PostgreSQL library installation is required.

Psycopg 3 offers three installation options:

| Installation                  | Implementation                                              | System `libpq` Required |
|-------------------------------|-------------------------------------------------------------|:-----------------------:|
| `pip install "psycopg[binary]"` | Precompiled C implementation with bundled dependencies    | No                      |
| `pip install "psycopg[c]"`   | Locally compiled C implementation linked against system libraries | Yes              |
| `pip install psycopg`        | Pure Python implementation                                  | Yes                     |

The `[binary]` option is the most convenient for development and getting started. The Psycopg documentation recommends `[c]` for production installations where system-managed library updates are desirable.

### Connecting and Running Queries

```python
import psycopg

# Connect to the PostgreSQL server
conn = psycopg.connect(
    host="localhost",
    port=5432,
    dbname="mydb",
    user="postgres",
    password="mysecretpassword"
)

# Create a cursor and execute a query
cur = conn.cursor()
cur.execute("SELECT id, message FROM greeting")

# Fetch and print results
rows = cur.fetchall()
for row in rows:
    print(row)

# Clean up
cur.close()
conn.close()
```

Output:

```text
(1, 'Hello, PostgreSQL!')
```

> **Note:** In Psycopg 3, `autocommit` is disabled by default, so every database operation — including `SELECT` — implicitly starts a transaction. When managing connections manually (without a context manager), you must call `conn.commit()` to persist changes or `conn.rollback()` to discard them before closing the connection.

### Using a Context Manager

Python's `with` statement can manage the connection lifecycle automatically, ensuring that transactions are committed or rolled back and that resources are cleaned up.

When the connection context manager exits:

- If no exception occurs, the pending transaction is **committed**.
- If an exception propagates out of the block, the pending transaction is **rolled back**.
- The connection is **closed** in either case.

```python
import psycopg

with psycopg.connect(
    host="localhost", port=5432,
    dbname="mydb", user="postgres",
    password="mysecretpassword"
) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT id, message FROM greeting")
        for row in cur.fetchall():
            print(row)
```

> **Notes:**
> - The cursor context manager closes the cursor automatically when its block exits.
> - Avoid hardcoding database passwords in source code. Use environment variables, configuration files, or a secrets manager instead.
> - For more on Python database access, including parameterized queries, transactions, and ORMs, see [Python Database Access](26_python_database_access.md).

## Database GUI Tools

A **database GUI tool** provides a graphical interface for connecting to, querying, and managing databases. GUI tools are particularly helpful for beginners, as they let you browse tables, write queries with syntax highlighting, and inspect results visually — without memorizing command-line syntax.

### pgAdmin (PostgreSQL)

[pgAdmin](https://www.pgadmin.org/) is the most widely used open-source administration and development tool for PostgreSQL.

- **Platforms:** Windows, macOS, Linux, and Docker
- **Key features:** SQL editor, query tool, server dashboard, backup/restore, and role management
- Designed specifically for PostgreSQL — provides deep integration with PostgreSQL-specific features

### DBeaver (Multi-Database)

[DBeaver](https://dbeaver.io/) is a universal database client that supports MySQL, PostgreSQL, Oracle, SQL Server, SQLite, and many more through JDBC drivers.

- **Editions:** Community (free and open-source) and commercial PRO editions, including Lite, Enterprise, and Ultimate
- **Platforms:** Windows, macOS, Linux
- **Key features:** SQL editor, ER diagrams, data import/export, and database administration
- A good choice for developers, DBAs, and analysts who work with multiple database systems

### Connecting a GUI Tool

To connect pgAdmin or DBeaver to the PostgreSQL container created above, use the following settings:

| Parameter | Value               |
|-----------|---------------------|
| Host      | `127.0.0.1`         |
| Port      | `5432`              |
| Database  | `mydb`              |
| Username  | `postgres`          |
| Password  | `mysecretpassword`  |

---

[← Previous: Choosing an RDBMS](03_choosing_rdbms.md) | [Next: Relational Database Concepts →](05_relational_database_concepts.md)
