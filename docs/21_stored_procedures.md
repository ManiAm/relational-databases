# Stored Routines

A **stored routine** is a named block of SQL or procedural code stored in the database. Instead of sending the same sequence of statements from your application every time, you define a routine once and invoke it by name.

| Benefit                      | Description                                                                              |
|------------------------------|------------------------------------------------------------------------------------------|
| **Encapsulate logic**        | Wrap complex queries, loops, and conditions into a single callable routine               |
| **Reduce network traffic**   | Execute multiple database operations with a single call                                  |
| **Reuse execution plans**    | Allow the database to cache and reuse execution plans where applicable                   |
| **Control access**           | Provide controlled access to underlying data using appropriate privileges and security settings |
| **Promote code reuse**       | Share common database logic across multiple applications                                 |

Stored routine syntax varies significantly between database systems. The examples in this chapter use PostgreSQL.

PostgreSQL supports two types of stored routines: **functions** and **procedures**. Both can be written in plain SQL, **PL/pgSQL** (PostgreSQL's built-in procedural language), or other supported languages. PL/pgSQL supports procedural constructs such as variables, loops, conditionals, and exception handling.

| Feature                      | Function                                   | Procedure                                  |
|------------------------------|--------------------------------------------|--------------------------------------------|
| **Creation**                 | `CREATE FUNCTION`                          | `CREATE PROCEDURE`                         |
| **Invocation**               | `SELECT` or SQL expression                 | `CALL`                                     |
| **Return values**            | Scalar, composite, set of rows, or `void`  | Optional output parameters                 |
| **Read data**                | Yes                                        | Yes                                        |
| **Modify data**              | Yes                                        | Yes                                        |
| **Transaction control**      | No                                         | Yes, under certain conditions              |
| **Supported languages**      | SQL, PL/pgSQL, and others                  | SQL, PL/pgSQL, and others                  |

## Sample Table

The examples below use an `employees` table:

```sql
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    department VARCHAR(100),
    salary NUMERIC(10,2)
);

INSERT INTO employees (name, department, salary)
VALUES ('Alice', 'HR', 5000.00),
       ('Bob', 'IT', 7000.00),
       ('Charlie', 'Finance', 6500.00);
```

```text
id|name   |department|salary |
--+-------+----------+-------+
 1|Alice  |HR        |5000.00|
 2|Bob    |IT        |7000.00|
 3|Charlie|Finance   |6500.00|
```

## Creating a Simple Function

The following function returns all rows from the `employees` table:

```sql
CREATE FUNCTION get_all_employees()
RETURNS SETOF employees
LANGUAGE SQL
AS $$
    SELECT * FROM employees;
$$;
```

- `RETURNS SETOF employees` — the function returns a set of rows matching the `employees` table structure.
- `LANGUAGE SQL` — the body contains plain SQL (no procedural logic needed here).
- `$$` — **dollar quoting** delimits the function body, avoiding conflicts with single quotes inside the SQL.

Call the function in a `SELECT` statement:

```sql
SELECT * FROM get_all_employees() ORDER BY id;
```

```text
id|name   |department|salary |
--+-------+----------+-------+
 1|Alice  |HR        |5000.00|
 2|Bob    |IT        |7000.00|
 3|Charlie|Finance   |6500.00|
```

## Input Parameters

The following function accepts a department name and returns only the matching employees:

```sql
CREATE FUNCTION get_employees_by_dept(dept_name VARCHAR)
RETURNS SETOF employees
LANGUAGE SQL
AS $$
    SELECT *
    FROM employees
    WHERE department = dept_name;
$$;
```

```sql
SELECT * FROM get_employees_by_dept('IT');
```

```text
id|name|department|salary |
--+----+----------+-------+
 2|Bob |IT        |7000.00|
```

## Output Parameters

Output parameters (`OUT`) let a function declare named return values directly in its parameter list instead of using a separate `RETURNS` clause. PostgreSQL infers the return type from the `OUT` parameters automatically. This approach is particularly useful when a function needs to return multiple named values.

The following function calculates the total salary for a given department:

```sql
CREATE FUNCTION get_total_salary_by_dept(
    dept_name VARCHAR,
    OUT total_salary NUMERIC
)
LANGUAGE SQL
AS $$
    SELECT COALESCE(SUM(salary), 0)
    FROM employees
    WHERE department = dept_name;
$$;
```

> **Note:** `SUM()` returns `NULL` when no rows match the `WHERE` condition. `COALESCE(SUM(salary), 0)` converts that `NULL` to zero.

The `OUT` parameter `total_salary` becomes the return value:

```sql
SELECT get_total_salary_by_dept('IT');
```

```text
get_total_salary_by_dept|
------------------------+
                 7000.00|
```

Use the function in a `FROM` clause to get the output as a named column:

```sql
SELECT total_salary FROM get_total_salary_by_dept('IT');
```

```text
total_salary|
------------+
     7000.00|
```

## Procedures with CALL

Procedures are invoked independently with `CALL` rather than as part of a SQL expression. They are particularly useful for encapsulating data-modification operations or multi-step workflows, especially when transaction control is needed.

```sql
CREATE PROCEDURE give_raise(dept_name VARCHAR, amount NUMERIC)
LANGUAGE SQL
AS $$
    UPDATE employees
    SET salary = salary + amount
    WHERE department = dept_name;
$$;
```

```sql
CALL give_raise('IT', 500);
```

After calling this procedure, Bob's salary increases from 7000.00 to 7500.00.

> **Note:** Procedures are invoked with `CALL` and cannot be used inside SQL expressions. Unlike functions, procedures can execute transaction control statements such as `COMMIT` and `ROLLBACK` under certain conditions — for example, when invoked through a top-level `CALL` outside an explicit transaction block.

## Using Loops

The following function uses a `WHILE` loop to return the numbers 1 through `n`:

```sql
CREATE FUNCTION generate_numbers(n INTEGER)
RETURNS SETOF INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    counter INTEGER := 1;
BEGIN
    WHILE counter <= n LOOP
        RETURN NEXT counter;
        counter := counter + 1;
    END LOOP;
END;
$$;
```

- `DECLARE` — declares local variables.
- `WHILE ... LOOP ... END LOOP` — repeats the body as long as the condition is true.
- `RETURN NEXT` — adds a value to the result set without ending the function.

```sql
SELECT * FROM generate_numbers(5);
```

```text
generate_numbers|
----------------+
               1|
               2|
               3|
               4|
               5|
```

> **Tip:** PostgreSQL provides the built-in function `generate_series(1, 5)` for this exact purpose. The example above uses a manual loop to demonstrate PL/pgSQL control flow.

## Replacing and Dropping Routines

To replace an existing function or procedure without dropping it first, use `CREATE OR REPLACE`:

```sql
CREATE OR REPLACE FUNCTION get_all_employees()
RETURNS SETOF employees
LANGUAGE SQL
AS $$
    SELECT * FROM employees ORDER BY name;
$$;
```

To remove a function or procedure:

```sql
DROP FUNCTION get_all_employees();
DROP PROCEDURE give_raise(VARCHAR, NUMERIC);
```

Use `IF EXISTS` to avoid an error when the routine does not exist:

```sql
DROP FUNCTION IF EXISTS get_all_employees();
```

> **Note:** When dropping a function or procedure, include the parameter types if the name is overloaded (multiple routines with the same name but different parameter lists).

> **Note:** `CREATE OR REPLACE` can modify the body of an existing routine, but it cannot change its input parameter types in place. For functions, it also cannot change the return type. Changing these aspects requires dropping and recreating the routine or defining a separate overloaded routine.

---

[← Previous: Using Views](20_views.md) | [Next: Triggers →](22_triggers.md)
