# Using Cursors

SQL retrieval operations work with **result sets** — the rows (zero or more) returned by a query. With a regular `SELECT` statement, database clients typically retrieve and buffer the entire result set, although some drivers support streaming results incrementally. You can use [`LIMIT` and `OFFSET`](10_sql_dql.md#limiting-results) to retrieve a subset, but each call re-executes the query without remembering where the previous call left off.

A **cursor** solves this problem. It is a server-side mechanism that maintains a position within a query's result set, allowing rows to be retrieved individually or in batches without re-executing the query. Depending on the database, cursor type, and execution plan, rows may be produced incrementally or materialized on the server.

> **Note:** Examples use PostgreSQL. See [Cursors in MySQL](#cursors-in-mysql) for syntax differences.

## Why Use Cursors

Most of the time, set-based operations are both simpler and faster than processing rows individually. Cursors are useful in the narrow set of cases where row-by-row processing is genuinely required:

| Use Case                                | Description                                                                                   |
|-----------------------------------------|-----------------------------------------------------------------------------------------------|
| **Row-dependent logic**                 | Each row's processing depends on the result of the previous row                               |
| **Calling a procedure per row**         | A stored procedure must be invoked once for each row with different arguments                 |
| **Streaming large results to a client** | Fetching rows in small batches to avoid loading millions of rows into client memory at once   |
| **Server-side pagination**              | Holding a stable snapshot of a result set across multiple fetch requests                      |
| **Administrative scripts**              | Iterating over database objects (tables, indexes) to perform maintenance                      |

> **Note:** Processing rows individually using cursors is sometimes called **RBAR** (Row-By-Agonizing-Row). However, cursors are also useful for incremental batch retrieval of large result sets, even when row-by-row processing is not required.

> **Note:** Even with a cursor, the database may need to fully process certain operations — such as sorting — before it can return the first row.

## Cursor Lifecycle

Every cursor follows the following lifecycle:

| Step        | Description                                                                                 |
|-------------|---------------------------------------------------------------------------------------------|
| **DECLARE** | Define a cursor, optionally associating it with a query                                     |
| **OPEN**    | Initialize query execution and establish cursor state (a *portal* in PostgreSQL)            |
| **FETCH**   | Retrieve one or more rows and update the cursor's position                                  |
| **CLOSE**   | Release the cursor and its associated resources                                             |

The number of explicit steps depends on context. SQL-level cursors in PostgreSQL combine declare and open into a single `DECLARE` step, while explicit PL/pgSQL cursors separate them.

<img src="../pics/cursor-lifecycle.png" alt="Cursor lifecycle: DECLARE, OPEN, FETCH loop, CLOSE" width="700">

## Sample Table

The examples below use the `employees` table from [Stored Routines](21_stored_procedures.md):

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

## SQL-Level Cursors

PostgreSQL supports cursors directly at the SQL command level using `DECLARE`, `FETCH`, `MOVE`, and `CLOSE`. By default, a cursor must be declared inside an explicit transaction block and remains available only until that transaction ends.

A cursor declared with `WITH HOLD` can survive a successful commit and be accessed by subsequent transactions within the same session (see [WITH HOLD Cursors](#with-hold-cursors)).

### Declaring

As noted in the lifecycle table, `DECLARE` at the SQL level both defines and opens the cursor in a single step:

```sql
BEGIN;

DECLARE emp_cursor CURSOR FOR
    SELECT id, name, salary FROM employees ORDER BY salary DESC;
```

The cursor `emp_cursor` is now open and positioned **before** the first row.

### Fetching

`FETCH` retrieves one or more rows from the cursor and advances its position:

```sql
-- Fetch the first row
FETCH NEXT FROM emp_cursor;
```

```text
 id |  name   | salary
----+---------+---------
  2 | Bob     | 7000.00
```

```sql
-- Fetch the next two rows
FETCH FORWARD 2 FROM emp_cursor;
```

```text
 id |  name    | salary
----+----------+---------
  3 | Charlie  | 6500.00
  1 | Alice    | 5000.00
```

### Closing

Always close the cursor when done to free server resources:

```sql
CLOSE emp_cursor;
COMMIT;
```

### FETCH Directions

A cursor maintains a position within the result set. Each `FETCH` retrieves rows and advances (or moves back) the cursor. The direction keyword controls which rows are returned:

| Direction          | Description                                                                   | `SCROLL` Required |
|--------------------|-------------------------------------------------------------------------------|-------------------|
| `NEXT`             | Next row (default)                                                            | No                |
| `PRIOR`            | Previous row                                                                  | Yes               |
| `FIRST`            | First row of the result set                                                   | Yes               |
| `LAST`             | Last row of the result set                                                    | Yes               |
| `ABSOLUTE n`       | The row at absolute position *n* (1-indexed; negative counts from the end)    | Yes               |
| `RELATIVE n`       | The row *n* positions from the current one (positive = forward, negative = backward, 0 = current row) | For negative *n*  |
| `FORWARD n`        | Next *n* rows                                                                 | No                |
| `FORWARD ALL`      | All remaining rows                                                            | No                |
| `BACKWARD n`       | Previous *n* rows                                                             | Yes               |
| `BACKWARD ALL`     | All rows before the current position                                          | Yes               |

> **Note:** Declare a cursor with `SCROLL` when backward or non-sequential fetching is needed (see [Scroll Cursors](#scroll-cursors)). PostgreSQL may allow backward fetching without an explicit `SCROLL` declaration for certain query plans, but applications should not rely on this behavior. Explicitly declaring `NO SCROLL` prohibits backward fetching entirely.

### Scroll Cursors

Declare a cursor with `SCROLL` to enable non-sequential access:

```sql
BEGIN;

DECLARE emp_scroll SCROLL CURSOR FOR
    SELECT id, name, salary FROM employees ORDER BY id;

-- Jump to the last row
FETCH LAST FROM emp_scroll;
```

```text
 id |  name   | salary
----+---------+---------
  3 | Charlie | 6500.00
```

```sql
-- Move back to the first row
FETCH FIRST FROM emp_scroll;
```

```text
 id | name  | salary
----+-------+---------
  1 | Alice | 5000.00
```

```sql
-- Fetch the row at absolute position 2
FETCH ABSOLUTE 2 FROM emp_scroll;
```

```text
 id | name | salary
----+------+---------
  2 | Bob  | 7000.00
```

```sql
CLOSE emp_scroll;
COMMIT;
```

### MOVE — Reposition Without Fetching

`MOVE` repositions the cursor without returning any rows. It accepts the same directions as `FETCH`:

```sql
BEGIN;

DECLARE emp_cursor CURSOR FOR
    SELECT id, name, salary FROM employees ORDER BY id;

-- Skip the first 2 rows without returning them
MOVE FORWARD 2 FROM emp_cursor;

-- Fetch the third row
FETCH NEXT FROM emp_cursor;
```

```text
 id |  name   | salary
----+---------+---------
  3 | Charlie | 6500.00
```

```sql
CLOSE emp_cursor;
COMMIT;
```

### WITH HOLD Cursors

By default, a cursor is closed when its transaction ends. `WITH HOLD` lets a cursor survive a `COMMIT` so it can be used across multiple transactions in the same session:

```sql
BEGIN;

DECLARE emp_hold CURSOR WITH HOLD FOR
    SELECT id, name FROM employees ORDER BY id;

-- Fetch the first row inside the transaction
FETCH NEXT FROM emp_hold;
```

```text
 id | name
----+-------
  1 | Alice
```

```sql
COMMIT;

-- The cursor is still open after COMMIT
FETCH NEXT FROM emp_hold;
```

```text
 id | name
----+------
  2 | Bob
```

```sql
-- Always close WITH HOLD cursors explicitly
CLOSE emp_hold;
```

> **Note:** At `COMMIT` time, PostgreSQL materializes the result data needed for subsequent fetches from a `WITH HOLD` cursor into memory or temporary storage. This can make `COMMIT` slow and consume significant server resources for large result sets. Always `CLOSE` the cursor when done — otherwise the materialized data remains cached until the session ends. A `WITH HOLD` cursor does not survive the rollback of its creating transaction.

> **Note:** PostgreSQL does not allow `WITH HOLD` or `SCROLL` for cursors whose queries contain `FOR UPDATE` or `FOR SHARE`.

## PL/pgSQL Cursors

Inside PL/pgSQL functions and `DO` blocks, cursors are accessed through **cursor variables**. These variables use the special data type `refcursor`, which holds a reference (a name) to an open cursor on the server. PL/pgSQL provides two ways to declare cursor variables:

| Style                | Description                                                                       |
|----------------------|-----------------------------------------------------------------------------------|
| **Unbound cursor**   | Declared as `refcursor` — not associated with any query; can be opened for any query later |
| **Bound cursor**     | Declared with `CURSOR FOR query` — permanently associated with a specific query            |

### Declaring Cursor Variables

```sql
DECLARE
    -- Unbound: can be opened for any query
    cur_unbound refcursor;

    -- Bound: query is fixed at declaration
    cur_bound CURSOR FOR
        SELECT id, name, salary FROM employees ORDER BY id;

    -- Bound with parameters: query accepts arguments at open time
    cur_param CURSOR (dept VARCHAR) FOR
        SELECT id, name, salary FROM employees WHERE department = dept;
```

### Opening, Fetching, and Closing

The following function demonstrates the explicit cursor lifecycle in PL/pgSQL — declaring, opening, fetching in a loop, and closing:

```sql
CREATE FUNCTION list_employees_by_dept(dept_name VARCHAR)
RETURNS TEXT
LANGUAGE plpgsql
AS $$
DECLARE
    cur CURSOR FOR
        SELECT name, salary FROM employees
        WHERE department = dept_name
        ORDER BY name;
    emp_name VARCHAR;
    emp_salary NUMERIC;
    result TEXT := '';
BEGIN
    OPEN cur;

    LOOP
        FETCH NEXT FROM cur INTO emp_name, emp_salary;
        EXIT WHEN NOT FOUND;

        result := result || emp_name || ': ' || emp_salary || E'\n';
    END LOOP;

    CLOSE cur;
    RETURN result;
END;
$$;
```

```sql
SELECT list_employees_by_dept('IT');
```

```text
 list_employees_by_dept
------------------------
 Bob: 7000.00

```

Key details:

- **`OPEN cur`** — executes the cursor's query. Variable values (such as `dept_name`) are captured at this point, so later changes to those variables do not affect the query.
- **`FETCH NEXT FROM cur INTO ...`** — retrieves one row and assigns its columns to the listed target variables.
- **`EXIT WHEN NOT FOUND`** — PL/pgSQL sets the special `FOUND` variable to `FALSE` when `FETCH` returns no row, signaling the end of the result set.
- **`CLOSE cur`** — releases the cursor and its server-side resources.

### Opening an Unbound Cursor

An unbound cursor variable (declared as plain `refcursor`) is not associated with a query at declaration time. You bind it to a query when you open it:

```sql
CREATE FUNCTION count_high_earners(threshold NUMERIC)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    cur refcursor;
    emp_salary NUMERIC;
    counter INTEGER := 0;
BEGIN
    OPEN cur FOR
        SELECT salary FROM employees WHERE salary > threshold;

    LOOP
        FETCH NEXT FROM cur INTO emp_salary;
        EXIT WHEN NOT FOUND;
        counter := counter + 1;
    END LOOP;

    CLOSE cur;
    RETURN counter;
END;
$$;
```

```sql
SELECT count_high_earners(5500);
```

```text
 count_high_earners
--------------------
                  2
```

> **Note:** The `count_high_earners` function above is a valid demonstration of an unbound cursor, but in practice this task is better accomplished with a single set-based query:
>
> ```sql
> SELECT COUNT(*) FROM employees WHERE salary > 5500;
> ```
>
> Always consider whether a set-based approach can replace a cursor loop.

> **Note:** An unbound cursor can also be opened with a dynamically constructed query using `OPEN cur FOR EXECUTE query_string`. This is useful when the table name, column list, or filter conditions must vary at runtime.

### Opening a Parameterized Bound Cursor

A bound cursor declared with parameters receives its argument values at `OPEN` time:

```sql
DO $$
DECLARE
    cur CURSOR (dept VARCHAR) FOR
        SELECT name, salary FROM employees WHERE department = dept;
    emp_name VARCHAR;
    emp_salary NUMERIC;
BEGIN
    OPEN cur(dept := 'Finance');

    LOOP
        FETCH NEXT FROM cur INTO emp_name, emp_salary;
        EXIT WHEN NOT FOUND;
        RAISE NOTICE '% earns %', emp_name, emp_salary;
    END LOOP;

    CLOSE cur;
END;
$$;
```

```text
NOTICE:  Charlie earns 6500.00
```

## Cursor FOR Loops

PL/pgSQL provides a `FOR` loop that handles the entire cursor lifecycle automatically — it opens the cursor, fetches each row into a record variable, and closes the cursor when the loop finishes. This is the most concise and common way to iterate over query results.

### Implicit Cursor (Inline Query)

When the loop contains a query directly, PL/pgSQL creates an internal cursor behind the scenes:

```sql
DO $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT name, department, salary
        FROM employees
        ORDER BY salary DESC
    LOOP
        RAISE NOTICE '% (%) — %', rec.name, rec.department, rec.salary;
    END LOOP;
END;
$$;
```

```text
NOTICE:  Bob (IT) — 7000.00
NOTICE:  Charlie (Finance) — 6500.00
NOTICE:  Alice (HR) — 5000.00
```

No `DECLARE CURSOR`, `OPEN`, `FETCH`, or `CLOSE` is needed — the `FOR` loop manages everything.

> **Note:** PL/pgSQL `FOR` loops use a cursor internally to fetch rows in batches, so they handle large result sets without loading all rows into memory at once.

### Explicit Cursor in a FOR Loop

You can also use a `FOR` loop with a previously declared bound cursor. The loop variable (`rec`) is automatically declared as a `RECORD` — no explicit declaration is needed:

```sql
DO $$
DECLARE
    cur CURSOR FOR
        SELECT name, salary FROM employees WHERE department = 'IT';
BEGIN
    FOR rec IN cur LOOP
        RAISE NOTICE '% earns %', rec.name, rec.salary;
    END LOOP;
    -- No CLOSE needed — the FOR loop handles it
END;
$$;
```

```text
NOTICE:  Bob earns 7000.00
```

Parameterized bound cursors also work in `FOR` loops — pass argument values directly at the loop:

```sql
DO $$
DECLARE
    cur CURSOR (dept VARCHAR) FOR
        SELECT name, salary FROM employees WHERE department = dept;
BEGIN
    FOR rec IN cur('IT') LOOP
        RAISE NOTICE '% earns %', rec.name, rec.salary;
    END LOOP;
END;
$$;
```

```text
NOTICE:  Bob earns 7000.00
```

## Returning Cursors from Functions

A function can return a `refcursor` value, allowing the caller to fetch rows from the cursor. This is useful for returning large result sets without materializing them entirely in the function:

```sql
CREATE FUNCTION open_employee_cursor(dept_name VARCHAR)
RETURNS refcursor
LANGUAGE plpgsql
AS $$
DECLARE
    cur refcursor := 'emp_cur';
BEGIN
    OPEN cur FOR
        SELECT id, name, salary
        FROM employees
        WHERE department = dept_name
        ORDER BY name;
    RETURN cur;
END;
$$;
```

The caller opens a transaction, calls the function, and fetches from the returned cursor:

```sql
BEGIN;

SELECT open_employee_cursor('IT');
```

```text
 open_employee_cursor
----------------------
 emp_cur
```

```sql
FETCH ALL FROM emp_cur;
```

```text
 id | name | salary
----+------+---------
  2 | Bob  | 7000.00
```

```sql
CLOSE emp_cur;
COMMIT;
```

> **Note:** Assigning a string value to a `refcursor` variable (e.g., `cur refcursor := 'emp_cur'`) sets the portal name, which the caller uses in `FETCH` and `CLOSE` commands. If no name is assigned, PostgreSQL generates a unique name automatically.

> **Note:** The returned `refcursor` is valid only while the underlying cursor remains open. The caller must fetch from it within the same session and transaction, because ordinary PL/pgSQL cursors are automatically closed when the transaction ends. This is particularly important when the application uses autocommit — the cursor would be closed immediately after the function returns.

## Cursors in MySQL

MySQL supports SQL cursor declarations inside stored programs such as stored procedures and functions. Unlike PostgreSQL, MySQL does not provide standalone SQL commands for declaring and fetching cursors outside stored programs. Client applications can also use server-side cursors through supported connector APIs (e.g., the prepared-statement protocol).

MySQL cursors are more restricted than PostgreSQL cursors:

| Feature                      | PostgreSQL                                    | MySQL                                     |
|------------------------------|-----------------------------------------------|-------------------------------------------|
| **SQL cursor declaration**   | Standalone SQL or PL/pgSQL                    | Stored programs only                      |
| **Scroll direction**         | Forward and backward (`SCROLL`)               | Forward only                              |
| **Sensitivity**              | Insensitive — changes to underlying data are generally not reflected in an open cursor | Asensitive — sensitivity is implementation-dependent |
| **Updatable**                | Yes, subject to query restrictions            | No                                        |
| **End-of-data detection**    | `FOUND` variable (PL/pgSQL)                   | `NOT FOUND` condition handler             |
| **Cursor FOR loops**         | Supported in PL/pgSQL                         | Not supported                             |
| **Return cursor to caller**  | Yes (`refcursor`)                             | No                                        |
| **WITH HOLD**                | Yes                                           | No                                        |

> **Note:** MySQL classifies its cursors as *asensitive*, but its server-side implementation materializes results into an internal temporary table. In practice, applications should not assume that an open MySQL cursor reflects subsequent modifications to the underlying data.

### MySQL Cursor Example

MySQL requires a specific declaration order inside the `BEGIN ... END` block: local variables first, then cursors, then handlers. A `CONTINUE HANDLER` for the `NOT FOUND` condition detects when the cursor has no more rows to return:

```sql
DELIMITER //

CREATE PROCEDURE list_department_salaries(IN dept_name VARCHAR(100))
BEGIN
    -- 1. Declare variables
    DECLARE done INT DEFAULT FALSE;
    DECLARE emp_name VARCHAR(100);
    DECLARE emp_salary DECIMAL(10,2);

    -- 2. Declare cursor
    DECLARE emp_cursor CURSOR FOR
        SELECT name, salary FROM employees
        WHERE department = dept_name;

    -- 3. Declare handler (must come after cursor)
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;

    OPEN emp_cursor;

    read_loop: LOOP
        FETCH emp_cursor INTO emp_name, emp_salary;
        IF done THEN
            LEAVE read_loop;
        END IF;

        -- Process each row
        SELECT CONCAT(emp_name, ': ', emp_salary) AS employee_info;
    END LOOP;

    CLOSE emp_cursor;
END //

DELIMITER ;
```

```sql
CALL list_department_salaries('IT');
```

> **Note:** In MySQL, the declaration order within a `BEGIN ... END` block is strict: (1) local variables, (2) conditions, (3) cursors, (4) handlers. Placing them out of order causes a syntax error. PostgreSQL's PL/pgSQL has no such ordering restriction within the `DECLARE` section.

## Best Practices

- **Prefer set-based operations** — Statements like `UPDATE ... FROM`, `INSERT ... SELECT`, or `DELETE ... USING` are almost always faster than cursor loops. Use cursors only when the task genuinely requires row-by-row processing (see [Why Use Cursors](#why-use-cursors)).
- **Use cursor FOR loops in PL/pgSQL** — The `FOR rec IN (SELECT ...) LOOP` form is shorter, safer, and handles open/close automatically. Reserve explicit `DECLARE`/`OPEN`/`FETCH`/`CLOSE` for cases that need scroll access or returning a cursor to the caller.
- **Always close cursors** — Especially `WITH HOLD` cursors, which persist after `COMMIT` and hold server resources until explicitly closed or the session ends.
- **Fetch in batches for large results** — When streaming results to a client at the SQL level, use `FETCH FORWARD n` to retrieve manageable batches rather than `FETCH ALL`.
- **Declare NO SCROLL when possible** — `NO SCROLL` lets PostgreSQL choose a simpler execution strategy. Only use `SCROLL` when backward or non-sequential access is required.
- **Keep cursor transactions short** — Long-running transactions retain locks and [MVCC](24_concurrency_and_wal.md) snapshots, preventing cleanup of old row versions and increasing resource consumption.
- **Be careful when modifying the cursor's source table** — Changes made after a cursor is opened may not be visible through that cursor, and uncoordinated modifications can produce unexpected results. PostgreSQL supports positioned updates and deletes using `WHERE CURRENT OF` for eligible cursors.

---

[← Previous: Concurrency & WAL](24_concurrency_and_wal.md) | [Next: Python Database Access →](26_python_database_access.md)
