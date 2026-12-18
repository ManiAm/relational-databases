# Triggers

A **trigger** is a database object that automatically executes a function when a specified event occurs on a table or view — such as an `INSERT`, `UPDATE`, or `DELETE`.

> **Note:** Trigger syntax varies between database systems. The examples in this chapter use PostgreSQL.

## Why Use Triggers

| Purpose                      | Description                                                                              |
|------------------------------|------------------------------------------------------------------------------------------|
| **Enforce business rules**   | Reject or modify data that violates rules the schema alone cannot express                |
| **Maintain audit trails**    | Automatically log who changed what and when                                              |
| **Keep derived data in sync**| Update summary tables, counters, or cached values when source data changes               |
| **Validate across tables**   | Check conditions that involve more than one table before allowing a change               |

## Trigger Timing and Granularity

A trigger fires at a specific **timing** relative to the event and at a specific **granularity**:

| Timing     | Description                                                                                       |
|------------|---------------------------------------------------------------------------------------------------|
| `BEFORE`   | Fires before the row is written. The trigger function can inspect and modify the new values.      |
| `AFTER`    | Fires after the row is written. Useful for logging or notifying other systems.                    |

| Granularity          | Description                                                                             |
|----------------------|-----------------------------------------------------------------------------------------|
| `FOR EACH ROW`       | The function runs once per affected row.                                                |
| `FOR EACH STATEMENT` | The function runs once per SQL statement, regardless of how many rows are affected.     |

## Two-Step Creation in PostgreSQL

In PostgreSQL, creating a trigger requires two steps:

1. **Define a trigger function** — a function that returns `TRIGGER` and contains the logic to execute.
2. **Attach the trigger** — a `CREATE TRIGGER` statement that binds the function to a table and event.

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

## Creating a Trigger

Suppose the `employees` table has a `last_modified` column:

```sql
ALTER TABLE employees
ADD COLUMN last_modified TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
```

> **Note:** `TIMESTAMPTZ` (timestamp with time zone) is generally preferred over `TIMESTAMP` for recording modification times, as it stores the value in UTC and adjusts for the session's time zone on retrieval.

The following trigger automatically updates `last_modified` whenever a row is inserted or updated.

**Step 1 — Define the trigger function:**

```sql
CREATE FUNCTION set_last_modified()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.last_modified := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;
```

**Step 2 — Attach the trigger to the table:**

```sql
CREATE TRIGGER trg_set_last_modified
BEFORE INSERT OR UPDATE ON employees
FOR EACH ROW
EXECUTE FUNCTION set_last_modified();
```

- `BEFORE INSERT OR UPDATE` — the trigger fires before the row is written, allowing the function to modify it.
- `FOR EACH ROW` — the function runs once per affected row.

<img src="../pics/trigger.png" alt="Trigger flow: SQL event invokes the trigger, which calls the trigger function" width="300">

## The NEW and OLD Variables

Inside a trigger function, PostgreSQL provides two special record variables that give access to the row data involved in the event:

| Variable | Available In                  | Description                                       |
|----------|-------------------------------|---------------------------------------------------|
| `NEW`    | `INSERT`, `UPDATE`            | The row after the change. Can be modified in a `BEFORE` trigger. |
| `OLD`    | `UPDATE`, `DELETE`            | The row before the change. Always read-only.      |

In the example above, `NEW.last_modified := CURRENT_TIMESTAMP` modifies the incoming row's `last_modified` value before it is written to the table. `RETURN NEW` passes the modified row back to PostgreSQL so the operation proceeds with the updated values.

> **Note:** Returning `NULL` from a row-level `BEFORE` trigger silently skips the operation for that row.

### Timestamp Functions

The trigger above uses `CURRENT_TIMESTAMP`. PostgreSQL offers several timestamp functions that differ in what moment they capture:

| Function               | Returns                   |
|------------------------|---------------------------|
| `CURRENT_TIMESTAMP`    | Transaction start time    |
| `statement_timestamp()`| Statement start time      |
| `clock_timestamp()`    | Actual current time       |

> **Note:** `CURRENT_TIMESTAMP` returns the transaction's start time, not the exact wall-clock time at which the trigger executes. For the actual current time, use `clock_timestamp()`. For most audit-trail purposes, the transaction start time is appropriate.

## Viewing Triggers

To list all triggers on a table, query the `information_schema`:

```sql
SELECT trigger_name, event_manipulation, action_timing
FROM information_schema.triggers
WHERE event_object_schema = 'public'
  AND event_object_table = 'employees'
ORDER BY trigger_name, event_manipulation;
```

```text
trigger_name          |event_manipulation|action_timing|
----------------------+------------------+-------------+
trg_set_last_modified |INSERT            |BEFORE       |
trg_set_last_modified |UPDATE            |BEFORE       |
```

> **Note:** `information_schema.triggers` only exposes triggers on tables and views for which the current user has sufficient privileges.

## Dropping a Trigger

To remove a trigger:

```sql
DROP TRIGGER trg_set_last_modified ON employees;
```

Use `IF EXISTS` to avoid an error when the trigger does not exist:

```sql
DROP TRIGGER IF EXISTS trg_set_last_modified ON employees;
```

> **Note:** Dropping a trigger does not drop the associated trigger function. Drop the function separately with `DROP FUNCTION set_last_modified()` if it is no longer needed.

## Best Practices

- **Keep trigger functions short** — A trigger runs inside the same transaction as the triggering statement. Long-running logic slows down every `INSERT`, `UPDATE`, or `DELETE` on that table.
- **Avoid cascading triggers** — A trigger that modifies another table can fire additional triggers on that table. Chains of triggers are difficult to debug and can cause unexpected behavior.
- **Prefer `BEFORE` triggers for validation** — Use `BEFORE` triggers to reject or modify data before it is written. Use `AFTER` triggers for side effects like logging or notifications.
- **Name triggers descriptively** — Use a prefix such as `trg_` followed by a clear description (e.g., `trg_set_last_modified`) so the trigger's purpose is obvious.
- **Document trigger behavior** — Triggers execute implicitly, making them easy to overlook. Document which triggers exist on each table and what they do.

---

[← Previous: Stored Routines](21_stored_procedures.md) | [Next: Transaction Processing →](23_transactions.md)
