# Concurrency and WAL

The previous chapter introduced [transactions, ACID properties, and isolation levels](23_transactions.md) — the guarantees a database provides and how to use them. This chapter looks at the mechanisms underneath: **MVCC** for concurrency control, **locking** for conflict coordination, and **WAL** for durability and crash recovery.

## Client-Server Databases

Databases such as PostgreSQL, MySQL, Oracle, and SQL Server use a [**client-server** architecture](01_database.md#rdbms-architecture) — a separate server process that handles connections from multiple clients. They are designed for high concurrency and rely on the three mechanisms described below.

### MVCC (Multi-Version Concurrency Control)

When multiple transactions try to read and write the same data at the same time, the database must decide how to handle the conflict. With traditional lock-based concurrency control, conflicting reads and writes may need to wait for one another:

- **Block the reader** until the writer commits — readers pile up waiting, even though they are not modifying anything.
- **Block the writer** until the reader finishes — writes are delayed, reducing throughput.

Most client-server databases solve this problem with **MVCC**. The core idea is simple: when data is modified, the database keeps older versions of the data instead of immediately discarding them. A query that started before the modification can still read the previous version, while the modification proceeds. Readers and writers work with different versions of the same data, so they generally do not block each other.

Here is how that plays out in practice:

- **Readers and writers generally do not block each other.** Readers access an appropriate older version of the data while writers modify it, so ordinary reads can proceed alongside concurrent modifications.

- **Multiple writers** can modify different rows concurrently, as long as their operations do not conflict.

- When transactions do conflict — for example, two writers updating the same row, or a locking read like `SELECT ... FOR UPDATE` — one transaction may need to wait, fail, or retry.

- **Old row versions are cleaned up** in the background when they are no longer needed (e.g., `VACUUM` in PostgreSQL, purge operations in MySQL/InnoDB).

#### Snapshots and Isolation Levels

The "version" of the data that a query sees is called a **snapshot**. In MVCC-based databases such as PostgreSQL and MySQL/InnoDB, snapshot behavior for ordinary reads depends on the [isolation level](23_transactions.md#isolation-levels):

| Isolation level  | Snapshot behavior                                                                             |
| ---------------- | --------------------------------------------------------------------------------------------- |
| Read Committed   | A fresh snapshot for each ordinary read statement                                              |
| Repeatable Read  | A consistent snapshot shared by ordinary reads throughout the transaction                       |
| Serializable     | Additional guarantees that successfully committed transactions produce results equivalent to a serial execution |

A transaction always sees its own uncommitted changes, regardless of the snapshot. The following explain what each snapshot behavior means in practice and how it connects to the [concurrency anomalies](23_transactions.md#concurrency-anomalies) covered in the previous chapter.

**Read Committed** (default for PostgreSQL and Oracle) — Every `SELECT` takes a **fresh snapshot** of committed data at the moment it executes. If another transaction commits a change between two of your `SELECT` statements, the second `SELECT` will see the new data. This prevents **dirty reads** (you never see uncommitted changes from other transactions), but allows **non-repeatable reads** and **phantom reads** because the data can change between statements within the same transaction.

<img src="../pics/snapshot-read-commited.png" alt="segment" width="450">

**Repeatable Read** (default for MySQL/InnoDB) — The snapshot is taken **once** — at the start of the first read — and reused for every subsequent read in the transaction. No matter what other transactions commit in the meantime, all your `SELECT` statements see the same consistent data. This prevents **dirty reads**, **non-repeatable reads**, and (in PostgreSQL) **phantom reads**. However, **serialization anomalies** are still possible.

<img src="../pics/snapshot-repeatable-read.png" alt="segment" width="450">

**Serializable** — Provides the same consistent snapshot as Repeatable Read, plus **additional monitoring** to detect patterns that would cause serialization anomalies. If the database detects that a set of concurrent transactions could not have produced the same result by running one after another, it aborts one of them. The application should catch this error and retry the transaction. This level prevents **all concurrency anomalies** but may require more retries under heavy concurrency.

#### Concurrency Mechanisms by Database

Not every database uses MVCC the same way. The table below summarizes the differences:

| Database       | Concurrency mechanism                 | Default isolation level |
| -------------- | ------------------------------------- | ----------------------- |
| Oracle         | MVCC + locking                        | Read Committed          |
| SQL Server     | Locking + configurable row versioning | Read Committed          |
| MySQL (InnoDB) | MVCC + locking                        | Repeatable Read         |
| PostgreSQL     | MVCC + locking                        | Read Committed          |

> **Note:** SQL Server's traditional default uses locking rather than MVCC-style row versioning. Row versioning can be enabled by turning on `READ_COMMITTED_SNAPSHOT` or using `SNAPSHOT` isolation.

### Locking

MVCC allows readers and writers to operate concurrently, but it does not resolve every conflict. When two transactions try to modify the same row, or when an application needs to guarantee that a row does not change before it finishes working with it, the database uses **locks**.

#### Row-Level and Table-Level Locks

Most client-server databases acquire locks at two granularities:

- **Row-level locks** — Acquired automatically when a transaction updates or deletes a row. Row-level locks protect individual rows against conflicting operations, generally allowing other transactions to modify different rows in the same table. Databases may also acquire additional locks (such as index-record or gap locks in MySQL/InnoDB) depending on the operation and isolation level.

- **Table-level locks** — Protect the table as a whole. Some DDL operations (such as `ALTER TABLE`) acquire table-level locks automatically. You can also request one explicitly with `LOCK TABLE`, though this is rarely needed in normal application code. The effect of a table-level lock depends on its mode — not all table-level locks block every operation on the table.

Row-level locking is what allows multiple writers to work on the same table concurrently — each transaction locks only the rows it touches.

#### Explicit Locking with `SELECT ... FOR UPDATE`

A regular `SELECT` in PostgreSQL reads from a snapshot without acquiring row-level locks that prevent concurrent updates or deletes. When you need to read a row *and* prevent other transactions from modifying it until you are done, use `SELECT ... FOR UPDATE`:

```sql
BEGIN;

-- Lock the row so no other transaction can update it
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;

-- Safe to use the value — no one else can change it until we commit
UPDATE accounts SET balance = balance - 100 WHERE id = 1;

COMMIT;
```

The lock is held until the transaction ends (`COMMIT` or `ROLLBACK`). Other transactions that try to update the same row — or select it with `FOR UPDATE` — will wait until the lock is released.

> **Note:** PostgreSQL also offers `FOR NO KEY UPDATE`, `FOR SHARE`, and `FOR KEY SHARE` for finer-grained control. `FOR SHARE` allows other readers with `FOR SHARE` but blocks writers — useful when you need to ensure a referenced row exists without preventing other read-only checks.

#### Deadlocks

A **deadlock** occurs when two or more transactions each hold a lock that the other needs, so none of them can proceed:

1. Transaction A locks row 1 and then tries to lock row 2.
2. Transaction B locks row 2 and then tries to lock row 1.
3. Both transactions wait for each other indefinitely.

The database detects this cycle automatically and aborts one of the transactions (the **victim**) with an error (`SQLSTATE 40P01` in PostgreSQL). The other transaction can then proceed. The aborted transaction should be retried by the application.

> **Note:** Deadlocks are not bugs in the database — they are a natural consequence of concurrent locking. You can reduce their frequency by having all transactions acquire locks in a consistent order (for example, always lock the lower account ID first).

### Write-Ahead Logging (WAL)

**Write-Ahead Logging (WAL)** is a technique used by many database engines to ensure transaction durability and crash recovery. The fundamental principle is: log records describing a change must be written to persistent storage *before* the corresponding modified data pages are written to persistent storage.

> **Note:** WAL supports atomicity and durability as part of the database's transaction recovery mechanism. WAL alone does not implement all ACID properties.

<img src="../pics/write-ahead-logging.png" alt="Write-ahead logging: flush WAL before data pages" width="500">

In PostgreSQL and MySQL/InnoDB, WAL works like this (PostgreSQL calls it *WAL*; MySQL/InnoDB calls it the *redo log*):

1. When a transaction modifies data, the changes are applied to cached data pages in memory, and corresponding **log records** are generated in an in-memory log buffer. These log records are subsequently written to the log files.

2. At **commit** (with synchronous durability enabled), the log records must be flushed to persistent storage. The actual data pages do not need to be flushed at commit time — they can be written later, as long as the WAL ordering rule is respected.

3. The modified data pages are written to their actual files by a background process (the checkpointer in PostgreSQL, page cleaner threads in MySQL). This can happen before or after commit, provided the log records are already durable.

4. If the database crashes, it **replays the log** from the last checkpoint to restore changes that were not yet persisted in the data files. This is called **crash recovery**.

5. After replay, the transaction recovery mechanism ensures that incomplete transactions do not become visible as committed data. The implementation differs between engines:
   - **PostgreSQL** — Uses WAL replay and MVCC visibility rules. Uncommitted changes are made invisible through transaction visibility checks and later cleaned up (PostgreSQL does not use a traditional undo log).
   - **MySQL/InnoDB** — Uses redo logs to recover persisted changes and undo logs to roll back incomplete transactions.

WAL provides two key benefits:

- **Durability** — committed data survives crashes, even if the data files are not yet up to date.
- **Performance** — committing a transaction requires only a sequential write to the log, avoiding the need to synchronize multiple scattered data pages at every commit.

> **Note:** Durability depends on configuration. Databases allow trading immediate durability for performance. For example, PostgreSQL's `synchronous_commit` and MySQL's `innodb_flush_log_at_trx_commit` control whether the log is truly flushed to disk at each commit. Relaxing these settings can mean recently committed transactions are lost after an OS crash or power failure, though database consistency is preserved.

## SQLite

SQLite uses an [**embedded** architecture](01_database.md#embedded-architecture) — a library linked directly into the application rather than a separate server process. Its concurrency model and journaling options differ significantly from client-server databases.

### Concurrency

Client-server databases like PostgreSQL use MVCC to let many readers and writers work at the same time. SQLite is much simpler — it stores the entire database in a single file and allows only **one writer at a time**. If a second connection tries to write while a write transaction is already active, it either waits briefly or receives an `SQLITE_BUSY` ("database is locked") error. Multiple connections can **read** concurrently without any issue.

How well readers and the single writer coexist depends on the **journal mode**:

- **Rollback journal mode** (the default) — While the writer is preparing changes in memory, readers can still read. However, when the writer is ready to save changes to the database file, it needs **exclusive access** to the file. During that brief phase, readers are blocked.

- **WAL mode** (described [below](#wal-mode)) — Readers and the writer can generally operate at the same time without blocking each other, because changes are written to a separate log file instead of directly to the main database file.

<img src="../pics/sqlite-concurrency.png" alt="SQLite concurrency: rollback journal mode vs WAL mode" width="550">

### WAL Mode

WAL mode is enabled with a single command:

```sql
PRAGMA journal_mode=WAL;
```

To understand WAL mode, it helps to first see how the default **rollback journal** mode handles writes and crashes:

1. Before overwriting a database page, SQLite copies the **original page** to a separate journal file.
2. The modified page is then written to the main database file.
3. If a crash occurs mid-write, SQLite uses the journal to **restore the original pages**, undoing the incomplete change.

The downside is that the writer must modify the main database file directly, which requires exclusive access and blocks readers during that phase (as described in the [Concurrency](#concurrency) section above).

**WAL mode reverses the approach** — instead of protecting old data before overwriting it, the writer leaves the main database file untouched and appends changes to a separate log:

1. Modified pages are **appended to a `-wal` file** rather than written to the main database file.
2. When a reader starts a transaction, it records how far the WAL has progressed (called the **"end mark"**). The reader will only see changes up to that point — anything appended after is invisible to it.
3. For each page it needs, the reader checks the WAL first (up to its end mark). If the page is not in the WAL, it reads from the main database file. SQLite uses a **shared-memory index** (`-shm` file) to make these lookups fast.
4. A background **checkpoint** operation periodically transfers committed changes from the WAL back into the main database file, keeping the WAL from growing indefinitely.

Because the writer only appends to the WAL file and never touches the main database file during a transaction, readers can continue reading the main file (and earlier WAL entries) without being blocked. This is why WAL mode improves read-write concurrency compared to rollback journal mode.

<img src="../pics/sqlite-WAL.png" alt="SQLite WAL: writer, readers, and checkpoint flow" width="550">

If the database crashes, SQLite replays the WAL to recover committed changes — similar in principle to how PostgreSQL and MySQL use their write-ahead logs for crash recovery.

> **Note:** Long-running read transactions prevent their end mark from advancing, which stops the checkpoint from reclaiming that portion of the WAL. This can cause the WAL file to grow large. Keep read transactions short to avoid this.

> **Note:** Durability in WAL mode depends on the `PRAGMA synchronous` setting:
> - `FULL` — the WAL is flushed to disk at each commit (safest).
> - `NORMAL` — recently committed transactions may be lost after an OS crash or power failure, but the database remains consistent.

> **Note:** WAL mode requires all processes accessing the database to be on the **same machine**. It does not work over network file systems because the shared-memory index (`-shm` file) requires local shared memory.

> **Note:** In PostgreSQL and MySQL/InnoDB, WAL is used primarily for durability and crash recovery — normal reads use data pages from the buffer cache, not the log. In SQLite's WAL mode, the WAL also participates directly in everyday read operations: readers check the WAL file for the latest visible version of each page before falling back to the main database file.

## Summary Comparison

| Feature                        | PostgreSQL / MySQL (InnoDB)                 | SQLite (rollback journal)       | SQLite (WAL)                     |
| ------------------------------ | ------------------------------------------- | ------------------------------- | -------------------------------- |
| Concurrent readers             | Yes                                         | Yes                             | Yes                              |
| Concurrent writers             | Yes, for nonconflicting operations          | No                              | No                               |
| Concurrent reading and writing | Generally supported                         | Limited                         | Generally supported              |
| Concurrency mechanism          | MVCC and locks                              | File-level locking              | Snapshot isolation and locks     |
| Journal information            | Redo records                                | Original page contents          | Modified page contents           |
| Crash recovery                 | Log replay and transaction recovery         | Rollback incomplete changes     | Recovery using WAL               |
| Checkpointing                  | Yes                                         | Not applicable in the WAL sense | Yes                              |

---

[← Previous: Transaction Processing](23_transactions.md) | [Next: Using Cursors →](25_cursors.md)
