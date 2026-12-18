# Database Migrations

As applications evolve, the database schema must change with them — new tables are added, columns are renamed, constraints are tightened, and data is restructured. A **database migration** is a controlled, versioned change to a database schema or its data. Migrations make these changes repeatable, reviewable, and trackable, and can support rollback where feasible.

This chapter explains what migrations are, why they matter, the strategies and tools used to manage them, and how to handle more advanced scenarios such as zero-downtime deployments and cross-DBMS data migration.

## Why Migrations Are Needed

The [DDL chapter](08_sql_ddl.md) introduces schema changes using statements like `CREATE TABLE` and `ALTER TABLE`. Running these statements manually works for a single developer on a single machine, but problems arise quickly in real projects:

- **Multiple environments** — development, staging, and production databases must all have the same schema. Manual changes are error-prone and hard to synchronize.
- **Team collaboration** — when several developers modify the schema, changes can conflict or be applied in the wrong order.
- **History and rollback** — without a record of what changed and when, diagnosing problems or reverting a bad change is difficult.
- **Deployment automation** — CI/CD (Continuous Integration / Continuous Deployment) pipelines need a programmatic way to bring a database up to date.

Migrations solve these problems by treating schema changes as **versioned code** — each change is a script that can be applied, tracked, and reversed.

## How Migrations Work

A migration system typically follows this workflow, regardless of the specific tool used:

1. **Write a migration script** — a file containing the SQL (or equivalent ORM — Object-Relational Mapping — code) that describes a schema change.
2. **Apply the migration** — the tool executes the script against the target database and records which migrations have been applied.
3. **Track state** — the tool compares available migration files against its tracking data to determine which migrations still need to run.
4. **Roll back if needed** — if a migration causes problems, the tool can execute a reverse script or the team can apply a corrective forward migration.

```text
Migration files               Tracking table
┌──────────────────┐          ┌───────────────────────┐
│ 001_create_users │ ───✓──▶ │ 001_create_users      │
│ 002_add_email    │ ───✓──▶ │ 002_add_email         │
│ 003_add_index    │ ──(pending)                      │
└──────────────────┘          └───────────────────────┘
```

> **Note:** Migration tools typically maintain a tracking table in the database to record applied migrations or the current schema revision. The exact mechanism varies by tool — Flyway stores a full migration history in `flyway_schema_history`, Liquibase records executed changesets in `DATABASECHANGELOG`, and Alembic tracks the current revision head in `alembic_version`.

## Migration Strategies

### Versioned migrations (imperative)

The most common approach. Each migration describes **how** the schema should change. Migrations may include both forward and reverse scripts:

- **Up (or forward)** — applies the change (e.g., add a column)
- **Down (or rollback)** — reverses the change (e.g., drop the column)

```sql
-- 003_add_email.up.sql
ALTER TABLE employees
ADD COLUMN email VARCHAR(255);

-- 003_add_email.down.sql
ALTER TABLE employees
DROP COLUMN email;
```

Migrations are ordered by version number, timestamp, or dependency so the tool knows the correct execution sequence. Running "migrate up" applies all pending forward scripts; running "migrate down" executes reverse scripts to roll back.

> **Note:** Not all changes are perfectly reversible. Dropping a column destroys its data — the down script can recreate the column but cannot restore the original values. Some teams intentionally use forward-only migrations and rely on corrective migrations or backup restoration instead of down scripts.

### State-based (declarative) migrations

Instead of writing individual change scripts, you declare the **desired end state** of the schema (e.g., as a set of `CREATE TABLE` statements or ORM model definitions). The tool compares the desired state with the current database and generates the necessary `ALTER` statements automatically.

| Aspect          | Versioned (imperative) | State-based (declarative) |
|-----------------|----------------------|--------------------------|
| You define      | Individual changes | The desired schema |
| Execution order | Explicit versions or dependencies | Calculated by the tool |
| Rollback        | Reverse migration or forward fix | Reverse schema comparison or manual recovery |
| Advantages      | Explicit control and reproducible history | Simplified schema management |
| Best suited for | Controlled deployments, complex data transformations | Declarative schema management, automated deployments |

Most teams use **versioned migrations** for production databases because they offer explicit control over the order and content of each change. However, the two approaches can be combined — for example, using a declarative schema definition to auto-generate versioned migration scripts that are then reviewed and committed to source control.

## Migration Tools

### Alembic (Python / SQLAlchemy)

