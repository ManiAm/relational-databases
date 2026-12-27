# SQLAlchemy with PostgreSQL

This walkthrough demonstrates how to use SQLAlchemy with the PostgreSQL instance set up in [Setting Up PostgreSQL](04_setting_up_postgresql.md). It covers creating an engine, defining models, creating tables, and performing common database operations.

For the concepts behind ORM, abstraction layers, and SQLAlchemy architecture, see [SQLAlchemy and ORM](27_python_sqlalchemy.md).

## Prerequisites

- A running PostgreSQL instance (see [Setting Up PostgreSQL](04_setting_up_postgresql.md))
- Python 3.10 or later (Python 3.11+ is required for SQLAlchemy 2.1; Python 3.10 will receive 2.0.x)

Install SQLAlchemy and the Psycopg 3 driver:

```bash
pip install "sqlalchemy>=2.0,<3.0" "psycopg[binary]"
```

## Creating the Engine

The [engine](27_python_sqlalchemy.md#the-engine) is the starting point for all SQLAlchemy operations. It is created with a [database URL](27_python_sqlalchemy.md#database-url) that specifies the database, dialect, and driver:

```python
from sqlalchemy import create_engine

engine = create_engine(
    "postgresql+psycopg://postgres:mysecretpassword@localhost:5432/mydb",
    echo=True
)
```

The `echo=True` parameter logs every SQL statement that SQLAlchemy generates to standard output, including statement parameters — which may contain sensitive data. This is helpful when learning, but should be disabled in production.

> **Note:** The database credentials are hardcoded here for simplicity. In production, load credentials from environment variables or a secrets manager.

## Defining a Model

A **model** (or **mapped class**) is a Python class that maps to a database table using [declarative mapping](27_python_sqlalchemy.md#declarative-mapping). Each instance of the class represents a row:

```python
from decimal import Decimal
from sqlalchemy import String, Numeric, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self):
        return f"User(id={self.id}, name={self.name!r}, email={self.email!r})"
```

The `balance` column uses `Numeric(12, 2)` with Python's `Decimal` type for exact decimal representation. `Float` would introduce binary floating-point rounding errors that are unacceptable for monetary values.

The `default` parameter specifies a client-side default value. If no value is provided, SQLAlchemy supplies the default when generating the INSERT statement, typically during a session flush. This differs from `server_default`, which defines a default at the database level (e.g., `server_default=sa.func.now()`).

## Creating Tables

Use `Base.metadata.create_all()` to create all tables defined by classes that inherit from `Base`:

```python
Base.metadata.create_all(engine)
```

Because `echo=True` is set, SQLAlchemy logs the generated DDL. For PostgreSQL, the dialect translates the model into:

```sql
CREATE TABLE users (
    id SERIAL NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    balance NUMERIC(12, 2) NOT NULL,
    is_active BOOLEAN NOT NULL,
    PRIMARY KEY (id)
)
```

A few things to note about the generated DDL:

- The integer primary key becomes `SERIAL` (auto-incrementing) in PostgreSQL.
- All non-optional `Mapped` type annotations produce `NOT NULL` columns. SQLAlchemy infers nullability from the Python type annotation unless explicitly overridden with `nullable`. An annotation such as `Mapped[str | None]` would produce a nullable column instead.
- There are no SQL `DEFAULT` clauses because we used `default` (client-side), not `server_default`.

> **Note:** `create_all()` only creates tables that do not already exist. It does not modify existing tables. For schema migrations (adding columns, renaming tables, etc.), use a migration tool like [Alembic](https://alembic.sqlalchemy.org/).

## Working with Sessions

The [session](27_python_sqlalchemy.md#sessions) manages interactions between Python objects and the database. Use it as a context manager to ensure proper cleanup:

```python
from sqlalchemy.orm import Session

with Session(engine) as session:
    # database operations go here
    pass
```

When the `with` block exits, the session is closed, any uncommitted transaction is rolled back, and the connection is returned to the pool. This applies whether the block exits normally or due to an exception — the context manager does not automatically commit. You must call `session.commit()` explicitly.

## Adding Data

```python
with Session(engine) as session:
    alice = User(name="Alice Brown", email="alice@example.com", balance=Decimal("1500.75"))
    session.add(alice)

    session.add_all([
        User(name="Bob Smith", email="bob@example.com", balance=Decimal("320.50"), is_active=False),
        User(name="Charlie Doe", email="charlie@example.com", balance=Decimal("9825.10")),
    ])

    session.commit()
```

- `add()` associates a single object with the session for persistence.
- `add_all()` associates multiple objects at once.
- `commit()` flushes all pending changes to the database and commits the transaction.

## Querying Data

SQLAlchemy 2.x uses the `select()` construct to build [queries](27_python_sqlalchemy.md#querying-objects):

```python
from sqlalchemy import select

with Session(engine) as session:
    # Fetch all users
    stmt = select(User)
    users = session.scalars(stmt).all()
    for user in users:
        print(user)
```

`session.scalars()` executes the statement and returns the resulting mapped objects (rather than raw row tuples). `.all()` collects them into a list.

Example output:

```text
User(id=1, name='Alice Brown', email='alice@example.com')
User(id=2, name='Bob Smith', email='bob@example.com')
User(id=3, name='Charlie Doe', email='charlie@example.com')
```

> **Note:** Without an `ORDER BY` clause, PostgreSQL does not guarantee the order of results. The output above may appear in a different order. Use `.order_by()` when a specific order is needed.

**Filtering results:**

```python
with Session(engine) as session:
    stmt = select(User).where(User.is_active.is_(True))
    active_users = session.scalars(stmt).all()
    for user in active_users:
        print(user)
```

> **Note:** `.is_(True)` builds a SQL `WHERE is_active IS true` clause. Other valid alternatives include `.where(User.is_active == True)` and `.where(User.is_active)`. The `.is_()` form is preferred because it avoids Python linting warnings about comparisons with `True`. Note that Python's built-in `is` operator cannot be overloaded, so `User.is_active is True` does not produce a SQL expression.

**Fetching by primary key:**

```python
with Session(engine) as session:
    user = session.get(User, 1)
    print(user)
```

`session.get()` checks the [identity map](27_python_sqlalchemy.md#sessions) first. If the object is already present and has not been expired, it is returned without issuing a SQL query. Otherwise, SQLAlchemy queries the database. If no matching row is found, `None` is returned.

**Ordering results:**

Use `.order_by()` to sort the results by one or more columns:

```python
with Session(engine) as session:
    stmt = select(User).order_by(User.name)
    users = session.scalars(stmt).all()
```

## Updating Data

The session's [unit of work](27_python_sqlalchemy.md#sessions) tracks changes to loaded objects automatically. Modify an attribute and commit:

```python
with Session(engine) as session:
    user = session.get(User, 1)
    user.balance = Decimal("2000.00")
    session.commit()
```

SQLAlchemy detects that only `balance` changed and generates an `UPDATE` statement for that column alone.

## Deleting Data

```python
with Session(engine) as session:
    user = session.get(User, 2)
    session.delete(user)
    session.commit()
```

## Using SQLAlchemy Core (Without the ORM)

[SQLAlchemy Core](27_python_sqlalchemy.md#core) lets you execute SQL statements without mapping results to objects. This is useful for bulk operations, complex queries, or when you prefer working with rows directly.

The example below uses `text()` to execute raw SQL with named parameters. Core also provides the [SQL Expression Language](27_python_sqlalchemy.md#core) for building queries programmatically — `text()` is the simplest starting point.

```python
from sqlalchemy import text

with engine.connect() as conn:
    result = conn.execute(
        text("SELECT id, name, balance FROM users WHERE is_active = :active"),
        {"active": True}
    )
    for row in result:
        print(row)

    conn.execute(
        text("INSERT INTO users (name, email, balance, is_active) VALUES (:name, :email, :balance, :active)"),
        {"name": "David Johnson", "email": "david@example.com", "balance": Decimal("75.25"), "active": True}
    )
    conn.commit()
```

> **Note:** When using `engine.connect()`, database changes must be explicitly committed with `conn.commit()`. SQLAlchemy 2.x does not autocommit by default. Alternatively, `engine.begin()` provides a context manager that commits automatically on successful exit and rolls back on an exception.

## Complete ORM Example

The following script combines the ORM steps above into a single runnable file.

> **Note:** This example assumes an empty database with no existing `users` table or data. Running the script multiple times may insert duplicate records or produce unexpected results, because `create_all()` does not reset existing tables.

```python
from decimal import Decimal
from sqlalchemy import create_engine, select, String, Numeric, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

# Engine
engine = create_engine(
    "postgresql+psycopg://postgres:mysecretpassword@localhost:5432/mydb",
    echo=True
)

# Model
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self):
        return f"User(id={self.id}, name={self.name!r}, email={self.email!r})"

# Create tables
Base.metadata.create_all(engine)

# Insert data
with Session(engine) as session:
    session.add_all([
        User(name="Alice Brown", email="alice@example.com", balance=Decimal("1500.75")),
        User(name="Bob Smith", email="bob@example.com", balance=Decimal("320.50"), is_active=False),
        User(name="Charlie Doe", email="charlie@example.com", balance=Decimal("9825.10")),
    ])
    session.commit()

# Query data
with Session(engine) as session:
    users = session.scalars(select(User).order_by(User.id)).all()
    for user in users:
        print(user)

# Update data
with Session(engine) as session:
    user = session.get(User, 1)
    user.balance = Decimal("2000.00")
    session.commit()

# Delete data
with Session(engine) as session:
    user = session.get(User, 2)
    session.delete(user)
    session.commit()

# Verify final state
with Session(engine) as session:
    users = session.scalars(select(User).order_by(User.id)).all()
    for user in users:
        print(user)
```

---

[← Previous: SQLAlchemy and ORM](27_python_sqlalchemy.md) | [Next: Performance Measurement →](29_performance_measurement.md)
