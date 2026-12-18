# SQL Data Manipulation Language (DML)

**Data Manipulation Language (DML)** is the subset of SQL used to insert, modify, and remove data stored in tables. While [DDL](08_sql_ddl.md) defines the structure of a database, DML works with the data inside that structure.

| **Command**   | **Description**                                           |
|---------------|-----------------------------------------------------------|
| `INSERT INTO` | Adds one or more new rows to a table                      |
| `UPDATE`      | Modifies values in existing rows                          |
| `DELETE`      | Removes rows from a table                                 |
| `MERGE`       | Inserts, updates, or deletes based on a matched condition |

> Some SQL classifications include `SELECT` under DML. In this series, `SELECT` is covered separately under [Data Query Language (DQL)](10_sql_dql.md).

The examples below use **PostgreSQL** syntax and build on the `departments` and `employees` tables from [SQL DDL](08_sql_ddl.md).

First, we create two empty tables — one for departments and one for employees. These tables start with no data at all; we will then use `INSERT` to add rows to them.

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

## INSERT INTO

The `INSERT INTO` statement adds new rows to a table.

### Inserting a single row

Specify the table name, the target columns, and the values to insert:

```sql
INSERT INTO departments (dept_id, dept_name)
VALUES (1, 'HR');
```

This inserts one row into the `departments` table with `dept_id` = 1 and `dept_name` = 'HR'.

### Inserting a single row — all columns

When providing values for every column in table order, the column list can be omitted:

```sql
INSERT INTO departments
VALUES (2, 'Engineering');
```

> **Note:** Omitting the column list is shorter but fragile — if the table structure changes later (columns reordered, added, or removed), the statement may break or insert values into the wrong columns. Explicitly listing columns is recommended.

### Inserting multiple rows

Use a single `INSERT INTO` with multiple value sets separated by commas:

```sql
INSERT INTO departments (dept_id, dept_name)
VALUES
    (3, 'Marketing'),
    (4, 'Finance'),
    (5, 'Operations');
```

This is more efficient than executing separate `INSERT` statements for each row.

### Inserting with default and auto-generated values

When a column has a `DEFAULT` value or is auto-generated (e.g., `SERIAL`), you can omit it from the column list and the database fills it in:

```sql
INSERT INTO employees (name, age, department_id, salary)
VALUES ('Alice Johnson', 30, 1, 60000.00);
```

Here `id` is omitted — PostgreSQL's `SERIAL` auto-generates the next value. You can also explicitly request the default for a column using the `DEFAULT` keyword:

```sql
INSERT INTO employees (name, age, department_id, salary)
VALUES ('Bob Smith', 45, 2, DEFAULT);
```

Bob's `salary` is set to 30000 (the `DEFAULT` value defined in the table).

### Inserting from a SELECT (INSERT INTO ... SELECT)

You can insert rows into one table using the results of a query on another:

```sql
INSERT INTO employees (name, age, department_id, salary)
SELECT name, age, department_id, salary
FROM temp_employees
WHERE age >= 18;
```

> **Note:** The source table must exist. The number of columns returned by the `SELECT` must match the number of target columns, and their data types must be compatible (the database performs automatic conversion where supported). Values are mapped to target columns by position, not by name.

### Constraint enforcement on INSERT

The database checks all applicable constraints when inserting rows. If a constraint is violated, the row is rejected with an error.

```sql
-- Rejected: CHECK (age >= 18) fails
INSERT INTO employees (name, age, department_id, salary)
VALUES ('Young Intern', 16, 1, 35000.00);

-- Rejected: NOT NULL on name fails
INSERT INTO employees (name, age, department_id, salary)
VALUES (NULL, 25, 1, 40000.00);

-- Rejected: FOREIGN KEY fails — department 99 does not exist
INSERT INTO employees (name, age, department_id, salary)
VALUES ('Jane Doe', 28, 99, 45000.00);

-- Rejected: UNIQUE on dept_name fails — 'HR' already exists
INSERT INTO departments (dept_id, dept_name)
VALUES (10, 'HR');
```

