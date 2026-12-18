# Relational Database Concepts

As introduced in [Database](01_database.md#relational-databases), a relational database organizes data into **tables** (also called **relations**). Tables can be associated with one another using keys, and [SQL](06_sql.md) is used to create, query, and manage the data. This document covers the core concepts — tables, data types, keys, schemas, entity-relationship diagrams, and relationship cardinality — that form the foundation for working with any relational database.

## Tables

A **table** is a named collection of related data organized into **rows** and **columns**. Each row represents a single record, and each column represents an attribute of that record.

<img src="../pics/relations.jpg" alt="Table structure showing rows and columns" width="500">

Here is a sample `employees` table:

| employee_id | name    | age | department | salary  |
|------------|---------|-----|------------|---------|
| 101        | Alice   | 30  | HR         | 50000   |
| 102        | Bob     | 28  | IT         | 60000   |
| 103        | Charlie | 32  | Finance    | 70000   |

In SQL, you would create this table and insert the data like this (SQL is covered in detail [later](06_sql.md)):

```sql
-- Create the table structure
CREATE TABLE employees (
    employee_id INT,
    name VARCHAR(50),
    age INT,
    department VARCHAR(50),
    salary DECIMAL(10,2)
);

-- Insert the rows
INSERT INTO employees (employee_id, name, age, department, salary) VALUES
(101, 'Alice', 30, 'HR', 50000),
(102, 'Bob', 28, 'IT', 60000),
(103, 'Charlie', 32, 'Finance', 70000);
```

> A table name must be unique within its [schema](#schemas) (or database, in systems without separate schema namespaces).

## Data Types

Each column in a table has a **data type** that defines the kind of values it can store. See [SQL Data Types](07_sql_data_types.md) for a full reference.

In the `employees` table above:

- `age` uses `INT` — whole numbers
- `name` uses `VARCHAR(50)` — text up to 50 characters
- `salary` uses `DECIMAL(10,2)` — up to 10 total digits, with 2 after the decimal point

Choosing appropriate data types is important because they:

- Restrict the kinds of values that can be stored in a column
- Affect how data is sorted and compared
- Influence storage efficiency and query performance

In addition to data types, you can apply **[constraints](06_sql.md#constraints)** to columns for extra rules — for example, `NOT NULL` (the column must have a value), `UNIQUE` (no two rows can have the same value), or `CHECK` (values must satisfy a condition).

> **Note:** Most relational databases, including PostgreSQL, enforce column data types strictly, although compatible values may be converted automatically. SQLite uses [flexible typing](https://www.sqlite.org/datatype3.html) by default, where a column's declared type determines its *type affinity* rather than strictly limiting the values it can store. SQLite also supports [`STRICT` tables](https://www.sqlite.org/stricttables.html) for stricter type enforcement.

## Primary Key

A **primary key** is a column (or set of columns) that uniquely identifies each row in a table. You choose which column(s) to designate as the primary key when creating the table. While not strictly mandatory, defining a primary key is a best practice for nearly every table.

For example, to make `employee_id` the primary key of the `employees` table:

```sql
CREATE TABLE employees (
    employee_id INT PRIMARY KEY,  -- this column is the primary key
    name VARCHAR(50),
    age INT,
    department VARCHAR(50),
    salary DECIMAL(10,2)
);
```

Once you define a primary key, the database automatically enforces two rules on those columns:

- **UNIQUE** — no two rows can have the same primary key value

  Assuming the table has been populated with the [sample data above](#tables), this insert would fail:

  ```sql
  -- This will fail because employee_id 101 already exists
  INSERT INTO employees (employee_id, name, age, department, salary)
  VALUES (101, 'Dave', 29, 'IT', 55000);
  -- ERROR: duplicate key value violates unique constraint
  ```

- **NOT NULL** — every row must have a value in the primary key column(s)

  ```sql
  -- This will fail because employee_id cannot be empty
  INSERT INTO employees (employee_id, name, age, department, salary)
  VALUES (NULL, 'Eve', 31, 'HR', 52000);
  -- ERROR: null value in column "employeeid" violates not-null constraint
  ```

These two rules guarantee that every row has a distinct, non-empty identifier. This also makes it possible for other tables to reference specific rows through [foreign keys](#foreign-key) (covered below), establishing relationships between tables.

> **Note:** A primary key prevents duplicate *identifiers*, not necessarily duplicate *logical records*. For example, two rows with different `employee_id` values but identical `name`, `age`, and `department` values would both be allowed. Preventing such logical duplicates requires additional constraints (e.g., a `UNIQUE` constraint on the combination of those columns).

It is a best practice to keep primary key values **stable** and avoid reusing identifiers. Although databases may allow primary key updates, changing them can break references from other tables and cause issues in application logic.

> **Note:** The SQL standard requires primary key columns to be unique and non-null. For historical compatibility, ordinary SQLite tables may allow NULL values in certain primary key columns. This exception does not apply to `INTEGER PRIMARY KEY` columns, `STRICT` tables, `WITHOUT ROWID` tables, or columns explicitly declared `NOT NULL`.

## Foreign Key

A **foreign key** is a column (or set of columns) in one table that references the primary key (or a unique key) of the same or another table. A foreign key constraint ensures that every value in the foreign key column matches an existing value in the referenced column, maintaining consistency between related records. This enforcement is called **referential integrity**.

Unlike a primary key, a foreign key column can contain duplicate values and may also contain NULL (unless a `NOT NULL` is explicitly added).

> **Note:** In SQLite, foreign key enforcement is disabled by default. It must be explicitly enabled for each database connection using `PRAGMA foreign_keys = ON;`.

Consider a `departments` table. First, create the table and insert some data:

```sql
CREATE TABLE departments (
    department_id INT PRIMARY KEY,
    department_name VARCHAR(50) NOT NULL
);

INSERT INTO departments (department_id, department_name) VALUES
(1, 'HR'),
(2, 'IT'),
(3, 'Finance');
```

The resulting table:

| department_id | department_name |
|--------------|----------------|
| 1            | HR             |
| 2            | IT             |
| 3            | Finance        |

Now create an `employees` table that references `department_id` from the `departments` table instead of storing the department name directly:

```sql
CREATE TABLE employees (
    employee_id INT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    age INT,
    department_id INT NOT NULL,
    salary DECIMAL(10,2),
    FOREIGN KEY (department_id) REFERENCES departments(department_id)  -- must match an existing department_id
);

INSERT INTO employees (employee_id, name, age, department_id, salary) VALUES
(101, 'Alice', 30, 1, 50000),   -- HR department
(102, 'Bob', 28, 2, 60000),     -- IT department
(103, 'Charlie', 32, 3, 70000); -- Finance department
```

The resulting table:

| employee_id | name    | age | department_id | salary  |
|------------|---------|-----|--------------|---------|
| 101        | Alice   | 30  | 1            | 50000   |
| 102        | Bob     | 28  | 2            | 60000   |
| 103        | Charlie | 32  | 3            | 70000   |

The `FOREIGN KEY` constraint on `department_id` ensures that every value in this column must match an existing `department_id` in the `departments` table. Any insert or update that references a non-existent department is rejected by the database. Each employee points to a valid department rather than storing the department name as a text string — if the department is renamed, only the `departments` table needs to be updated.

## Composite Primary Key

A primary key is usually a single column, but it can span **multiple columns** — this is called a **composite primary key**. Each column in a composite key must be NOT NULL, and the *combination* of values across all key columns must be unique (individual columns may repeat on their own). A table can have only one primary key, but that key can consist of multiple columns.

For example, in an `enrollments` table that records which students are enrolled in which courses, neither `student_id` nor `course_id` is unique on its own — but the pair `(student_id, course_id)` uniquely identifies each enrollment:

```sql
CREATE TABLE enrollments (
    student_id INT,
    course_id VARCHAR(20),
    grade CHAR(1),
    PRIMARY KEY (student_id, course_id)
);

INSERT INTO enrollments (student_id, course_id, grade) VALUES
(101, 'CS101', 'A'),
(101, 'CS102', 'B'),
(102, 'CS101', 'A'),
(102, 'CS102', 'A');
```

The resulting table:

| student_id | course_id | grade |
|-----------|----------|-------|
| 101       | CS101    | A     |
| 101       | CS102    | B     |
| 102       | CS101    | A     |
| 102       | CS102    | A     |

Individual column values can repeat (`student_id` 101 appears twice; `course_id` CS101 appears twice), but every `(student_id, course_id)` combination is unique.

> **Note:** In practice, `student_id` and `course_id` would also be defined as [foreign keys](#foreign-key) referencing their respective tables.

## Natural Keys vs. Surrogate Keys

When choosing a primary key, there are two common approaches:

A **natural key** uses a column that already has real-world meaning — such as an email address, social security number, or country code. The value exists independently of the database.

A **surrogate key** is a system-generated value with no real-world meaning — typically an auto-incrementing integer or a UUID. Its sole purpose is to uniquely identify each row.

For example, the `employees` table could use either approach:

```sql
-- Natural key: using a real-world value
CREATE TABLE employees (
    email VARCHAR(100) PRIMARY KEY,  -- real-world unique value
    name VARCHAR(50),
    age INT
);

-- Surrogate key: using a system-generated ID
CREATE TABLE employees (
    employee_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- auto-generated: 1, 2, 3, ...
    name VARCHAR(50),
    age INT,
    email VARCHAR(100) NOT NULL UNIQUE   -- still enforced as unique, but not the key
);
```

> **Note:** `GENERATED ALWAYS AS IDENTITY` is the SQL-standard way to auto-generate integer values. PostgreSQL also supports the older `SERIAL` shorthand, and MySQL uses `AUTO_INCREMENT`. These are covered in more detail in the [DDL](08_sql_ddl.md) section.

In practice, **surrogate keys are more common** because they:

- **Stable** — an email or name might change, but a generated ID typically never does
- **Simple** — a single integer is easy to reference and efficient to index
- **Independent of business rules** — the key does not break if business rules change

Natural keys can still be a good choice when a stable, unique real-world value already exists — such as ISO country codes (`US`, `GB`, `JP`) or ISBN numbers for books.

## Schemas

A **schema** (also called an **SQL schema**) is a named container that groups related tables and other database objects within a single database. Schemas help organize large databases by separating tables into logical categories — similar to how folders organize files on a filesystem.

```text
Database: company_db
├── Schema: sales
│   ├── orders
│   ├── customers
│   └── invoices
├── Schema: hr
│   ├── employees
│   ├── departments
│   └── payroll
└── Schema: archive
    ├── orders
    └── employees
```

Different schemas can contain tables with the same name. For example, `sales.orders` and `archive.orders` are two distinct tables. To refer to a table in a specific schema, use the **dot notation**: `schema_name.table_name`.

```sql
-- Create a schema
CREATE SCHEMA sales;

-- Create a table inside the schema
CREATE TABLE sales.orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    order_date DATE
);

-- Query the table using dot notation
SELECT * FROM sales.orders;
```

How schemas work varies by database:

| Database   | Default Schema | Behavior |
|------------|----------------|----------|
| PostgreSQL | Usually `public` | Supports multiple schemas within a database. Uses a configurable search path (`"$user", public` by default). |
| MySQL      | Selected database | MySQL treats "schema" and "database" as synonyms — `CREATE SCHEMA` is equivalent to `CREATE DATABASE`. |
| SQL Server | Usually `dbo`  | Supports multiple schemas. Users can have different default schemas. |
| SQLite     | `main`         | Does not support independently created schemas, but uses `main`, `temp`, and attached database namespaces. |

> **Note:** When a query references a table without a schema prefix (e.g., `SELECT * FROM employees`), the database uses a **search path** (PostgreSQL) or **default schema** (SQL Server) to resolve the table name. In PostgreSQL, the default search path is `"$user", public` — so unqualified tables are resolved by first checking for a schema matching the current user, then the `public` schema.

## Relationship Cardinality

**Cardinality** describes how many rows in one table can relate to rows in another. Understanding cardinality is essential for designing tables and choosing where to place foreign keys.

| Relationship      | Description                                                       | SQL Implementation                        |
|-------------------|-------------------------------------------------------------------|-------------------------------------------|
| **One-to-One (1:1)**  | Each record relates to *at most* one record on the other side | Foreign key with a `UNIQUE` constraint, or a shared primary key |
| **One-to-Many (1:N)** | One record can relate to multiple records on the other side   | Foreign key on the "many" side            |
| **Many-to-Many (M:N)**| Multiple records can relate to multiple records on both sides | Junction table with two foreign keys      |

<img src="../pics/cardinality.png" alt="segment" width="500">

The `departments`–`employees` example above is a **one-to-many (1:N)** relationship: each department can have zero or more employees, and each employee belongs to exactly one department. The foreign key (`department_id`) is placed on the "many" side — the `employees` table.

A **many-to-many** relationship cannot be represented with a single foreign key. Instead, it requires a **junction table** (also called a linking or associative table) that contains two foreign keys — one to each of the related tables. The `enrollments` table in the [Composite Primary Key](#composite-primary-key) section is an example: it links `students` and `courses` through a junction table, with the composite primary key `(student_id, course_id)` preventing duplicate enrollments.

> **Note:** Relationship cardinality is a key consideration during [Normalization](appendix_a_normalization.md), where table structures are refined to reduce redundancy and maintain data integrity.

## Entity-Relationship (ER) Diagrams

An **Entity-Relationship (ER) diagram** is a visual representation of a **database schema** — the overall structure of a database, including its tables, columns, data types, constraints, and the relationships between tables. ER diagrams are used both to design a database before implementation and to document an existing structure.

> **Note:** The term "schema" has two meanings in databases. A **database schema** refers to the logical design (the structure that ER diagrams visualize), while an **SQL schema** is a [namespace](#schemas) that groups tables within a database. The context usually makes the meaning clear.

There are several common ER diagram notations:

- **Chen notation** — uses rectangles for entities, ovals for attributes, and diamonds for relationships.

- **Crow's Foot notation** — represents entities as table-like boxes, with connecting lines and fork/circle/bar symbols indicating relationship cardinality and optionality.

The following diagrams show the one-to-many relationship between the `departments` and `employees` tables [created earlier](#foreign-key) in both notations:

**Chen notation:**

<img src="../pics/chen-notation.png" alt="Chen notation ER diagram of departments and employees tables" width="650">

**Crow's Foot notation:**

<img src="../pics/crows-foot-notation.png" alt="Crow's Foot ER diagram of departments and employees tables" width="650">

The tables below describe the symbols used in **Chen notation**:

| Component        | Description                                                        | Symbol             |
|------------------|--------------------------------------------------------------------|--------------------|
| **Entity**       | A table or real-world object (e.g., `employees`, `departments`)    | Rectangle          |
| **Attribute**    | A property of an entity (e.g., `name`, `salary`)                   | Oval               |
| **Key Attribute**| The primary key attribute, uniquely identifies each record         | Oval (underlined)  |
| **Relationship** | A connection between two entities (e.g., "works in")               | Diamond            |
| **Cardinality**  | How many instances of one entity relate to another (1:1, 1:N, M:N) | Notation on lines  |

Additional symbols used in more advanced ER diagrams:

| Component                 | Description                                                        | Symbol             |
|---------------------------|--------------------------------------------------------------------|--------------------|
| **Weak Entity**           | An entity that depends on another entity for its identity          | Double rectangle   |
| **Composite Attribute**   | An attribute made up of sub-attributes (e.g., `full_name` → `First`, `Last`) | Oval with connected sub-ovals |
| **Multivalued Attribute** | An attribute that can hold multiple values (e.g., `phone_numbers`) | Double oval        |
| **Derived Attribute**     | An attribute computed from other attributes (e.g., `age` from `birth_date`) | Dashed oval  |

Chen notation is commonly used in education and conceptual data modeling, where the goal is to understand *what* entities and relationships exist before thinking about tables. Crow's Foot notation is more common in practical database design and documentation, where the diagram maps directly to the tables, columns, and foreign keys that will be created.

Many database tools support ER diagrams. [MySQL Workbench](https://www.mysql.com/products/workbench/), [DBeaver](https://dbeaver.io/), and [pgAdmin](https://www.pgadmin.org/) (via its ERD tool) can reverse-engineer diagrams from an existing database. General-purpose tools such as [draw.io](https://www.drawio.com/), [ERDPlus](https://erdplus.com/), and [Lucidchart](https://www.lucidchart.com/) let you create diagrams from scratch — ERDPlus supports both Chen and Crow's Foot notation and is free, making it a good starting point for beginners.

> **Note:** ER diagrams are used during the design phase to plan the database structure. The actual implementation is done with SQL `CREATE TABLE` statements, as shown earlier in this document.

---

[← Previous: Setting Up PostgreSQL](04_setting_up_postgresql.md) | [Next: SQL (Structured Query Language) →](06_sql.md)