[Alembic](https://alembic.sqlalchemy.org/) is the standard migration tool for Python projects using SQLAlchemy. It can auto-generate migration scripts by comparing your SQLAlchemy models to the current database schema.

```bash
# Initialize Alembic in your project
alembic init alembic

# Auto-generate a migration based on model changes
alembic revision --autogenerate -m "add email column"

# Apply all pending migrations
alembic upgrade head

# Roll back the most recent migration
alembic downgrade -1
```

After initialization, two configuration steps are required before auto-generation works:

1. Set the database connection URL in `alembic.ini` or programmatically in `env.py`.
2. Set `target_metadata` in `alembic/env.py` to point to your SQLAlchemy models:

```python
from myapp.models import Base

target_metadata = Base.metadata
```

A generated migration file contains `upgrade()` and `downgrade()` functions along with revision metadata. Here is a simplified excerpt:

```python
"""add email column"""

from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column('employees', sa.Column('email', sa.String(255)))

def downgrade():
    op.drop_column('employees', 'email')
```

> **Note:** Auto-generated migrations should always be reviewed before applying. Alembic cannot detect all changes (e.g., column renames are detected as a drop + add).

### Flyway (Java / JVM ecosystem)

[Flyway](https://flywaydb.org/) uses SQL or Java-based migration files with a naming convention to determine order:

```text
V1__create_departments.sql
V2__create_employees.sql
V3__add_email_column.sql
```

```bash
# Apply all pending migrations
flyway migrate

# View migration status
flyway info

# Roll back (Flyway Teams / Enterprise edition)
flyway undo
```

Flyway is widely used in Java/Spring projects and supports most major databases.

### Liquibase (cross-platform)

[Liquibase](https://www.liquibase.com/) defines migrations in XML, YAML, JSON, or SQL. Its changelog-based approach supports advanced features like preconditions and contexts:

```yaml
# changelog.yaml
databaseChangeLog:
  - changeSet:
      id: 3
      author: dev
      changes:
        - addColumn:
            tableName: employees
            columns:
              - column:
                  name: email
                  type: VARCHAR(255)
      rollback:
        - dropColumn:
            tableName: employees
            columnName: email
```

```bash
# Apply pending changes
liquibase update

# Roll back the last changeset
liquibase rollback-count --count=1
```

> **Note:** Liquibase can automatically generate rollback operations for many supported change types (e.g., `addColumn`, `createTable`, `renameColumn`). Explicit rollback blocks are required for custom SQL and operations that Liquibase cannot reverse automatically.

### Tool comparison

| Feature          | Alembic | Flyway | Liquibase |
|------------------|---------|--------|-----------|
| Ecosystem        | Python | JVM / general-purpose | Cross-platform |
| Migration format | Python scripts | SQL, Java | XML, YAML, JSON, or SQL |
| Auto-generation  | Yes (SQLAlchemy model comparison) | Enterprise edition (schema comparison) | Yes (schema comparison) |
| Rollback support | Yes (downgrade functions) | Paid editions only | Automatic or explicit rollback |
| Tracking table   | `alembic_version` | `flyway_schema_history` | `DATABASECHANGELOG` |
| Best for         | Python / SQLAlchemy projects | SQL-first and JVM projects | Complex, multi-database environments |

> **Note:** For PostgreSQL-focused projects using Python, Alembic with SQLAlchemy is the most common choice. For teams working primarily in SQL, Flyway offers a simple file-based workflow.

## Writing Good Migrations

Follow these practices to keep migrations reliable:

- **One logical change per migration** — each migration should do one cohesive thing (add a column, create a table, add an index). This makes rollbacks predictable and failures easy to diagnose.
- **Make migrations safely repeatable where appropriate** — guards like `IF NOT EXISTS` and `IF EXISTS` can prevent errors if a migration runs twice, but use them with care (see caveats below).
- **Never edit an applied migration** — once a migration has been applied to any shared environment, treat it as immutable. Create a new migration to fix mistakes.
- **Test migrations on a copy first** — run migrations against a staging database or a local copy with representative data volume before applying to production.
- **Define a recovery strategy** — whether that is a down script, a corrective forward migration, or backup restoration, have a plan before applying to production.

```sql
-- Repeatable: guards against re-execution
ALTER TABLE employees
ADD COLUMN IF NOT EXISTS email VARCHAR(255);
```

> **Caution:** `IF NOT EXISTS` guards against duplicate execution but does not verify that an existing object matches the intended definition. For example, if `email` already exists as an `INTEGER` column, PostgreSQL silently skips the operation rather than correcting the type. Always verify schema state after applying migrations.

```sql
-- Safe index creation (PostgreSQL)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_employees_email
ON employees (email);
```

> **Caution:** `CREATE INDEX CONCURRENTLY` cannot run inside a transaction block. Migration tools that wrap each migration in a transaction (the default for many tools with PostgreSQL) require special configuration to run non-transactional statements. If concurrent index creation fails, it may leave behind an **invalid index** that must be dropped and recreated.

## Transactional Migrations and Recovery

An important distinction that affects how you plan for failures:

- **Transactional DDL** — PostgreSQL supports transactional DDL, meaning most schema changes (creating tables, adding columns, adding constraints) can execute within a transaction. If any statement fails, the entire migration is rolled back automatically, leaving the database unchanged.
- **Non-transactional DDL** — MySQL performs implicit commits for most DDL statements. If a migration fails partway through, some changes may already be committed, requiring manual recovery.

| Database        | Transactional DDL     | Notes |
|-----------------|-----------------------|-------|
| PostgreSQL      | Yes (most operations) | `CREATE INDEX CONCURRENTLY` and some others cannot run in a transaction |
| MySQL / MariaDB | No                    | DDL statements cause implicit commits |
| SQLite          | Yes                   | |
| SQL Server      | Yes                   | |

Understanding this distinction is essential for planning recovery when migrations fail.

### Recovery strategies

Different situations call for different recovery mechanisms:

| Strategy | When to use |
|----------|-------------|
| **Transaction rollback** | A migration fails mid-execution on a database with transactional DDL — the uncommitted changes are automatically undone |
| **Migration downgrade** | A committed migration needs to be reversed — run the down script or rollback changeset |
| **Roll forward** | A problematic migration is best fixed by applying a new corrective migration rather than reverting |
| **Backup restoration** | A migration caused data loss or corruption that cannot be fixed by SQL alone |

> **Note:** Transaction rollback (undoing uncommitted work) and migration downgrade (reversing a committed migration) are different mechanisms. Plan for both.

## Zero-Downtime Migrations

In production systems, schema changes must not interrupt the running application. A poorly planned `ALTER TABLE` on a large table can lock it for minutes or longer, blocking all reads and writes during that time.

### Backward-compatible changes

Make changes that work with both the old and new application code. Backward compatibility and locking behavior are separate concerns — a change can be backward-compatible but still briefly acquire a lock.

| Schema change | Typical compatibility | Notes |
|--------------|----------------------|-------|
| Add a nullable column | Generally backward-compatible | May briefly require an exclusive lock |
| Add a new table | Generally backward-compatible | No impact on existing tables |
| Create an index concurrently | Compatible with ongoing reads and writes | PostgreSQL-specific; cannot run in a transaction |
| Increase a VARCHAR length | Usually backward-compatible | |
| Drop a column still in use | **Breaking** | Application code will fail |
| Rename a column | **Breaking** | Application code referencing the old name will fail |
| Change a column's data type | **Depends on the conversion** | May require a table rewrite |
| Add a NOT NULL constraint | **Depends on existing data** | Fails if NULL values exist; requires a table scan for validation |

> **Note:** Locking behavior, table rewrites, and validation requirements depend on the database engine and the specific operation. Always consult the documentation for your database version before applying schema changes to production.

### Expand-and-contract pattern

A multi-step approach for changes that are not directly backward-compatible. The key principle is that each step is independently safe — the application works correctly before and after each deployment.

1. **Expand** — add the new structure alongside the old one (e.g., add a new column `email_new` without removing `email`).
2. **Synchronize and backfill** — deploy application code that writes to both columns (dual writes), and backfill existing rows in batches.
3. **Transition** — once all rows are backfilled and validated, switch reads to the new column.
4. **Contract** — once the old column has no remaining dependencies, remove it in a later migration.

```sql
-- Step 1 (Expand): Add the new column alongside the old one
ALTER TABLE employees ADD COLUMN email_new VARCHAR(320);
```

Deploy application code that writes to both `email` and `email_new` (dual writes), or create a database trigger to synchronize them. Then backfill existing data in batches:

```sql
-- Step 2 (Backfill): Process rows in batches to avoid long locks
-- Repeat until no rows remain with email_new IS NULL
UPDATE employees
SET email_new = email
WHERE id IN (
    SELECT id FROM employees
    WHERE email_new IS NULL AND email IS NOT NULL
    ORDER BY id
    LIMIT 1000
);
```

After backfill is complete and validated:

```sql
-- Step 3 (Transition): Switch application reads to email_new
-- Verify no code references the old column

-- Step 4 (Contract): Remove the old column in a separate, later migration
ALTER TABLE employees DROP COLUMN email;
```

> **Note:** Do not rename `email_new` back to `email` in the contract step — this would break application code that was just deployed to use `email_new`. If the final column name matters, plan the naming from the start or perform another expand-and-contract cycle.

### Online DDL tools

For databases that lock tables during schema changes, tools like [gh-ost](https://github.com/github/gh-ost) (MySQL) or [pg-osc](https://github.com/shayonj/pg-osc) (PostgreSQL) minimize downtime by performing changes through a shadow table approach:

1. Create a shadow copy of the table with the new schema.
2. Copy existing data to the shadow table in batches.
3. Capture changes made to the original table during the copy (gh-ost uses binlog replication; pg-osc uses triggers).
4. Perform a controlled table swap once the copy is complete.

Normal reads and writes continue during most of the migration, but short locking periods are still required during setup and the final table swap.

### Blue-green deployments

Maintain two database environments: **blue** (currently serving production traffic) and **green** (idle, receiving replicated data). Apply migrations to the green database, run validation checks, then switch application traffic from blue to green.

Rolling back to blue after cutover requires careful handling — any writes that occurred in the green environment after the switch are not automatically present in blue. Reverse replication, data reconciliation, or another recovery mechanism may be necessary to prevent data loss. Plan the rollback strategy before performing the cutover.

## Cross-DBMS Data Migration

Cross-DBMS migration involves moving data **from one database system to another** (e.g., MySQL to PostgreSQL). This is different from the schema migrations discussed above, which evolve a schema within the same database system.

### Key challenges

| Challenge | Description |
|-----------|-------------|
| **Data type differences** | Types may not map directly — see [SQL Data Types](07_sql_data_types.md) for a cross-system comparison |
| **SQL dialect differences** | Auto-increment syntax, function names, quoting rules, and default behaviors vary |
| **Stored procedures and triggers** | Procedural code must often be rewritten (e.g., PL/SQL to PL/pgSQL) |
| **Character encoding** | Source and target databases may use different encodings or collations |
| **Sequences and identities** | Auto-generated values must be re-established to avoid conflicts with migrated data |

### Migration approaches

1. **Export and import** — dump data from the source using tools like `mysqldump` or `pg_dump`, transform it, and load it into the target. These tools produce database-specific output, so the dump generally requires conversion before loading into a different system.

2. **ETL (Extract, Transform, Load) tools** — tools like [pgLoader](https://pgloader.io/) automate the conversion between database systems. pgLoader can migrate a MySQL database to PostgreSQL in a single command:

    ```bash
    pgloader mysql://user:pass@source/mydb postgresql://user:pass@target/mydb
    ```

3. **Application-level migration** — read data through the application layer (e.g., via an ORM) and write it to the new database. Slower, but the ORM handles most type mapping. Note that an ORM does not automatically resolve every semantic incompatibility between systems.

4. **Managed services** — cloud providers offer migration services (e.g., AWS DMS, Google Database Migration Service) that handle replication and cutover.

### General workflow

| Step | Action | Description |
|------|--------|-------------|
| 1 | **Assess** | Identify schema, data type, and feature incompatibilities between source and target |
| 2 | **Convert** | Translate DDL and database-specific objects to the target dialect |
| 3 | **Initial load** | Transfer existing data to the target system |
| 4 | **Synchronize** | Replicate ongoing changes using change data capture (CDC), if near-zero downtime is required |
| 5 | **Validate** | Compare row counts, checksums, and spot-check data for correctness |
| 6 | **Cut over** | Switch application traffic to the new database |
| 7 | **Monitor** | Observe the target system and retain the source as a recovery path |
| 8 | **Decommission** | Retire the source database after a sufficient validation period |

> **Note:** For migrations that require minimal downtime, **change data capture (CDC)** — continuously replicating changes from the source to the target during the migration — is essential. Without it, writes that occur between the initial data load and cutover would be lost.

---

[← Previous: DuckDB](37_duckdb.md) | [Next: Normalization →](appendix_a_normalization.md)
