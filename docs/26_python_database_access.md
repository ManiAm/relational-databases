# Python Database Access

[Setting Up PostgreSQL](04_setting_up_postgresql.md) demonstrated how to connect to PostgreSQL from Python using the Psycopg driver and run a simple query. [Database Connectivity](02_database_connectivity.md) covered the underlying connectivity layers — drivers, standard APIs, connection strings, and connection pooling. This chapter builds on both to cover practical database programming with Python: executing all four CRUD operations (Create, Read, Update, Delete), fetching results, writing safe parameterized queries, and managing transactions — all using the driver directly.

> **Note:** The [next chapter](27_python_sqlalchemy.md) introduces ORMs, which generate SQL automatically and reduce boilerplate. However, understanding the driver level remains valuable — it makes the ORM's behavior less mysterious, simplifies tasks where raw SQL is more natural (bulk loads, complex reports, administrative scripts), and is essential when debugging the SQL an ORM produces.

## Prerequisites

- A running PostgreSQL instance (see [Setting Up PostgreSQL](04_setting_up_postgresql.md))
- Psycopg 3 installed (`pip install "psycopg[binary]"`)

## Sample Table

The examples use a `users` table. Connect to your database and create it:

```sql
CREATE TABLE users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    balance NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);
```

> **Note:** `GENERATED ALWAYS AS IDENTITY` is the SQL-standard way to create an auto-incrementing primary key. PostgreSQL's older `SERIAL` type works the same way but is non-standard.

## Connecting to the Database

