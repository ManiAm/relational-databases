# Transactions

A **transaction** is a sequence of one or more operations that the database treats as a single logical unit of work. A transaction can be **committed** to preserve its changes or **rolled back** to discard them.

## Why Use Transactions

When a database handles real-world operations — transferring money, placing an order, updating inventory — multiple SQL statements often need to succeed or fail together. A transaction groups these statements into a single logical unit. If all required operations succeed, the application can commit the transaction to make the changes permanent. If an operation fails, the application can roll back the transaction or recover using a savepoint.

> **Note:** Transactions can include both data-retrieval (`SELECT`) and data-modification (`INSERT`, `UPDATE`, `DELETE`, `MERGE`) statements.

## Basic Transaction Syntax

In PostgreSQL, a transaction block starts with `BEGIN` and ends with either `COMMIT` or `ROLLBACK`:

```sql
BEGIN;
-- one or more SQL statements
COMMIT;
```

- `BEGIN` — starts a new transaction.
- `COMMIT` — saves all changes permanently and ends the transaction.
- `ROLLBACK` — undoes all changes and ends the transaction.
- `SAVEPOINT` — creates a named checkpoint within a transaction for partial rollbacks (see [Using Savepoints](#using-savepoints)).

> **Note:** By default, when SQL statements are submitted individually outside an explicit transaction block, PostgreSQL executes each statement in an implicit transaction and automatically commits it upon success or rolls it back upon failure. This behavior is called **autocommit**. An explicit `BEGIN` block lets you group multiple statements into a single transaction. Database drivers and ORMs may manage transaction boundaries differently — check your driver's documentation for its default behavior.

Other database systems use different syntax to start a transaction:

| DBMS                 | Start syntax                                            |
|----------------------|---------------------------------------------------------|
| PostgreSQL           | `BEGIN` or `START TRANSACTION`                          |
| MySQL / MariaDB      | `START TRANSACTION`                                     |
| SQL Server           | `BEGIN TRANSACTION`                                     |
| Oracle               | Implicitly started, or explicitly with `SET TRANSACTION` |

The concepts of `COMMIT`, `ROLLBACK`, and `SAVEPOINT` are the same across all systems, though syntax details differ (for example, SQL Server uses `SAVE TRANSACTION` instead of `SAVEPOINT`).

> **Note:** PostgreSQL also supports transactional DDL for most operations, including `CREATE TABLE` and `DROP TABLE`. Some commands, such as `CREATE DATABASE`, cannot execute inside a transaction block. In MySQL, most DDL statements cause an implicit commit and cannot be rolled back.

## Transaction Example

The following example transfers $200 from one account to another. Both the debit and credit must succeed together:

```sql
BEGIN;

-- Debit the sender
UPDATE accounts SET balance = balance - 200 WHERE id = 1;

-- Credit the receiver
UPDATE accounts SET balance = balance + 200 WHERE id = 2;

-- Log the transfer
INSERT INTO transfers (from_account, to_account, amount, transferred_at)
VALUES (1, 2, 200, CURRENT_TIMESTAMP);

COMMIT;
```

If any statement fails, PostgreSQL automatically aborts the transaction — no further statements in the block will execute. You must then issue `ROLLBACK` to end the aborted transaction and discard all of its changes:

```sql
ROLLBACK;
```

> **Note:** Error behavior varies by database. In PostgreSQL, an unhandled error inside a transaction block puts the transaction into an **aborted state** — subsequent statements are rejected until you end the transaction with `ROLLBACK` or recover using a savepoint. In MySQL/InnoDB, many errors roll back only the failed statement while keeping the transaction open, though certain errors — such as deadlocks — roll back the entire transaction.

> **Note:** This simplified example demonstrates transaction processing. A production banking application must also validate account existence, available balances, affected row counts, and concurrent access.

### Error Handling in PL/pgSQL

**PL/pgSQL** is PostgreSQL's built-in procedural language for writing functions and anonymous code blocks. Inside a PL/pgSQL block, you can use `EXCEPTION` to catch errors and roll back automatically:

```sql
DO $$
BEGIN
    UPDATE accounts SET balance = balance - 200 WHERE id = 1;
    UPDATE accounts SET balance = balance + 200 WHERE id = 2;

    INSERT INTO transfers (from_account, to_account, amount, transferred_at)
    VALUES (1, 2, 200, CURRENT_TIMESTAMP);
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE 'Transfer failed: %', SQLERRM;
        -- The block automatically rolls back on exception
END;
$$;
```

> **Note:** A PL/pgSQL `BEGIN...END` defines a procedural block, not a transaction boundary. When an `EXCEPTION` clause is present, PL/pgSQL internally creates a subtransaction (similar to a savepoint). If an exception is caught, all changes within that block are rolled back, but the surrounding transaction remains open.

> **Note:** `WHEN OTHERS` catches most runtime errors but does not catch `QUERY_CANCELED` or `ASSERT_FAILURE`. In the example above, `RAISE NOTICE` logs the error without propagating it. In production code, you may want to re-raise the exception using `RAISE;` so the caller can handle it appropriately.

## Using Savepoints

A savepoint is a named checkpoint within a transaction. If a problem occurs after the savepoint, you can roll back to that point without undoing the entire transaction.

```sql
SAVEPOINT savepoint_name;
```

To roll back to a savepoint:

```sql
ROLLBACK TO savepoint_name;
```

To remove a savepoint you no longer need:

```sql
RELEASE SAVEPOINT savepoint_name;
```

> **Note:** Rolling back to a savepoint undoes all changes made *after* that savepoint and removes any savepoints created after it, but the named savepoint itself remains active — you can roll back to it again. `RELEASE SAVEPOINT` removes the savepoint without undoing any changes.

### Savepoint Example

The following example inserts a customer and then attempts to insert an order with two items. If any order item fails, only the order-related changes are rolled back — the customer insert is preserved:

```sql
BEGIN;

-- Insert customer
INSERT INTO customers (cust_id, cust_name)
VALUES (1000000010, 'Toys Emporium');

-- Mark a savepoint after the customer insert
SAVEPOINT after_customer;

-- Insert order
INSERT INTO orders (order_num, order_date, cust_id)
VALUES (20100, '2020-12-01', 1000000010);

-- Insert order items
INSERT INTO order_items (order_num, order_item, prod_id, quantity, item_price)
VALUES (20100, 1, 'BR01', 100, 5.49);

INSERT INTO order_items (order_num, order_item, prod_id, quantity, item_price)
VALUES (20100, 2, 'BR03', 100, 10.99);

-- If everything succeeds, commit
COMMIT;
```

The application must choose between two paths:

- **Success** — all inserts succeed → execute `COMMIT`.
- **Failure** — an order-related insert fails → execute `ROLLBACK TO after_customer`, then retry or execute `COMMIT` to save the customer.

```sql
ROLLBACK TO after_customer;

-- The customer insert is preserved; you can retry or commit here
COMMIT;
```

> **Note:** If you issue `COMMIT` while the transaction is in an aborted state (due to an unhandled error), PostgreSQL rolls back the entire transaction — including the customer insert. Always recover using `ROLLBACK TO` before committing.

## ACID Properties

Now that we know what a transaction is and how to use one, we can define the reliability guarantees that the database provides for every transaction. These guarantees are known as the **ACID** properties:

- **Atomicity** — All changes in a transaction are committed as a single unit or discarded entirely. No partially committed state is left behind.

- **Consistency** — A correctly executed transaction moves the database from one valid state to another, preserving applicable integrity constraints and business rules.

  > **Note:** The database enforces declared constraints (primary keys, foreign keys, check constraints) automatically, while the application is responsible for implementing additional business rules correctly.

- **Isolation** — Concurrent transactions are controlled to prevent undesirable interactions. The degree of isolation depends on the configured isolation level (see [Isolation Levels](#isolation-levels) below).

- **Durability** — Once a transaction is successfully committed, its changes survive subsequent system crashes, subject to the database's durability configuration.

<img src="../pics/acid-new.png" alt="ACID properties: Atomicity, Consistency, Isolation, Durability" width="600">

### ACID Applied to the Bank Transfer

Consider the bank transfer example from earlier — transferring $200 from Account A to Account B:

| Property        | How it applies                                                                                     |
|-----------------|----------------------------------------------------------------------------------------------------|
| **Atomicity**   | If debiting Account A succeeds but crediting Account B fails, everything is undone — no money disappears |
| **Consistency** | The total money across both accounts remains the same before and after the transfer                 |
| **Isolation**   | A concurrent query on Account A does not see the debit until the transfer is committed             |
| **Durability**  | Once committed, the transfer survives a power failure or crash                                      |

Without ACID guarantees, partial failures can leave data in an inconsistent state, concurrent transactions can silently overwrite each other, and committed work can be lost after a crash.

## Concurrency Anomalies

When multiple transactions execute concurrently, their reads and writes can interact in ways that produce unexpected results. Each of these undesirable interactions is called a **concurrency anomaly**.

<img src="../pics/anomalies.png" alt="Concurrency anomalies: dirty read, non-repeatable read, phantom read, and serialization anomaly" width="900">

The diagram above shows four common concurrency anomalies. In the descriptions below, **T1** and **T2** represent two concurrent transactions:

- **Dirty read** — T1 reads a value that T2 wrote but never committed. When T2 rolls back, the value T1 used never actually existed in the database.

- **Non-repeatable read** — T1 reads the same row twice within one transaction and gets different values because T2 updated and committed in between. Each individual read returns correct, committed data — the problem is that the data changed *within* T1's transaction. If T1's logic depends on a stable value (for example, computing a fee based on a balance and then applying it), the mid-transaction change can produce an inconsistent result.

- **Phantom read** — T1 runs the same query twice and gets a different set of matching rows because T2 inserted a new row and committed in between. Similar to a non-repeatable read, but the change is in *which rows match* rather than in a single row's values.

- **Serialization anomaly (write skew)** — Two transactions each read the same data, make independent decisions based on it, and both commit. Neither transaction did anything wrong individually, but the combined result violates a business rule that would have been enforced if the transactions ran one at a time.

"Anomaly" does not mean "always a bug." It means a deviation from serializable behavior — a result that could not occur if the transactions ran one after another. For many workloads, some anomalies are acceptable. The next section explains how isolation levels let you control which anomalies are permitted.

## Isolation Levels

The **isolation level** determines which concurrency anomalies (described above) are permitted or prevented. Stronger isolation provides stronger correctness guarantees but may introduce additional overhead, blocking, or transaction retries.

Although the SQL standard defines four isolation levels, PostgreSQL implements three distinct behaviors. `READ UNCOMMITTED` behaves identically to `READ COMMITTED` — dirty reads are never permitted.

| Isolation Level          | Dirty Read | Non-Repeatable Read | Phantom Read | Serialization Anomaly |
|--------------------------|------------|---------------------|--------------|-----------------------|
| **READ UNCOMMITTED**     | Prevented  | Possible            | Possible     | Possible              |
| **READ COMMITTED**       | Prevented  | Possible            | Possible     | Possible              |
| **REPEATABLE READ**      | Prevented  | Prevented           | Prevented    | Possible              |
| **SERIALIZABLE**         | Prevented  | Prevented           | Prevented    | Prevented             |

> **Note:** `READ COMMITTED` is suitable for many workloads. Choose a stricter isolation level only when your application logic requires a consistent snapshot across multiple reads within the same transaction.

> **Note:** `READ COMMITTED` is the PostgreSQL default. MySQL/InnoDB defaults to `REPEATABLE READ`.

> **Note:** PostgreSQL's `REPEATABLE READ` provides stronger guarantees than the SQL standard requires — it also prevents phantom reads through its MVCC snapshot mechanism. `SERIALIZABLE` adds detection of serialization anomalies, aborting transactions that would produce results impossible under any sequential ordering.

### Setting the Isolation Level

In PostgreSQL, set the isolation level before the first data-access statement in a transaction. You can use either `SET TRANSACTION` or specify it directly in `BEGIN`:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;

SELECT balance FROM accounts WHERE id = 1;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;

COMMIT;
```

Or equivalently:

```sql
BEGIN;
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;

SELECT balance FROM accounts WHERE id = 1;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;

COMMIT;
```

> **Note:** To set a default isolation level for an entire session, use `SET default_transaction_isolation = 'serializable';`.

## How Transactions Are Implemented

The ACID properties and isolation levels described above rely on specific database engine mechanisms. The next chapter, [Concurrency & WAL](24_concurrency_and_wal.md), covers these in detail:

| Mechanism                                    | What it provides                                                                                                              |
|----------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| **Write-Ahead Logging (WAL)**                | Supports atomicity and durability by persisting change records before the corresponding modified data pages are written to disk |
| **MVCC (Multi-Version Concurrency Control)** | Supports isolation by maintaining multiple row versions and providing transaction snapshots                                     |
| **Locking**                                  | Coordinates conflicting operations and protects shared database resources                                                      |
| **Crash recovery**                           | Restores a consistent database state following a crash and preserves durable, committed changes                                |

> **Note:** These mechanisms work together rather than independently implementing individual ACID properties.

<img src="../pics/transaction-stack.png" alt="Transaction implementation stack: WAL, MVCC, locking, and crash recovery" width="450">

## Best Practices

- **Keep transactions short** — Long-running transactions hold locks and consume resources, reducing concurrency for other users. In MVCC databases like PostgreSQL, they can also delay cleanup of old row versions (vacuum).
- **Avoid user interaction inside transactions** — Never wait for user input between `BEGIN` and `COMMIT`. Open transactions block other operations and risk timeouts.
- **Use the appropriate isolation level** — `READ COMMITTED` is PostgreSQL's default isolation level and is suitable for many workloads. Choose an isolation level based on application correctness requirements, concurrency patterns, and performance considerations.
- **Handle errors and retry** — PostgreSQL may abort a transaction due to a serialization conflict (`SQLSTATE 40001`) or a deadlock (`SQLSTATE 40P01`). Design your application to catch these errors and retry the entire transaction.
- **Use savepoints for partial recovery** — When a transaction contains independent steps, place savepoints between them so a failure in one step does not force a full rollback.
- **Be aware of non-rollbackable operations** — Some operations, such as advancing a sequence with `nextval()`, are not reversed by a rollback. This is by design to avoid blocking concurrent access to the sequence.
- **Understand durability configuration** — Durability guarantees depend on database configuration. PostgreSQL's default synchronous commit ensures that Write-Ahead Log (WAL) records are persisted before acknowledging a commit. Disabling synchronous commit can improve performance but allows recently acknowledged transactions to be lost after a crash.

---

[← Previous: Triggers](22_triggers.md) | [Next: Concurrency & WAL →](24_concurrency_and_wal.md)
