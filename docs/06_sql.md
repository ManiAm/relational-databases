# SQL (Structured Query Language)

**SQL** (pronounced as the letters S-Q-L or as *sequel*) is the standard language for creating, querying, and managing relational databases. It is a domain-specific language designed to provide a simple, declarative way to read and write data stored in tables.

SQL is not proprietary to any single vendor. Almost every major RDBMS — MySQL, PostgreSQL, SQL Server, Oracle, and others — supports SQL, so the language is broadly transferable. While each system adds its own [dialects and extensions](#sql-dialects-and-vendor-specific-extensions), the core language is defined by an international standard published as ISO/IEC 9075 and adopted by ANSI.

## SQL Standards

The SQL standard has been revised multiple times since its original publication:

| SQL Standard        | Year      | Major Additions                                                                                                      |
|---------------------|-----------|----------------------------------------------------------------------------------------------------------------------|
| **SQL-86 (SQL-87)** | 1986/1987 | First ANSI and ISO standards covering basic queries, data manipulation, and table definitions                        |
| **SQL-89**          | 1989      | Enhanced integrity constraints, including primary keys, foreign keys, and check constraints                          |
| **SQL-92**          | 1992      | Explicit join syntax, outer joins, additional data types, schema modification, and expanded query capabilities        |
| **SQL:1999**        | 1999      | Recursive queries, triggers, object-relational features, and incorporated SQL/PSM (originally standardized in 1996)  |
| **SQL:2003**        | 2003      | Incorporated and expanded OLAP and window function capabilities (previously in SQL:1999 amendments), XML support, identity columns, sequences, and **MERGE** |
| **SQL:2006**        | 2006      | Enhanced SQL/XML integration, including XQuery support                                                                |
| **SQL:2008**        | 2008      | `TRUNCATE TABLE`, standardized row limiting, and improvements to sorting                                             |
| **SQL:2011**        | 2011      | **Temporal data** management and enhanced analytical capabilities                                                    |
| **SQL:2016**        | 2016      | SQL/JSON functions, **row pattern recognition**, **polymorphic table functions**, and additional analytical functions |
| **SQL/MDA**         | 2019      | Introduced as a new part of the SQL standard for multidimensional arrays; updated in SQL:2023 (ISO/IEC 9075-15:2023) |
| **SQL:2023**        | 2023      | **Property graph queries** (SQL/PGQ), standardized JSON data type, and enhanced JSON capabilities                    |

SQL:2023 is the latest major revision of the SQL standard.

> **Note:** No major database system implements every feature of the SQL standard. Supported features, syntax, data types, built-in functions, and behavior vary between database systems and versions. For example, SQLite does not support stored procedures or the `GRANT` and `REVOKE` statements, while MySQL does not support `FULL OUTER JOIN` directly. Always consult the documentation of the target DBMS.

## SQL Dialects and Vendor-Specific Extensions

Although SQL is standardized, each database system extends the language in two main ways:

- **SQL dialects** — vendor-specific variations of the SQL language itself, including custom syntax, functions, and data types.

- **Procedural extensions** — language features that extend SQL with programming constructs such as variables, loops, conditionals, and exception handling for writing stored procedures, functions, and triggers. The SQL standard defines procedural capabilities through SQL/PSM (Persistent Stored Modules), but database vendors provide their own implementations and extensions.

Some systems blur the line between these two categories. T-SQL, for instance, is both a SQL dialect and a procedural language. Oracle and PostgreSQL keep their procedural extensions as separate languages that embed SQL statements.

**SQL Dialects**

| Dialect                  | Database System | Description                                                                           |
|--------------------------|-----------------|----------------------------------------------------------------------------------------|
| **T-SQL**                | SQL Server      | Microsoft's SQL dialect with procedural features, error handling, and system functions  |
| **MySQL SQL dialect**    | MySQL           | Custom syntax, functions, and storage-engine-specific behavior                         |
| **SQLite SQL dialect**   | SQLite          | Lightweight SQL variant with flexible typing and a minimal function set                |
| **MariaDB SQL dialect**  | MariaDB         | MySQL-compatible dialect with additional features such as sequences and temporal tables |
| **GoogleSQL**            | Google BigQuery | SQL dialect with advanced analytics, nested data, and machine learning capabilities    |
| **PostgreSQL SQL dialect**| PostgreSQL      | SQL dialect with advanced data types, operators, functions, and query capabilities      |
| **Snowflake SQL**        | Snowflake       | SQL dialect with analytical functions and user-defined functions in multiple languages  |

**Procedural Extensions**

| Extension    | Database System | Description                                                                        |
|--------------|-----------------|------------------------------------------------------------------------------------|
| **PL/SQL**   | Oracle          | Procedural language for procedures, functions, triggers, and packages              |
| **PL/pgSQL** | PostgreSQL      | Procedural language for functions, procedures, and triggers                        |
| **SQL PL**   | IBM Db2         | Procedural language for stored procedures, functions, and triggers                 |

These dialects and extensions improve flexibility and capability but can also lead to vendor lock-in, making migration between databases more complex.


## SQL Terminology

### Statement

A complete SQL instruction submitted to the database for execution.

Example — this statement removes all rows from the `employees` table where the `department` column equals `'HR'`:

```sql
DELETE FROM employees
WHERE department = 'HR';
```

SQL statements are terminated with a semicolon (`;`), which also separates one statement from the next when multiple are executed together. Most database clients also accept a single statement without a trailing semicolon, but including it is recommended as a consistent practice.

### Query

A statement that retrieves data from the database, typically using `SELECT`.

Example:

```sql
SELECT name, salary
FROM employees
WHERE salary > 50000;
```

> **Note:** Informally, the term *query* is also used to refer to any SQL statement, not just `SELECT`.

### Command

The keyword (or keyword combination) at the beginning of a SQL statement that names the operation to perform. For example, `SELECT` is the command in a query, and `DELETE` is the command in a deletion statement. In practice, the terms *command* and *statement* are often used interchangeably. See [SQL Commands](#sql-commands) for how commands are grouped by purpose.

Examples: `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE TABLE`

### Clause

A **clause** is a distinct part of a SQL statement that performs a specific role. Each clause is introduced by one or more keywords, such as `FROM`, `WHERE`, `GROUP BY`, or `ORDER BY`, and may contain expressions, predicates, and other SQL constructs. The table below lists the most common clauses.

| Clause                                              | Used With                    | Description                                                               |
|-----------------------------------------------------|------------------------------|---------------------------------------------------------------------------|
| `SELECT`                                            | `SELECT`                     | Specifies the columns and expressions to return                           |
| `FROM`                                              | `SELECT`                     | Specifies the source tables, views, subqueries, or other table expressions |
| `FETCH FIRST` (standard) / `LIMIT` / `TOP`          | `SELECT`                     | Restricts the number of rows returned                                     |
| `ORDER BY`                                          | `SELECT`                     | Sorts results in ascending (`ASC`) or descending (`DESC`) order           |
| `WHERE`                                             | `SELECT`, `UPDATE`, `DELETE` | Filters rows based on a condition                                         |
| `GROUP BY`                                          | `SELECT`                     | Groups rows that have the same values in specified columns                |
| `HAVING`                                            | `SELECT`                     | Filters groups based on a condition                                       |
| `JOIN`                                              | `FROM`                       | Combines rows from two table expressions                                  |
| `ON`                                                | `JOIN`                       | Defines the condition for joining tables                                  |

> **Note:** `JOIN` and `ON` are commonly called clauses, although they form part of a joined table expression within the `FROM` clause.

> **Note:** `FETCH FIRST n ROWS ONLY` is the standard SQL row-limiting syntax, introduced in SQL:2008. PostgreSQL and Oracle (12c+) support it directly; MySQL and SQLite use `LIMIT`; MariaDB supports both `LIMIT` and the standard `OFFSET ... FETCH` syntax (since 10.6); SQL Server uses `TOP` or `OFFSET ... FETCH NEXT` (SQL Server's `OFFSET ... FETCH` syntax requires an `ORDER BY` clause).

### Expression

Any combination of values, columns, operators, and functions that the database evaluates to produce a single result. An expression can be as simple as a column name or a literal value, or it can combine multiple tokens — for example, `salary * 1.10` is one expression composed of three tokens.

Examples: `salary * 1.10`, `first_name || ' ' || last_name`, `COALESCE(phone, 'N/A')`

### Predicate

A condition that evaluates to **true**, **false**, or **unknown** (unknown occurs when a value involved in the comparison is NULL). Predicates appear in clauses such as `WHERE`, `HAVING`, `JOIN ... ON`, `CHECK` constraints, and `CASE` expressions to filter rows or groups.

Examples:

```sql
SELECT *
FROM employees
WHERE salary > 50000;
```

```sql
SELECT *
FROM employees
WHERE department IN ('IT', 'HR');
```

```sql
SELECT *
FROM employees
WHERE name IS NOT NULL;
```

## SQL Tokens

A **token** is the smallest meaningful unit in a SQL statement. When the database processes a statement, it first breaks the text into tokens before interpreting its meaning. The five types of tokens are identifiers, literals, keywords, operators, and punctuation.

### Identifier

A name that identifies a database object such as a table, column, index, or view.

Examples: `employees`, `salary`, `department_id`

### Literal

A fixed value written directly in a SQL statement. SQL defines several kinds of literals:

- **String literals** are enclosed in **single quotes**: `'HR'`, `'Hello World'`
- **Numeric literals** are written without quotes: `50000`, `3.49`
- **Date/time literals** use a type keyword followed by a string: `DATE '2024-01-15'`
- **Boolean literals**: `TRUE`, `FALSE`

To include a single quote inside a string literal, write it twice:

```sql
SELECT 'it''s a test';   -- result: it's a test
```

> **Note:** Double quotes (`"..."`) are used for identifiers (table and column names), not for string values. See [Quoted identifiers](#naming-and-capitalization-conventions) for details.

### Keyword

A word that has a predefined meaning in SQL. Keywords may be **reserved** (cannot be used as unquoted identifiers) or **non-reserved** (allowed as identifiers in some contexts). The classification may vary between SQL dialects.

Keywords are highlighted in the example below:

<img src="../pics/keywords.png" alt="SQL keywords" width="400">

SQL keywords are **not case sensitive** — `SELECT`, `select`, and `Select` are all equivalent. See [Naming and Capitalization Conventions](#naming-and-capitalization-conventions) below for common formatting practices.

### Operator

A symbol or keyword that performs an operation on one or more operands.

Examples: `AND`, `OR`, `NOT`, `LIKE`, `BETWEEN`, `IN`, `EXISTS`, `IS NULL`, `+`, `-`, `*`, `/`, `=`, `>`, `<`

> **Note:** Some of these — such as `BETWEEN`, `IN`, `LIKE`, and `IS NULL` — are formally called **predicates** in the SQL standard because they evaluate to true, false, or unknown. They are commonly grouped with operators in introductory materials. See [Predicate](#predicate) above.

### Punctuation and Special Symbols

Characters used to separate, delimit, or structure parts of a SQL statement.

Examples: `,` (comma), `;` (semicolon), `(` and `)` (parentheses), and `.` (qualification separator).

Some symbols have different meanings depending on their context. For example, `*` is a multiplication operator in `salary * 2`, but represents all columns in `SELECT *`.


## SQL Formatting

### White Space

Extra white space between SQL tokens is generally insignificant, provided that tokens remain properly separated. A statement can be written on a single line or broken across multiple lines:

```sql
SELECT prod_name FROM products;
```

```sql
SELECT prod_name
FROM products;
```

```sql
SELECT
    prod_name
FROM
    products;
```

Placing each major clause on its own line is a common convention that improves readability, especially for longer statements.

> **Note:** White space inside string literals and quoted identifiers *is* significant. For example, `'Hello World'` and `'Hello  World'` are different values.

### Comments

SQL supports two comment styles:

- **Single-line comments** begin with `--` and continue to the end of the line:

    ```sql
    SELECT name, salary  -- return employee names and salaries
    FROM employees;
    ```

- **Multi-line comments** are enclosed between `/*` and `*/` and can span multiple lines:

    ```sql
    /* Retrieve all active employees
    hired in the last 12 months */
    SELECT *
    FROM employees
    WHERE status = 'active';
    ```

Comments are removed during parsing and have no effect on statement execution. They are useful for documenting queries, adding context for future readers, and temporarily disabling parts of a statement during testing:

```sql
/* This block is commented out:
SELECT prod_name, vend_id
FROM products; */

SELECT cust_name, /*cust_city,*/ cust_country
FROM customers;
```

> **Note:** Nested multi-line comments (`/* ... /* ... */ ... */`) are supported by some database systems (such as PostgreSQL) but are not part of the SQL standard. Avoid nesting for portability.

> **Note:** Some systems (MySQL, MariaDB) also support `#` as a single-line comment marker, but this is not part of the SQL standard. For portability, use `--` followed by a space. MySQL and MariaDB require that space (or another whitespace character) after `--`.

### Naming and Capitalization Conventions

SQL does not enforce a single naming style, but consistent conventions improve readability and reduce errors:

- **Keywords in uppercase** — write SQL keywords (`SELECT`, `FROM`, `WHERE`) in uppercase to visually distinguish them from identifiers. This is a widely adopted convention, not a language requirement.

- **Identifiers in lowercase snake_case** — use all-lowercase letters with underscores between words for table and column names (for example, `first_name`, `order_item`, `customer_address`).

- **Avoid reserved words as identifiers** — naming a column `select` or `order` requires quoting in every reference and is a common source of errors.

- **Quoted identifiers** — enclosing an identifier in double quotes (`"MyTable"`) preserves its exact spelling, including case and special characters. MySQL uses backticks (`` `MyTable` ``) and SQL Server uses square brackets (`[MyTable]`) as alternatives. Quoted identifiers may require quoting in every subsequent reference, so unquoted lowercase names are generally preferred.

```sql
-- Preferred: unquoted lowercase snake_case
SELECT first_name, hire_date
FROM employee_records;

-- Avoid: quoted mixed-case names
SELECT "FirstName", "HireDate"
FROM "EmployeeRecords";
```

> **Note:** While SQL *keywords* are case-insensitive, the case sensitivity of *identifiers* and *data values* depends on the DBMS and its configuration. PostgreSQL folds unquoted identifiers to lowercase, so `FirstName` and `firstname` refer to the same column unless quoted. In MySQL, database and table name case sensitivity depends on the platform and the `lower_case_table_names` setting, while column names are case-insensitive. String comparisons may also depend on the applicable collation. Always consult the target DBMS documentation.

## SQL Example

The following query illustrates the terminology above:

```sql
SELECT DISTINCT name, age, department
FROM employees
WHERE age BETWEEN 25 AND 40
  AND department IN ('IT', 'HR')
ORDER BY age DESC, name, department
FETCH FIRST 5 ROWS ONLY;
```

<img src="../pics/SQL-terminology.png" alt="SQL query with labeled terminology: command, clauses, operators, and keywords" width="600">

This query uses several SQL concepts:

- **Command:** `SELECT` — retrieves data from the database

- **Query modifier:** `DISTINCT` — eliminates duplicate rows from the result based on all selected columns

- **Clauses:**
    - `SELECT DISTINCT name, age, department` — specifies the columns to return (with `DISTINCT` as described above)
    - `FROM employees` — specifies the source table
    - `WHERE` — filters rows based on conditions
    - `ORDER BY age DESC, name, department` — sorts results in descending order by age, then alphabetically by name and department to ensure a consistent row order
    - `FETCH FIRST 5 ROWS ONLY` — returns at most 5 rows

- **Predicates:**
    - `age BETWEEN 25 AND 40` — checks whether age falls within an inclusive range
    - `department IN ('IT', 'HR')` — checks whether the department matches one of the specified values

- **Logical operator:**
    - `AND` — combines the two predicates

## Data Presentation

When a SQL query runs, the database returns a **result set** — a collection of rows and columns. Without an `ORDER BY` clause, the order of rows in the result set is not guaranteed and may vary between executions. The database itself does not control how this result set is displayed. The visual layout — column alignment, borders, and styling — depends on the client application used to run the query.

For example, the same query `SELECT prod_name FROM products;` produces different output depending on the client:

Output in DBeaver:

```text
prod_name          |
-------------------+
Fish bean bag toy  |
Bird bean bag toy  |
Rabbit bean bag toy|
8 inch teddy bear  |
12 inch teddy bear |
18 inch teddy bear |
Raggedy Ann        |
King doll          |
Queen doll         |
```

Output in MySQL Workbench:

<img src="../pics/output_mysql.jpg" alt="MySQL Workbench query output" width="150">

SQL also provides functions for formatting individual values before they are returned. For example, `TO_CHAR(salary, 'FM999,999.00')` in PostgreSQL converts a number into a formatted string. Most database systems offer similar formatting functions for numbers, dates, and strings.

## SQL Commands

SQL commands are commonly grouped into sub-languages based on their purpose. This section provides a brief overview — each category is covered in detail in later chapters.

<img src="../pics/sql-grouping.png" alt="SQL command categories: DDL, DML, DQL, TCL, and DCL" width="750">

> **Note:** The division into DDL, DML, DQL, DCL, and TCL is a widely used teaching convention, not a universally standardized classification. Some references include `SELECT` under DML rather than separating DQL.

### Data Definition Language (DDL)

DDL commands define and modify database structures. See [CREATE TABLE](08_sql_ddl.md#create-table) for details.

| **Command**         | **Description**                                       |
|---------------------|-------------------------------------------------------|
| `CREATE TABLE`      | Creates a new table                                   |
| `ALTER TABLE`       | Modifies an existing table                            |
| `DROP TABLE`        | Removes a table and all its data                      |
| `TRUNCATE TABLE`    | Removes all rows from a table but keeps its structure |

### Data Manipulation Language (DML)

DML commands insert, update, and delete data. See [SQL DML](09_sql_dml.md) for details.

| **Command**   | **Description**                                             |
|---------------|-------------------------------------------------------------|
| `INSERT INTO` | Adds new rows to a table                                    |
| `UPDATE`      | Modifies existing rows                                      |
| `DELETE`      | Removes rows from a table                                   |
| `MERGE`       | Inserts, updates, or deletes based on a matched condition   |

### Data Query Language (DQL)

DQL commands retrieve data from the database. See [SQL DQL](10_sql_dql.md) for details.

| **Command** | **Description**              |
|-------------|------------------------------|
| `SELECT`    | Retrieves data from tables, views, or other data sources, or evaluates expressions |

### Transaction Control Language (TCL)

TCL commands manage transactions. See [Transaction Processing](23_transactions.md) for details.

| **Command**              | **Description**                                            |
|--------------------------|------------------------------------------------------------|
| `START TRANSACTION`      | Starts a transaction                                       |
| `COMMIT`                 | Successfully ends a transaction and makes its changes permanent |
| `ROLLBACK`               | Aborts a transaction and undoes its uncommitted changes     |
| `SAVEPOINT`              | Establishes a named point within a transaction             |
| `ROLLBACK TO SAVEPOINT`  | Undoes changes made after a specified savepoint            |
| `RELEASE SAVEPOINT`      | Removes a previously established savepoint                 |

> **Note:** Exact transaction syntax varies by DBMS.

### Data Control Language (DCL)

DCL commands manage user permissions.

| **Command** | **Description**                              |
|-------------|----------------------------------------------|
| `GRANT`     | Gives user permissions on database objects   |
| `REVOKE`    | Removes user permissions                     |

## SQL Constructs and Database Objects

The following sections introduce additional SQL language constructs, database objects, and integrity rules that complement the basic commands listed above. Each is covered in detail in a later chapter.

### Constraints

Constraints enforce data integrity rules on columns and tables.

> See [SQL DDL](08_sql_ddl.md) for examples of constraints, default values, and auto-generated values applied to table definitions.

> See [Foreign Key Actions](09_sql_dml.md#foreign-key-actions) in the DML chapter for examples of each action on `DELETE` and `UPDATE`.

**Integrity constraints**

| **Constraint** | **Description** |
|----------------|-----------------|
| `PRIMARY KEY`  | Uniquely identifies each row. The column (or combination of columns) must be unique and non-NULL |
| `FOREIGN KEY`  | References a primary key or unique key in the same or another table, enforcing referential integrity |
| `NOT NULL`     | Prevents a column from containing NULL values |
| `UNIQUE`       | Prevents duplicate values or combinations of values (NULL handling varies by DBMS) |
| `CHECK`        | Ensures that a condition does not evaluate to FALSE |

> **Note:** A `CHECK` condition involving NULL evaluates to UNKNOWN, which is accepted — it does not reject the row. Use `NOT NULL` together with `CHECK` if the column must always have a value.

> **Note:** A primary key can span multiple columns (sometimes called a composite primary key). In that case, the combination of values across those columns must be unique.

**Default values**

| **Specification** | **Description** |
|-------------------|-----------------|
| `DEFAULT`         | Assigns a default value when no explicit value is provided during insertion. This is a default-value specification, not an integrity constraint — it does not restrict which values the column can hold |

**Auto-generated values**

| **Feature** | **Description** |
|-------------|-----------------|
| `SERIAL` (PostgreSQL) | A shorthand that creates an integer column with an auto-incrementing sequence |
| `GENERATED ALWAYS AS IDENTITY` (SQL standard) | The modern SQL-standard approach for auto-incrementing columns (PostgreSQL 10+) |
| `AUTO_INCREMENT` (MySQL) | Automatically generates sequential unique values, typically used for primary key columns |

> **Note:** Neither `SERIAL` nor an identity column alone guarantees uniqueness — uniqueness is enforced by the `PRIMARY KEY` or `UNIQUE` constraint. Gaps in the sequence can occur due to rolled-back transactions or deleted rows.

**Foreign key actions**

When a referenced row is deleted or updated, the foreign key action determines what happens to the dependent rows:

| **Action**    | **Description** |
|---------------|-----------------|
| `CASCADE`     | Automatically deletes or updates the dependent rows to match |
| `SET NULL`    | Sets the foreign key columns to NULL (the columns must allow NULL) |
| `SET DEFAULT` | Sets the foreign key columns to their default values |
| `NO ACTION`   | Rejects the operation if a foreign key violation exists when the constraint is checked |
| `RESTRICT`    | Rejects the operation immediately, without allowing the check to be deferred |

These actions are specified with `ON DELETE` or `ON UPDATE` in the foreign key definition — for example, `ON DELETE CASCADE`.

> **Note:** In PostgreSQL, `NO ACTION` constraints can be deferred to the end of a transaction (using `DEFERRABLE`), while `RESTRICT` always checks immediately. In MySQL's InnoDB engine, `NO ACTION` and `RESTRICT` behave identically, and `SET DEFAULT` is not supported.

### Query Modifiers

**Query modifiers** are keywords that change the behavior of a query, such as whether duplicate rows are preserved or eliminated.

| Keyword    | Used With  | Description                                              |
|------------|------------|----------------------------------------------------------|
| `DISTINCT` | `SELECT`   | Eliminates duplicate rows from the query result          |
| `ALL`      | `SELECT`   | Preserves duplicate rows in the result (default behavior)|

See [SQL DQL](10_sql_dql.md) for details on `DISTINCT`.

### Aliases

**Aliases** provide alternative names for tables, columns, or expressions within a query. The `AS` keyword is commonly used to introduce an alias.

| Keyword | Used With              | Description                                        |
|---------|------------------------|----------------------------------------------------|
| `AS`    | `SELECT`, `FROM`, `JOIN` | Assigns an alias to a column, expression, or table |

See [Creating Calculated Fields](14_calculated_fields.md) for column aliases and [Joining Tables](17_joining_tables.md#using-table-aliases) for table aliases.

### Joins

Joins combine rows from multiple tables. See [Joining Tables](17_joining_tables.md) for details.

| Join Type      | Description                                                                              |
|----------------|------------------------------------------------------------------------------------------|
| `INNER JOIN`   | Returns only rows that satisfy the join condition in both tables                         |
| `OUTER JOIN`   | Returns all rows from one or both tables, even without a match (`LEFT`, `RIGHT`, `FULL`) |
| `CROSS JOIN`   | Returns the Cartesian product of both tables                                             |

| Join Syntax | Description                                              |
|-------------|----------------------------------------------------------|
| `ON`        | Specifies the join condition as a Boolean expression     |
| `USING`     | Joins on specified columns that share the same name      |

### Views

Views are virtual tables built from stored queries. See [Using Views](20_views.md) for details.

| **Command**   | **Description**                            |
|---------------|--------------------------------------------|
| `CREATE VIEW` | Creates a virtual table from a SQL query   |
| `DROP VIEW`   | Removes a view                             |

### Stored Procedures and Functions

Stored procedures and functions encapsulate reusable SQL logic. See [Stored Routines](21_stored_procedures.md) for details.

| **Command**        | **Description**                   |
|--------------------|-----------------------------------|
| `CREATE PROCEDURE` | Creates a stored procedure        |
| `CALL`             | Executes a stored procedure       |
| `CREATE FUNCTION`  | Defines a reusable SQL function   |

### Triggers

Triggers automatically execute predefined logic in response to specified database events, commonly `INSERT`, `UPDATE`, or `DELETE` operations on a table. Depending on the DBMS, triggers may also respond to events involving views or database schema changes. See [Triggers](22_triggers.md) for details.

| **Command**      | **Description**                                            |
|------------------|------------------------------------------------------------|
| `CREATE TRIGGER` | Defines an action that executes automatically on an event  |
| `DROP TRIGGER`   | Removes a trigger                                          |

### Indexes

Indexes are database structures that improve the performance of data retrieval operations. However, they consume additional storage and introduce overhead for insert, update, and delete operations. Index types and management syntax vary between database systems. See [Optimizing Database Performance](29_database_performance.md) for details.

| **Command**    | **Description**                        |
|----------------|----------------------------------------|
| `CREATE INDEX` | Creates an index to speed up searches  |
| `DROP INDEX`   | Removes an index                       |

---

[← Previous: Relational Database Concepts](05_relational_database_concepts.md) | [Next: SQL Data Types →](07_sql_data_types.md)
