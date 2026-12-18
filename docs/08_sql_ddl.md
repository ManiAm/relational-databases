# SQL Data Definition Language (DDL)

**Data Definition Language (DDL)** is the subset of SQL used to create, modify, and remove database objects such as tables, schemas, views, indexes, and constraints.

| **Command**      | **Description**                                          |
|------------------|----------------------------------------------------------|
| `CREATE TABLE`   | Creates a new table                                      |
| `ALTER TABLE`    | Modifies an existing table (add, change, or drop columns and constraints) |
| `DROP TABLE`     | Removes a table and all its data                         |
| `TRUNCATE TABLE` | Removes all rows from a table but keeps its structure    |

## CREATE TABLE

The `CREATE TABLE` statement defines a new table in a database.

```sql
CREATE TABLE table_name (
    column1 data_type constraints,
    column2 data_type constraints,
    ...
);
```

- `table_name` — the name of the new table
- `column1`, `column2` — column names
- `data_type` — the type of data the column stores (see [SQL Data Types](07_sql_data_types.md))
- `constraints` — optional rules such as `PRIMARY KEY`, `NOT NULL`, or `UNIQUE` (see [Constraints](06_sql.md#constraints))

## Creating a Table: Step-by-Step Example

The following examples use **PostgreSQL** syntax. Suppose we want to store the following employee data:

| id | name          | age | department  | salary   |
|----|---------------|-----|-------------|----------|
| 1  | Alice Johnson | 30  | HR          | 60000.00 |
| 2  | Bob Smith     | 45  | Engineering | 85000.00 |
| 3  | Charlie Brown | 28  | Marketing   | 55000.00 |
| 4  | David White   | 50  | Finance     | 90000.00 |
| 5  | Emma Davis    | 35  | Engineering | 78000.00 |

The examples below show three alternative designs for this table, each adding more constraints. `CREATE TABLE` creates the table structure — the data shown above would be inserted separately using `INSERT` statements.

**Version 1 — basic table with no constraints:**

```sql
CREATE TABLE employees (
    id INTEGER, 
    name VARCHAR(50), 
    age INTEGER, 
    department VARCHAR(50),
    salary NUMERIC(10,2)
);
```

<img src="../pics/create_table_1.jpg" alt="segment" width="150">

This version would accept duplicate IDs, NULL names, or negative salaries. Adding constraints improves data integrity.

**Version 2 — primary key and required fields:**

```sql
CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    age INTEGER,
    department VARCHAR(50),
    salary NUMERIC(10,2)
);
```

- `PRIMARY KEY` on `id` — uniquely identifies each row (implies `NOT NULL` and `UNIQUE`)
- `NOT NULL` on `name` — prevents rows with missing names

<img src="../pics/create_table_2.jpg" alt="segment" width="150">

Now every row must have a unique `id` and a non-empty `name`. However, `age` and `salary` still accept any value — including NULL or negative numbers.

**Version 3 — auto-increment, validation, and defaults:**

```sql
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    age INTEGER NOT NULL CHECK (age >= 18),
    department VARCHAR(50),
    salary NUMERIC(10,2) NOT NULL DEFAULT 30000 CHECK (salary >= 30000)
);
```

- `SERIAL` on `id` — auto-generates the next ID instead of requiring manual input
- `CHECK` on `age` — enforces a minimum age of 18
- `DEFAULT` on `salary` — provides a fallback value of 30000 when none is specified
- `CHECK` on `salary` — prevents salaries below 30000

> **Note:** `CHECK` alone does not prevent NULL (see [Constraints](06_sql.md#constraints)). Both `age` and `salary` include `NOT NULL` to ensure they always have a value.

**Version 4 — with a foreign key:**

Create a separate `departments` table and link it to `employees` using a foreign key:

```sql
CREATE TABLE departments (
    dept_id INTEGER PRIMARY KEY,
    dept_name VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    age INTEGER NOT NULL CHECK (age >= 18),
    department_id INTEGER,
    salary NUMERIC(10,2) NOT NULL DEFAULT 30000 CHECK (salary >= 30000),
    FOREIGN KEY (department_id) REFERENCES departments(dept_id)
);
```

The `departments` table uses `dept_id` as its primary key with a `UNIQUE NOT NULL` name. The `employees` table includes a `department_id` column that references `dept_id` in `departments`, enforcing referential integrity — every non-NULL `department_id` must correspond to an existing row in `departments`. Because `department_id` allows NULL, an employee can exist without an assigned department. Add `NOT NULL` to `department_id` if every employee must belong to a department.

<img src="../pics/create_table_3.jpg" alt="segment" width="400">

## Schema Variations Across Databases

The same table often requires different SQL syntax depending on the database system. This section demonstrates how to create a `users` table in PostgreSQL, MySQL, and SQLite, highlighting key differences in data types and auto-increment features.

| id | tiny_int | is_active | score   | name          | profile_picture  |
|----|----------|-----------|---------|---------------|------------------|
| 1  | 10       | 1         | 85.5    | Alice Brown   | `<binary data>`  |
| 2  | 255      | 0         | 92.3    | Bob Smith     | `<binary data>`  |
| 3  | 50       | 1         | 78.1    | Charlie Doe   | `<binary data>`  |
| 4  | 0        | 1         | 66.9    | David Johnson | `<binary data>`  |
| 5  | 200      | 0         | 0.0     | Emily White   | `<binary data>`  |

- `id` — unique identifier, auto-incremented
- `tiny_int` — small integer (0–255)
- `is_active` — Boolean (1 for active, 0 for inactive)
- `score` — floating-point value (approximate; for exact values such as currency, use `NUMERIC`/`DECIMAL`)
- `name` — variable-length character string
- `profile_picture` — binary data for images or other media

The table below summarizes how each data type maps across the three systems:

| **Type**              | **PostgreSQL**              | **MySQL**                          | **SQLite**                |
|-----------------------|-----------------------------|------------------------------------|---------------------------|
| **Integer (auto)**    | `SERIAL`                    | `INT` + `AUTO_INCREMENT`           | `INTEGER PRIMARY KEY`     |
| **Integer (0–255)**   | `SMALLINT` + `CHECK`        | `TINYINT UNSIGNED`                 | `INTEGER` + `CHECK`       |
| **Boolean**           | `BOOLEAN` (native)          | `BOOLEAN` (alias for `TINYINT(1)`) | `INTEGER` + `CHECK`       |
| **Floating-point**    | `DOUBLE PRECISION`          | `FLOAT`                            | `REAL`                    |
| **Character**         | `VARCHAR(N)`                | `VARCHAR(N)`                       | `TEXT`                    |
| **Binary**            | `BYTEA`                     | `BLOB`                             | `BLOB`                    |

**PostgreSQL** — `SERIAL` creates an auto-incrementing integer (or use `GENERATED ALWAYS AS IDENTITY` for the SQL-standard approach). `SMALLINT` is the closest type to `TINYINT` but accepts a wider range, so a `CHECK` constraint limits it to 0–255. `BOOLEAN` is natively supported. `BYTEA` stores binary data.

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    tiny_int SMALLINT CHECK (tiny_int BETWEEN 0 AND 255),
    is_active BOOLEAN,
    score DOUBLE PRECISION,
    name VARCHAR(255),
    profile_picture BYTEA
);
```

**MySQL** — `TINYINT UNSIGNED` stores 0–255 (signed `TINYINT` only reaches 127). `BOOLEAN` is an alias for `TINYINT(1)` and can store values beyond 0 and 1; add a `CHECK` constraint to restrict it. `BLOB` stores binary data.

```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tiny_int TINYINT UNSIGNED,
    is_active BOOLEAN,
    score FLOAT,
    name VARCHAR(255),
    profile_picture BLOB
);
```

**SQLite** — `INTEGER PRIMARY KEY` auto-generates row IDs without the `AUTOINCREMENT` keyword. Adding `AUTOINCREMENT` prevents reuse of previously committed IDs but adds overhead and is generally unnecessary. SQLite has no native `TINYINT` or `BOOLEAN`; `CHECK` constraints enforce equivalent behavior. `TEXT` is used in place of `VARCHAR(N)` — SQLite does not enforce a character length limit on `TEXT` columns.

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    tiny_int INTEGER CHECK (tiny_int BETWEEN 0 AND 255),
    is_active INTEGER CHECK (is_active IN (0, 1)),
    score REAL,
    name TEXT,
    profile_picture BLOB
);
```

> **Note:** SQLite uses dynamic typing — declarations like `VARCHAR(255)` or `BOOLEAN` are accepted but do not enforce the same semantics as PostgreSQL or MySQL. For stricter type enforcement, use [`STRICT` tables](https://www.sqlite.org/stricttables.html) (SQLite 3.37.0+). Foreign key enforcement must be explicitly enabled per connection with `PRAGMA foreign_keys = ON;`.

## TRUNCATE TABLE

`TRUNCATE TABLE` removes **all rows** from a table but keeps the table structure intact.

```sql
TRUNCATE TABLE employees;
```

`TRUNCATE` differs from `DELETE FROM table_name` (which also removes all rows) in several important ways:

| Aspect | `TRUNCATE TABLE` | `DELETE FROM table_name` |
|--------|-------------------|--------------------------|
| Speed | Faster — deallocates data pages instead of scanning rows individually | Slower on large tables — removes rows one at a time |
| `WHERE` clause | Not supported — always removes all rows | Supported — can remove specific rows |
| Triggers (PostgreSQL) | Fires `ON TRUNCATE` triggers | Fires `ON DELETE` triggers |
| Identity reset | Keeps current sequence value by default; use `RESTART IDENTITY` to reset | Does not reset auto-increment values |
| Transaction safety | Transactional in PostgreSQL; not in MySQL (implicit commit) | Always transactional |

To reset auto-generated IDs back to 1 after truncating:

```sql
-- PostgreSQL
TRUNCATE TABLE employees RESTART IDENTITY;
```

> **Note:** SQLite does not support `TRUNCATE TABLE`. Use `DELETE FROM table_name;` instead, optionally followed by `DELETE FROM sqlite_sequence WHERE name = 'table_name';` to reset the auto-increment counter.

> **Note:** `TRUNCATE` is classified as DDL (not DML) because it deallocates storage rather than deleting rows individually. In MySQL, `TRUNCATE` performs an implicit commit and cannot be rolled back.

---

[← Previous: SQL Data Types](07_sql_data_types.md) | [Next: SQL Data Manipulation Language (DML) →](09_sql_dml.md)