See [Constraints](06_sql.md#constraints) for a full reference.

## Populating the sample data

The following statements populate both tables with the sample data used later by `UPDATE` and `DELETE`.

> **Note:** If the tables already contain rows from earlier examples, reset them first. Truncate `employees` before `departments` because the foreign key depends on the parent table:
>
> ```sql
> TRUNCATE TABLE employees RESTART IDENTITY;
> TRUNCATE TABLE departments;
> ```

Insert the sample data:

```sql
INSERT INTO departments (dept_id, dept_name)
VALUES
    (1, 'HR'),
    (2, 'Engineering'),
    (3, 'Marketing'),
    (4, 'Finance'),
    (5, 'Operations');

INSERT INTO employees (name, age, department_id, salary)
VALUES
    ('Alice Johnson', 30, 1, 60000.00),
    ('Bob Smith',     45, 2, 85000.00),
    ('Charlie Brown', 28, 3, 55000.00),
    ('David White',   50, 4, 90000.00),
    ('Emma Davis',    35, 2, 78000.00);
```

The resulting `departments` table:

| dept_id | dept_name   |
|---------|-------------|
| 1       | HR          |
| 2       | Engineering |
| 3       | Marketing   |
| 4       | Finance     |
| 5       | Operations  |

The resulting `employees` table:

| id | name          | age | department_id | salary   |
|----|---------------|-----|---------------|----------|
| 1  | Alice Johnson | 30  | 1             | 60000.00 |
| 2  | Bob Smith     | 45  | 2             | 85000.00 |
| 3  | Charlie Brown | 28  | 3             | 55000.00 |
| 4  | David White   | 50  | 4             | 90000.00 |
| 5  | Emma Davis    | 35  | 2             | 78000.00 |

## UPDATE

The `UPDATE` statement modifies values in existing rows. It specifies:

- The table to update
- A `SET` clause containing one or more column assignments
- An optional `WHERE` clause to identify which rows to update (if omitted, all rows are updated)

### Updating a single column

Give Alice (id = 1) a raise:

```sql
UPDATE employees
SET salary = 65000.00
WHERE id = 1;
```

### Updating multiple columns

Change Bob's (id = 2) department and salary in one statement:

```sql
UPDATE employees
SET department_id = 1,
    salary = 90000.00
WHERE id = 2;
```

> **Note:** Using the primary key in `WHERE` ensures exactly one row is updated. Filtering by a non-unique column like `name` could affect multiple rows if duplicate names exist.

### Updating with an expression

Give all Engineering employees (department_id = 2) a 10% raise:

```sql
UPDATE employees
SET salary = salary * 1.10
WHERE department_id = 2;
```

> **Warning:** An `UPDATE` without a `WHERE` clause modifies **every row** in the table. Always double-check the `WHERE` condition before executing.

```sql
-- This sets EVERY employee's salary to 50000 — usually not intended
UPDATE employees
SET salary = 50000.00;
```

## DELETE

The `DELETE` statement removes rows from a table.

### Deleting specific rows

Remove the employee with id = 3:

```sql
DELETE FROM employees
WHERE id = 3;
```

### Deleting all rows

Remove all rows from a table while keeping its structure:

```sql
DELETE FROM employees;
```

> **Warning:** A `DELETE` without a `WHERE` clause removes **every row** in the table. The table structure, constraints, and indexes remain intact.

> **Note:** `TRUNCATE TABLE` also removes all rows but is typically faster because it does not scan and delete rows individually. See [TRUNCATE TABLE](08_sql_ddl.md#truncate-table) in the DDL chapter for a full comparison.

## Foreign Key Actions

When you delete or update a row in a parent table (e.g. `departments`), what should happen to the rows in the child table (e.g. `employees`) that depend on it? The **foreign key action** answers this question. You set it in the foreign key definition using `ON DELETE` and `ON UPDATE`. See [Constraints](06_sql.md#constraints) for a summary of all actions.

The examples below assume `employees.department_id` references `departments.dept_id` — meaning each employee is linked to a department.

**Default behavior (NO ACTION / RESTRICT)** — the operation is rejected if dependent rows exist:

```sql
-- Rejected: employees still reference department 1
DELETE FROM departments
WHERE dept_id = 1;

-- Rejected: employees still reference department 2
UPDATE departments
SET dept_id = 99
WHERE dept_id = 2;
```

**CASCADE** — the change propagates to dependent rows:

```sql
-- Table definition:
-- FOREIGN KEY (department_id) REFERENCES departments(dept_id)
--     ON DELETE CASCADE ON UPDATE CASCADE

-- Deleting department 1 also deletes all employees in department 1
DELETE FROM departments
WHERE dept_id = 1;

-- Changing dept_id from 2 to 20 also updates department_id
-- in all employees that referenced department 2
UPDATE departments
SET dept_id = 20
WHERE dept_id = 2;
```

**SET NULL** — the foreign key column in dependent rows is set to NULL:

```sql
-- Table definition:
-- FOREIGN KEY (department_id) REFERENCES departments(dept_id)
--     ON DELETE SET NULL ON UPDATE SET NULL

-- Deleting department 1 sets department_id to NULL
-- for all employees that referenced department 1
DELETE FROM departments
WHERE dept_id = 1;
```

**SET DEFAULT** — the foreign key column is set to its default value:

```sql
-- Table definition:
-- department_id INTEGER DEFAULT 0,
-- FOREIGN KEY (department_id) REFERENCES departments(dept_id)
--     ON DELETE SET DEFAULT

-- Deleting department 1 sets department_id to 0
-- for all employees that referenced department 1
-- (department 0 must exist in the departments table)
DELETE FROM departments
WHERE dept_id = 1;
```

> **Note:** `SET NULL` requires the foreign key column to allow NULL. `SET DEFAULT` requires the default value to reference an existing row in the parent table. MySQL's InnoDB engine does not support `SET DEFAULT`.

## MERGE

The `MERGE` statement combines conditional `INSERT`, `UPDATE`, and `DELETE` operations into a single statement. It compares rows from a source with rows in a target table using a matching condition.

For example, update an existing department's name or insert it if it does not exist:

```sql
MERGE INTO departments AS target
USING (VALUES (6, 'IT')) AS source (dept_id, dept_name)
ON target.dept_id = source.dept_id
WHEN MATCHED THEN
    UPDATE SET dept_name = source.dept_name
WHEN NOT MATCHED THEN
    INSERT (dept_id, dept_name)
    VALUES (source.dept_id, source.dept_name);
```

> **Note:** PostgreSQL supports `MERGE` starting with version 15. Support and syntax vary across database systems.

---

[← Previous: SQL DDL](08_sql_ddl.md) | [Next: SQL Data Query Language (DQL) →](10_sql_dql.md)
