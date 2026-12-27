# SQLAlchemy and ORM

The [previous chapter](26_python_database_access.md) demonstrated how to interact with PostgreSQL from Python using the Psycopg driver directly — executing queries, using parameterized placeholders, and managing transactions. That approach works well, but as an application grows, writing raw SQL for every operation becomes repetitive, error-prone, and database-specific. This document introduces the top two layers in the [connectivity stack](02_database_connectivity.md#connectivity-layers) — **database abstraction** and **ORM (Object-Relational Mapper)** — using SQLAlchemy for Python.

## What Is an ORM?

An **ORM (Object-Relational Mapper)** bridges the gap between relational databases and object-oriented programming. It maps database tables to classes, rows to objects, and columns to attributes. Instead of writing SQL directly, you work with familiar language constructs.

Consider the difference between raw SQL and ORM-based code:

**Using SQL directly (via psycopg):**

```python
cur.execute(
    "INSERT INTO users (name, email) VALUES (%s, %s)",
    ("Alice", "alice@example.com")
)
conn.commit()
```

**Using an ORM (via SQLAlchemy):**

```python
user = User(name="Alice", email="alice@example.com")
session.add(user)
session.commit()
```

Both approaches insert a row into the `users` table and commit the transaction. The ORM version expresses the operation in terms of Python objects and method calls rather than SQL strings.

**Why use an ORM?**

| Benefit                | Explanation                                                                        |
| ---------------------- | ---------------------------------------------------------------------------------- |
| Reduced boilerplate    | Generates SQL for common database operations                                       |
| Database portability   | Reduces database-specific code through dialect abstraction (see [Database Portability](#database-portability)) |
| Type mapping           | Converts between Python values and database-compatible types                       |
| Type hints             | Supports static type checking through annotated ORM models                         |
| Relationship handling  | Allows related entities to be accessed through object attributes                   |
| Session management     | Tracks object changes and coordinates their persistence within transactions        |

## ORMs Across Languages

ORMs exist in every major language. The table below lists commonly used options:

| Language               | ORM / Abstraction Layer    | Underlying Driver or API                |
| ---------------------- | -------------------------- | --------------------------------------- |
| Python                 | SQLAlchemy                 | `psycopg`, `PyMySQL`, `sqlite3`, etc.   |
| Python                 | Django ORM                 | `psycopg`, `mysqlclient`, `sqlite3`     |
| Java                   | Hibernate                  | JDBC                                    |
| .NET                   | Entity Framework           | ADO.NET data providers                  |
| JavaScript / TypeScript | Sequelize, Prisma, TypeORM | Database-specific drivers or adapters   |
| Ruby                   | ActiveRecord (Rails)       | `pg`, `mysql2`, `sqlite3`               |

## SQLAlchemy

[SQLAlchemy](https://www.sqlalchemy.org/) is a database toolkit and ORM for Python. It supports multiple databases — including PostgreSQL, MySQL, SQLite, SQL Server, and Oracle — through a pluggable **dialect** system that translates operations into the SQL syntax of each target database.

### Architecture

<img src="../pics/sqlalchemy-architecture.png" alt="SQLAlchemy architecture" width="700">

SQLAlchemy consists of two main layers — **ORM** and **Core** — and relies on an underlying database driver, typically implementing Python's DB-API 2.0 specification.

#### ORM

The ORM is the highest level of abstraction and what most applications interact with. It maps Python classes to database tables and Python objects to rows. The ORM provides:

- **Declarative mapping** — defines table structures as Python classes (see [Declarative Mapping](#declarative-mapping) below)
- **Session** — tracks object changes and coordinates persistence within transactions (see [Sessions](#sessions) below)
- **Relationships** — navigates foreign key associations as object attributes (e.g., `order.customer` instead of a manual join)
- **Querying** — builds queries using Python expressions that return mapped objects

> **Note:** The ORM can also return individual columns and scalar values without creating mapped objects.

#### Core

Core is a **database abstraction layer** — the foundational layer that the ORM is built on. It provides a programmatic interface for constructing SQL queries and managing schemas without mapping results to objects. You can use Core on its own or combine it with the ORM.

- **Engine** — central interface for obtaining connections and coordinating database access (see [The Engine](#the-engine) below)
- **Dialect** — handles database-specific SQL compilation, type mapping, and driver behavior
- **SQL Expression Language** — constructs SQL statements programmatically using a Python API, without writing raw SQL strings
- **Schema Definition** — describes tables, columns, constraints, and indexes in Python using `MetaData`, `Table`, and `Column` constructs
- **SQL Datatype Objects** — maps Python types to SQL types, with generic types that adapt across databases and dialect-specific types for database-native features
- **Connection Pool** — manages and reuses underlying database connections (see [Connection Pooling](02_database_connectivity.md#connection-pooling) for background)

> **Note:** The Engine coordinates the Dialect and Connection Pool. The Dialect determines how SQL is generated and how the driver is used, while the Connection Pool handles the lifecycle of physical database connections.

#### DB-API

[DB-API](02_database_connectivity.md#db-api-20-pep-249) is a standardized Python interface for accessing databases, defined by PEP 249. SQLAlchemy delegates database communication to an underlying [driver](02_database_connectivity.md#database-specific-drivers) that implements this interface, such as `psycopg` for PostgreSQL. The driver is external to SQLAlchemy.

### Database URL

A database URL is SQLAlchemy's form of a [connection string](02_database_connectivity.md#connection-strings) — it tells SQLAlchemy which database to connect to, which dialect to use, and which driver to use. The format follows [RFC 1738](https://www.rfc-editor.org/rfc/rfc1738). For client-server databases such as PostgreSQL and MySQL, the general format is:

```text
dialect+driver://user:password@host:port/database
```

| Component       | Meaning                        | Example                     |
| --------------- | ------------------------------ | --------------------------- |
| `dialect`       | The database type              | `postgresql`, `sqlite`      |
| `driver`        | The DBAPI driver to use        | `psycopg`, `psycopg2`       |
| `user:password` | Authentication credentials     | `postgres:mysecretpassword` |
| `host:port`     | Server address                 | `localhost:5432`            |
| `database`      | Target database name           | `mydb`                      |

> **Note:** Not all databases use this URL format. SQLite, for example, uses a file path: `sqlite:///mydb.db`.

> **Note:** If the driver is omitted (e.g., `postgresql://...`), SQLAlchemy uses the default driver for that dialect. For PostgreSQL, the default is `psycopg2` in SQLAlchemy 2.0 and `psycopg` (Psycopg 3) in SQLAlchemy 2.1+. To be explicit, specify the driver in the URL (e.g., `postgresql+psycopg://...`).

### The Engine

The **engine** is the starting point for all SQLAlchemy operations. It is created with `create_engine()` using a [database URL](#database-url), and encapsulates the dialect and the connection pool.

```python
from sqlalchemy import create_engine

engine = create_engine("postgresql+psycopg://postgres:mysecretpassword@localhost:5432/mydb")
```

> **Note:** `create_engine()` does not immediately establish a database connection. A connection is created only when one is first needed (lazy initialization).

### Declarative Mapping

The ORM uses **declarative mapping** to define how Python classes and their attributes map to database tables and columns. You describe the structure — the class, table name, and columns — and SQLAlchemy handles the underlying mechanics of translating between Python objects and SQL statements.

> **Note:** Declarative mapping can also map classes to existing table definitions, rather than defining new table structures.

```python
from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
```

This tells SQLAlchemy that:

- The `User` class maps to the `users` table
- The `id` column is an integer primary key
- The `name` and `email` columns are variable-length strings

> **Note:** Defining a mapped class registers the table definition in SQLAlchemy's metadata but does not create the physical table in the database. For a simple example, tables can be created using `Base.metadata.create_all(engine)`.

> **Note:** The example above uses SQLAlchemy 2.0's `Mapped` and `mapped_column` syntax. Earlier versions used `Column()` and `declarative_base()`. The 2.0 style is recommended for new projects.

### Sessions

The **session** is the primary interface for persisting and retrieving objects through the ORM. It keeps track of which objects have been added, modified, or deleted, and writes those changes to the database within a transaction. This write step is called **flushing** — it executes the necessary SQL statements (INSERT, UPDATE, DELETE) but does not commit the transaction.

```python
from sqlalchemy.orm import Session

with Session(engine) as session:
    user = User(name="Alice", email="alice@example.com")
    session.add(user)
    session.commit()
```

Key session operations:

| Method       | Purpose                                                        |
| ------------ | -------------------------------------------------------------- |
| `add()`      | Associate an object with the session for persistence           |
| `flush()`    | Execute pending SQL changes without committing the transaction |
| `commit()`   | Flush pending changes and commit the transaction               |
| `rollback()` | Roll back the current transaction                              |
| `get()`      | Retrieve an object by primary key, checking the identity map first |
| `delete()`   | Mark an object for deletion                                    |
| `close()`    | Release transactional resources and detach mapped objects      |

The session relies on two key internal mechanisms:

- **Unit of work** — tracks pending object changes (inserts, updates, deletes) and coordinates the SQL operations needed to persist them in the correct order.
- **Identity map** — maintains a single mapped object instance for a given database identity within a session. If you query for the same row twice, you get the same Python object back.

> **Note:** A session can span multiple successive transactions during its lifetime. The `commit()` method calls `flush()` internally before committing — you do not need to call `flush()` explicitly in most cases.

> **Note:** By default, the session automatically flushes pending changes before executing queries (autoflush). This ensures that queries see the most recent in-memory changes without requiring an explicit `flush()` call.

### Querying Objects

SQLAlchemy 2.x uses the `select()` construct for both Core and ORM queries. When used with mapped classes, queries return Python objects directly:

```python
from sqlalchemy import select

with Session(engine) as session:
    stmt = select(User).where(User.name == "Alice")
    users = session.scalars(stmt).all()

    for user in users:
        print(user.name, user.email)
```

The ORM generates the appropriate SQL, executes it through Core, and converts the resulting rows into `User` objects.

## Data Type Mapping

SQLAlchemy defines its own set of data types that map to the appropriate SQL types for each database. You define column types once in Python, and the dialect translates them to the target database's native types.

SQLAlchemy types fall into three categories:

| Category             | Examples                          | Behavior                                           |
| -------------------- | --------------------------------- | -------------------------------------------------- |
| Generic types        | `Integer`, `String`, `Uuid`       | Adapt to the target database                       |
| Exact SQL types      | `INTEGER`, `VARCHAR`, `UUID`      | Request a specific SQL type                        |
| Dialect-specific     | `JSONB`, `HSTORE`, `INET`         | Expose database-specific capabilities              |

**Common generic types (with PostgreSQL equivalents):**

| SQLAlchemy Type | Description                                     | PostgreSQL Equivalent  |
| --------------- | ----------------------------------------------- | ---------------------- |
| `Integer`       | Standard integer                                | `INTEGER`              |
| `BigInteger`    | Large integer                                   | `BIGINT`               |
| `SmallInteger`  | Small integer                                   | `SMALLINT`             |
| `Boolean`       | True / False                                    | `BOOLEAN`              |
| `Float`         | Floating-point number                           | `FLOAT`                |
| `Double`        | Double-precision floating-point number          | `DOUBLE PRECISION`     |
| `Numeric`       | Exact decimal with optional precision and scale | `NUMERIC`              |
| `String(n)`     | Variable-length string                          | `VARCHAR(n)`           |
| `Text`          | Variable-length text without a length limit     | `TEXT`                 |
| `Date`          | Date                                            | `DATE`                 |
| `Time`          | Time of day                                     | `TIME`                 |
| `DateTime`      | Timestamp                                       | `TIMESTAMP`            |
| `Interval`      | Time duration                                   | `INTERVAL`             |
| `LargeBinary`   | Binary data                                     | `BYTEA`                |
| `JSON`          | JSON data                                       | `JSON`                 |
| `Uuid`          | Database-independent UUID                       | `UUID`                 |
| `Enum`          | Predefined string values                        | Native `ENUM` type     |

**PostgreSQL-specific types** (available through `sqlalchemy.dialects.postgresql`):

| SQLAlchemy Type | Description                            |
| --------------- | -------------------------------------- |
| `UUID`          | PostgreSQL-native UUID type            |
| `JSONB`         | Binary JSON with indexing support      |
| `ARRAY`         | Array of a specified type              |
| `HSTORE`        | Key-value pairs                        |
| `TSVECTOR`      | Full-text search vector                |
| `INET`          | IPv4 or IPv6 network address           |
| `CIDR`          | IPv4 or IPv6 network block             |
| `MACADDR`       | MAC address                            |
| `INTERVAL`      | PostgreSQL-specific time interval      |

> **Note:** `Uuid` (generic) works across databases and can fall back to `CHAR(32)` when native UUID storage is unavailable. `UUID` is also available directly from `sqlalchemy` as an exact SQL type, in addition to the PostgreSQL dialect. If database portability is a priority, prefer the generic types.

> **Note:** `Enum` uses the database's native enumeration type when supported (e.g., PostgreSQL). Generic types do not necessarily guarantee support across every database.

## When to Use an ORM

ORMs are not always the right choice. The table below can help guide the decision:

| Scenario                                | Recommendation                                                                      |
| --------------------------------------- | ----------------------------------------------------------------------------------- |
| Standard CRUD applications              | ORM works well — reduces boilerplate and handles common patterns                    |
| Complex reporting queries               | Consider Core or raw SQL when object mapping provides little benefit                |
| Performance-critical bulk operations    | Consider ORM bulk operations, Core, or raw SQL based on performance requirements    |
| Rapid prototyping                       | ORM accelerates development with less code                                          |
| Multi-database portability              | ORM and Core both help — the dialect system handles translation                     |
| Simple scripts or one-off queries       | A direct driver (psycopg) may be simpler than setting up SQLAlchemy                 |

## Database Portability

A common expectation is that SQLAlchemy lets you write your code once and switch databases freely. This is partially true — the dialect system handles many differences automatically — but not everything is portable. When using a direct driver without SQLAlchemy, switching databases requires changing even more.

**What the dialect handles automatically:**

| Concern                     | What SQLAlchemy does                                                              |
| --------------------------- | --------------------------------------------------------------------------------- |
| SQL syntax                  | Generates correct INSERT, SELECT, CREATE TABLE, etc. per backend                  |
| Parameter placeholders      | Translates between `%s`, `?`, `$1`, etc. transparently                            |
| Auto-increment              | Emits SERIAL (PostgreSQL), AUTO_INCREMENT (MySQL), or INTEGER PRIMARY KEY (SQLite) |
| Generic type adaptation     | `Integer`, `String`, `Boolean`, `Uuid` produce the correct native types           |
| Identifier quoting          | Applies correct quoting rules per backend                                         |
| Transaction management      | Same Session and Connection API regardless of backend                             |
| Connection pooling           | Engine manages pools identically across backends                                  |

**What still needs attention when switching databases:**

| Concern                     | Example                                                                            |
| --------------------------- | ---------------------------------------------------------------------------------- |
| SQL functions               | `server_default=sa.text("now()")` fails on SQLite — use `sa.func.now()` instead    |
| Dialect-specific types      | `JSONB`, `ARRAY`, `HSTORE` are PostgreSQL-only — no portable equivalent            |
| Function availability       | `func.greatest()` exists on PostgreSQL but not SQLite                               |
| CAST behavior               | `cast(col, Date)` is a real cast on PostgreSQL, effectively a no-op on SQLite      |
| Runtime return types        | SQLite returns booleans as `1`/`0`; PostgreSQL returns actual `True`/`False`       |
| DDL limitations             | SQLite cannot ALTER constraints — requires workarounds for schema migrations       |
| Row locking                 | `SELECT FOR UPDATE` silently does nothing on SQLite                                 |
| Upsert syntax               | Requires dialect-specific constructs (`on_conflict_do_update` vs `on_duplicate_key_update`) |

With a direct driver (e.g., `psycopg` or `sqlite3`), switching databases requires handling all of the above **plus** everything in the first table — SQL syntax, parameter styles, type mapping, quoting, and more.

> **Takeaway:** SQLAlchemy significantly reduces the effort of switching databases, especially for standard CRUD operations using generic types. However, database-specific functions, types, and behaviors require attention regardless of the abstraction layer. The safest approach is to test against every target database, not just the one used in development.

For a hands-on walkthrough of using SQLAlchemy with PostgreSQL, see [SQLAlchemy with PostgreSQL](28_sqlalchemy_example.md).

---

[← Previous: Python Database Access](26_python_database_access.md) | [Next: SQLAlchemy with PostgreSQL →](28_sqlalchemy_example.md)