As covered in [Setting Up PostgreSQL — Connecting with Python](04_setting_up_postgresql.md#connecting-with-python), `psycopg.connect()` establishes a connection to the database server:

```python
import psycopg

conn = psycopg.connect(
    host="localhost",
    port=5432,
    dbname="mydb",
    user="postgres",
    password="mysecretpassword"
)
```

The connection object provides `cursor()`, `commit()`, `rollback()`, and `close()` — the same DB-API 2.0 methods described in [Database Connectivity](02_database_connectivity.md#db-api-20-pep-249). A **cursor** is the object through which you send SQL statements and retrieve results.

> **Notes:**
> - A DB-API cursor is a Python object used to execute SQL statements and retrieve results — it is not a database-level cursor. Psycopg 3 supports both client-side and server-side cursors; the differences are explained in [Client-Side vs. Server-Side Cursors](#client-side-vs-server-side-cursors) below and covered in depth in [Using Cursors](25_cursors.md).
> - Avoid hardcoding credentials. Use environment variables or a secrets manager instead.

## Executing Queries

### INSERT

```python
from decimal import Decimal

cur = conn.cursor()

cur.execute(
    "INSERT INTO users (name, email, balance) VALUES (%s, %s, %s)",
    ("Alice", "alice@example.com", Decimal("1500.75"))
)

conn.commit()
```

The `%s` markers are **placeholders** — the driver substitutes the values safely. This is called a [parameterized query](#parameterized-queries).

> **Tip:** Use the `RETURNING` clause to retrieve server-generated values without a separate query:
>
> ```python
> cur.execute(
>     "INSERT INTO users (name, email, balance) VALUES (%s, %s, %s) RETURNING id",
>     ("Alice", "alice@example.com", Decimal("1500.75"))
> )
> alice_id = cur.fetchone()[0]
> ```
>
> This avoids assuming a particular ID was assigned — auto-generated IDs are not guaranteed to be sequential or to start from 1.

### SELECT

```python
cur.execute(
    "SELECT id, name, email, balance FROM users WHERE is_active = %s",
    (True,)
)

rows = cur.fetchall()
for row in rows:
    print(row)
```

Output (each row is a tuple by default):

```text
(1, 'Alice', 'alice@example.com', Decimal('1500.75'))
```

### UPDATE

```python
cur.execute(
    "UPDATE users SET balance = %s WHERE id = %s",
    (Decimal("2000.00"), 1)
)

conn.commit()
print(cur.rowcount, "row(s) updated")
```

`cur.rowcount` returns the number of rows affected by the last `INSERT`, `UPDATE`, or `DELETE`.

### DELETE

```python
cur.execute(
    "DELETE FROM users WHERE id = %s",
    (1,)
)

conn.commit()
print(cur.rowcount, "row(s) deleted")
```

## Fetching Results

After executing a `SELECT`, you retrieve rows through the cursor. Rows are returned as tuples by default; Psycopg 3 also supports [dictionary-based results](#dictionary-based-results).

| Method         | Returns                                | Use case                         |
|----------------|----------------------------------------|----------------------------------|
| `fetchone()`   | The next row as a tuple, or `None`     | Processing one row at a time     |
| `fetchmany(n)` | Up to *n* rows as a list of tuples     | Batch processing                 |
| `fetchall()`   | All remaining rows as a list of tuples | Small to moderate result sets    |
| Iteration      | Yields one row at a time               | Convenient row-by-row processing |

### fetchone

```python
cur.execute("SELECT id, name, balance FROM users ORDER BY id")

row = cur.fetchone()
while row is not None:
    print(row)
    row = cur.fetchone()
```

### fetchmany

```python
cur.execute("SELECT id, name, balance FROM users ORDER BY id")

while True:
    batch = cur.fetchmany(100)
    if not batch:
        break
    for row in batch:
        print(row)
```

### Iterating the Cursor

The cursor itself is iterable — this is the most Pythonic way to process rows:

```python
cur.execute("SELECT id, name, balance FROM users ORDER BY id")

for row in cur:
    print(row)
```

### Dictionary-Based Results

By default, rows are returned as tuples, requiring column access by index. For more readable code, use Psycopg 3's `dict_row` row factory to get dictionary-based results:

```python
from psycopg.rows import dict_row

with conn.cursor(row_factory=dict_row) as cur:
    cur.execute("SELECT id, name, email FROM users")

    for row in cur:
        print(row["name"], row["email"])
```

Accessing columns by name instead of position makes code easier to read and less fragile when column order changes.

### Client-Side vs. Server-Side Cursors

By default, Psycopg 3 creates a **client-side cursor** that fetches the entire result set from the server into client memory before any rows are returned. This means `fetchmany(n)` retrieves *n* rows from the client's in-memory buffer — it does not reduce the amount of data transferred from PostgreSQL.

For truly large result sets, use a **server-side cursor** by passing `name="cursor_name"` to `conn.cursor()`, which fetches rows in batches from the server. See [Using Cursors](25_cursors.md) for details.

| Behavior            | Client-side cursor (default)             | Server-side cursor                       |
|---------------------|------------------------------------------|------------------------------------------|
| Result storage      | Client memory                            | Server-side cursor state                 |
| Data transfer       | Entire result set at once                | Incremental batches                      |
| `fetchmany(100)`    | Retrieves 100 rows from buffered results | Requests up to 100 rows from the server  |
| Client memory usage | Potentially high                         | Generally lower                          |

## Parameterized Queries

Parameterized queries are the single most important practice when executing SQL from application code. They prevent **SQL injection** and ensure correct handling of data types, quoting, and escaping.

### The Problem: String Formatting

Consider building a query by inserting user input directly into the SQL string:

```python
# UNSAFE — never do this
name = input("Enter name: ")
cur.execute(f"SELECT * FROM users WHERE name = '{name}'")
```

If the user enters a normal name like `Alice`, the query works as expected:

```sql
SELECT * FROM users WHERE name = 'Alice'
```

But if the user enters `' OR '1'='1`, the query becomes:

```sql
SELECT * FROM users WHERE name = '' OR '1'='1'
```

The condition `'1'='1'` is always true, so the database returns every row. This is a **SQL injection** attack — the user's input changed the structure of the SQL statement. More destructive inputs can delete data, bypass authentication, or extract sensitive information.

> **Note:** `f-strings`, `str.format()`, `%` string formatting, and string concatenation (`+`) are all equally unsafe when used to insert values into SQL statements.

### The Solution: Placeholders

A parameterized query separates the SQL structure from the data values. You write the SQL with **placeholders** where values should go, and pass the actual values as a separate argument:

```python
# SAFE — the driver handles quoting, escaping, and type conversion
cur.execute(
    "SELECT * FROM users WHERE name = %s",
    ("Alice",)
)
```

The driver ensures that the value `Alice` is treated strictly as data — it cannot close a quote, inject a keyword, or alter the query structure in any way. Even a malicious input like `' OR '1'='1` is safely treated as a literal string value.

### How It Works

When you pass parameters separately from the SQL text, Psycopg 3 uses **server-side parameter binding** by default:

1. **Converts** the SQL placeholders (`%s`) into PostgreSQL parameter markers (`$1`, `$2`, etc.).
2. **Adapts** Python values into representations understood by PostgreSQL.
3. **Transmits** the SQL statement and parameter values separately to the database server.
4. **Binds** the parameter values on the server and executes the statement.

Because the SQL structure and parameter values are kept separate, user-supplied values cannot change the structure of the SQL statement.

<img src="../pics/parameterized-query.png" alt="Parameterized query flow: Psycopg 3 converts placeholders and sends the SQL statement and parameter values separately to PostgreSQL for server-side binding" width="700">

> **Note:** Some database drivers perform parameter binding on the **client side** instead — the driver escapes and quotes each value and sends a fully-formed SQL string. Psycopg 2 uses client-side binding, while Psycopg 3 uses server-side binding by default. A parameterized query is not necessarily a prepared statement.

### Python to PostgreSQL Type Mapping

Psycopg 3 automatically converts Python types to their PostgreSQL equivalents when binding parameters:

| Python type | PostgreSQL type                  |
|-------------|----------------------------------|
| `str`       | String types (`text`, `varchar`) |
| `bool`      | `boolean`                        |
| `int`       | Integer types (depends on value) |
| `float`     | `double precision`               |
| `Decimal`   | `numeric`                        |
| `None`      | SQL `NULL`                       |

> **Tip:** For monetary and fixed-precision values, use Python's `Decimal` type rather than `float` to avoid floating-point precision issues. The `NUMERIC` column type in PostgreSQL maps directly to `Decimal`.

### Positional Placeholders

Psycopg 3 uses `%s` as the placeholder for all data types. The values are matched to placeholders by position:

```python
from decimal import Decimal

cur.execute(
    "INSERT INTO users (name, email, balance, is_active) VALUES (%s, %s, %s, %s)",
    ("Bob", "bob@example.com", Decimal("320.50"), False)
)
```

> **Note:** The `%s` in parameterized queries is not Python's `%` string formatting operator. It is a placeholder recognized by the database driver. The driver processes these placeholders — do not apply Python string formatting to the query string.

### Named Placeholders

For queries with many parameters, named placeholders using `%(name)s` syntax can be clearer:

```python
cur.execute(
    "INSERT INTO users (name, email, balance) VALUES (%(name)s, %(email)s, %(balance)s)",
    {"name": "Charlie", "email": "charlie@example.com", "balance": Decimal("500.00")}
)
```

The values are passed as a dictionary and matched by key name rather than position.

### Placeholder Syntax Across Drivers

Different Python database drivers use different placeholder syntax. The concept is identical — only the marker changes:

| Driver                    | Placeholder | Example                                          |
|---------------------------|-------------|--------------------------------------------------|
| psycopg / psycopg2        | `%s`        | `cur.execute("... WHERE id = %s", (1,))`         |
| sqlite3                   | `?`         | `cur.execute("... WHERE id = ?", (1,))`          |
| asyncpg                   | `$1`        | `await conn.fetch("... WHERE id = $1", 1)`       |
| oracledb                  | `:name`     | `cur.execute("... WHERE id = :id", {"id": 1})`   |
| mysql.connector / PyMySQL | `%s`        | `cur.execute("... WHERE id = %s", (1,))`         |

This is one of the portability challenges mentioned in [Database Connectivity](02_database_connectivity.md#standard-database-access-apis) — ORMs like SQLAlchemy handle this translation automatically (see [Database Portability](27_python_sqlalchemy.md#database-portability)).

### What Placeholders Cannot Do

Placeholders substitute **data values** only. They cannot be used for SQL identifiers (table names, column names) or SQL keywords:

```python
# This does NOT work — placeholders are for values, not identifiers
cur.execute("SELECT * FROM %s WHERE id = %s", ("users", 1))
```

For dynamic identifiers, Psycopg 3 provides the `sql` module:

```python
from psycopg import sql

cur.execute(
    sql.SQL("SELECT * FROM {} WHERE id = %s").format(
        sql.Identifier("users")
    ),
    (1,)
)
```

`sql.Identifier()` applies proper quoting to prevent injection through table or column names.

## Executing Multiple Rows

When executing the same parameterized statement with multiple sets of values, use `executemany()`:

```python
users = [
    ("Alice", "alice@example.com"),
    ("Bob", "bob@example.com"),
    ("Charlie", "charlie@example.com"),
]

cur.executemany(
    "INSERT INTO users (name, email) VALUES (%s, %s)",
    users
)

conn.commit()
```

This is more concise than calling `execute()` in a loop and communicates intent more clearly. In Psycopg 3, `executemany()` also uses **pipelining** by default — it batches the statements into fewer network round-trips, which can be significantly faster than executing each row individually.

> **Tip:** For very large bulk inserts, Psycopg 3's `cursor.copy()` with PostgreSQL's `COPY` protocol is even faster than `executemany()`, as it uses a dedicated bulk-loading path optimized for high throughput.

## Transactions

By default, Psycopg 3 operates with autocommit disabled. The first database operation implicitly starts a transaction, and subsequent statements on the same connection participate in that transaction until it is committed or rolled back.

> **Note:** Even a `SELECT` statement starts a transaction when autocommit is disabled. Long-running applications should avoid leaving connections idle in a transaction, as this can interfere with database maintenance operations (such as `VACUUM`) and hold locks unnecessarily.

### Commit and Rollback

```python
from decimal import Decimal

amount = Decimal("100.00")

try:
    cur.execute(
        """
        UPDATE users
        SET balance = balance - %s
        WHERE id = %s AND balance >= %s
        """,
        (amount, 1, amount)
    )
    if cur.rowcount != 1:
        raise ValueError("Sender not found or insufficient balance")

    cur.execute(
        "UPDATE users SET balance = balance + %s WHERE id = %s",
        (amount, 2)
    )
    if cur.rowcount != 1:
        raise ValueError("Recipient not found")

    conn.commit()
except Exception:
    conn.rollback()
    raise
```

Both updates either succeed together or fail together — this is the atomicity guarantee of a [transaction](23_transactions.md). However, transaction atomicity alone does not guarantee the correctness of application business logic. An `UPDATE` that matches zero rows is not a SQL error — the `rowcount` checks ensure that each transfer actually affected a row.

### Context Managers

As introduced in [Setting Up PostgreSQL](04_setting_up_postgresql.md#using-a-context-manager), Python's `with` statement manages the connection and cursor lifecycle automatically:

```python
import psycopg
from decimal import Decimal

with psycopg.connect(
    host="localhost", port=5432,
    dbname="mydb", user="postgres",
    password="mysecretpassword"
) as conn:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (name, email, balance) VALUES (%s, %s, %s)",
            ("Diana", "diana@example.com", Decimal("750.00"))
        )
```

When the connection context manager exits:

- **No exception** — the pending transaction is committed and the connection is closed.
- **Exception raised** — the pending transaction is rolled back and the connection is closed.

> **Note:** You can still call `conn.commit()` explicitly within the block to commit at a specific point — for example, between independent groups of statements.

The following table summarizes the behavior of each context manager:

| Context manager                     | Behavior                                                              |
|-------------------------------------|-----------------------------------------------------------------------|
| `with psycopg.connect() as conn:`   | Commits or rolls back the transaction, then closes the connection     |
| `with conn.cursor() as cur:`        | Closes the cursor                                                     |
| `with conn.transaction():`          | Manages a transaction, or a savepoint if a transaction is already active |

### Autocommit

For operations that should not run inside a transaction (such as `CREATE DATABASE` or `VACUUM`), enable autocommit:

```python
conn = psycopg.connect(
    host="localhost", port=5432,
    dbname="mydb", user="postgres",
    password="mysecretpassword",
    autocommit=True
)
```

With autocommit enabled, Psycopg 3 does not automatically start a transaction block. Each standalone SQL statement executes in its own transaction unless it is part of an explicitly managed `conn.transaction()` block.

## Error Handling

Psycopg 3 raises specific exception types for different database errors. If the email `alice@example.com` already exists in the `users` table, the following `INSERT` raises a `UniqueViolation`:

```python
import psycopg
from psycopg import errors

try:
    with psycopg.connect(
        host="localhost", port=5432,
        dbname="mydb", user="postgres",
        password="mysecretpassword"
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (name, email) VALUES (%s, %s)",
                ("Alice", "alice@example.com")
            )
except errors.UniqueViolation:
    print("A user with that email already exists.")
except errors.OperationalError as e:
    print(f"Could not connect to the database: {e}")
```

Common exception types:

| Exception             | Typical cause                                                                |
|-----------------------|------------------------------------------------------------------------------|
| `OperationalError`    | Connection failures, unexpected disconnections, or other operational errors  |
| `UniqueViolation`     | Violation of a UNIQUE constraint                                             |
| `ForeignKeyViolation` | Violation of a foreign key constraint                                        |
| `NotNullViolation`    | A NULL value violates a NOT NULL constraint                                  |
| `CheckViolation`      | Violation of a CHECK constraint                                              |
| `ProgrammingError`    | Invalid SQL, undefined table or column, incorrect parameter usage            |

> **Note:** All Psycopg 3 exceptions inherit from `psycopg.Error`, which inherits from Python's `Exception`. The `errors` module provides fine-grained subclasses for every PostgreSQL error code.

## Complete Example

The following script demonstrates the full workflow — connecting, creating a table, inserting data with parameterized queries, querying, updating, deleting, and handling errors:

```python
import psycopg
from decimal import Decimal
from psycopg import errors

DB_PARAMS = dict(
    host="localhost",
    port=5432,
    dbname="mydb",
    user="postgres",
    password="mysecretpassword",
)

with psycopg.connect(**DB_PARAMS) as conn:
    with conn.cursor() as cur:

        # Create table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(255) NOT NULL UNIQUE,
                balance NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
                is_active BOOLEAN NOT NULL DEFAULT TRUE
            )
        """)

        # Insert data using parameterized queries.
        # conn.transaction() creates a savepoint around each insert so that
        # a duplicate-key failure rolls back only that one insert, not the
        # entire transaction.
        users = [
            ("Alice Brown", "alice@example.com", Decimal("1500.75"), True),
            ("Bob Smith", "bob@example.com", Decimal("320.50"), False),
            ("Charlie Doe", "charlie@example.com", Decimal("9825.10"), True),
        ]
        for name, email, balance, is_active in users:
            try:
                with conn.transaction():
                    cur.execute(
                        "INSERT INTO users (name, email, balance, is_active) "
                        "VALUES (%s, %s, %s, %s)",
                        (name, email, balance, is_active),
                    )
            except errors.UniqueViolation:
                print(f"Skipped duplicate: {email}")

        conn.commit()

        # Query all users
        cur.execute("SELECT id, name, email, balance FROM users ORDER BY id")
        print("All users:")
        for row in cur:
            print(f"  {row}")

        # Update a user's balance (use the unique email, not the name)
        cur.execute(
            "UPDATE users SET balance = %s WHERE email = %s",
            (Decimal("2000.00"), "alice@example.com"),
        )
        conn.commit()

        # Delete inactive users (Bob was inserted with is_active=False)
        cur.execute("DELETE FROM users WHERE is_active = %s", (False,))
        print(f"Deleted {cur.rowcount} inactive user(s)")
        conn.commit()

        # Final state
        cur.execute("SELECT id, name, balance FROM users ORDER BY id")
        print("Remaining users:")
        for row in cur:
            print(f"  {row}")
```

> **Note:** This example assumes an empty database with no existing `users` table. Running the script a second time will skip the inserts due to the UNIQUE constraint on `email`.

---

[← Previous: Using Cursors](25_cursors.md) | [Next: SQLAlchemy and ORM →](27_python_sqlalchemy.md)
