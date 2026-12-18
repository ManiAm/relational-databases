# SQL Data Types

Recall from [Relational Database Concepts](05_relational_database_concepts.md#data-types) that every column in a table has a **data type** — it defines what kind of values the column can store, how those values are sorted and compared, and how much storage they use.

This chapter provides a detailed reference for data types across major database systems. Core types such as `INT`, `VARCHAR`, and `DATE` are widely supported, but many advanced or specialized types vary significantly between systems — in availability, naming, and behavior. These differences can make cross-platform compatibility challenging.

> **Note:** SQLite differs from most relational databases by using dynamic typing and type affinity. A column's declared type influences how values are stored rather than strictly restricting which values can be stored. SQLite also supports [`STRICT` tables](https://www.sqlite.org/stricttables.html) (since version 3.37.0) for stricter type enforcement. See [SQLite Datatypes](https://www.sqlite.org/datatype3.html) for details.

The following table compares common data types across relational database systems. Some entries represent native data types, while others represent equivalent types, extensions, or alternative storage representations. Availability and behavior may vary depending on the database version. Types listed in the same category are not necessarily identical in range, precision, storage format, or semantics.

| Category               | Oracle                      | SQL Server                          | PostgreSQL             | MySQL                   | SQLite        | MariaDB                  |
|------------------------|-----------------------------|-------------------------------------|------------------------|-------------------------|---------------|--------------------------|
| `Integer`              | NUMBER                      | INT                                 | INTEGER                | INT                     | INTEGER       | INT                      |
| `Big Integer`          | NUMBER                      | BIGINT                              | BIGINT                 | BIGINT                  | INTEGER       | BIGINT                   |
| `Small Integer`        | NUMBER                      | SMALLINT                            | SMALLINT               | SMALLINT                | INTEGER       | SMALLINT                 |
| `Tiny Integer`         | NUMBER                      | TINYINT                             | SMALLINT               | TINYINT                 | INTEGER       | TINYINT                  |
| `Boolean`              | BOOLEAN (23ai+); NUMBER(1)  | BIT                                 | BOOLEAN                | BOOLEAN (alias for TINYINT(1)) | INTEGER (0/1) | BOOLEAN (alias for TINYINT(1))  |
| `Decimal`/`Numeric`    | NUMBER, DECIMAL             | DECIMAL, NUMERIC                    | NUMERIC, DECIMAL       | DECIMAL, NUMERIC        | NUMERIC (affinity) | DECIMAL, NUMERIC         |
| `Money`                | NUMBER(19,4)                | MONEY                               | MONEY                  | DECIMAL(19,4)           | INTEGER (minor units) | DECIMAL(19,4)            |
| `Floating Point`       | BINARY_FLOAT, BINARY_DOUBLE | FLOAT, REAL                         | REAL, DOUBLE PRECISION | FLOAT, DOUBLE           | REAL          | FLOAT, DOUBLE            |
| `Character (Fixed)`    | CHAR                        | CHAR                                | CHAR                   | CHAR                    | TEXT          | CHAR                     |
| `Character (Variable)` | VARCHAR2                    | VARCHAR                             | VARCHAR                | VARCHAR                 | TEXT          | VARCHAR                  |
| `Text`                 | CLOB                        | TEXT (deprecated, use VARCHAR(MAX)) | TEXT                   | TEXT                    | TEXT          | TEXT                     |
| `Date`                 | DATE (includes time)        | DATE                                | DATE                   | DATE                    | TEXT, INTEGER, or REAL | DATE                     |
| `Time`                 | N/A (use TIMESTAMP)         | TIME                                | TIME                   | TIME                    | TEXT, INTEGER, or REAL | TIME                     |
| `DateTime`/`Timestamp` | TIMESTAMP                   | DATETIME, DATETIME2, DATETIMEOFFSET | TIMESTAMP              | DATETIME, TIMESTAMP     | TEXT, INTEGER, or REAL | DATETIME, TIMESTAMP      |
| `Binary`               | BLOB, RAW                   | VARBINARY                           | BYTEA                  | BLOB                    | BLOB          | BLOB                     |
| `JSON`                 | JSON (21c+)                 | JSON (native in 2025; NVARCHAR in older) | JSON, JSONB            | JSON                    | TEXT (JSONB since 3.45) | JSON (alias for LONGTEXT)  |
| `XML`                  | XMLTYPE                     | XML                                 | XML                    | TEXT                    | TEXT          | TEXT                     |
| `UUID`                 | RAW(16)                     | UNIQUEIDENTIFIER                    | UUID                   | CHAR(36)                | TEXT          | UUID (10.7+)             |
| `GEOMETRY`             | SDO_GEOMETRY                | GEOMETRY                            | GEOMETRY (PostGIS)     | GEOMETRY                | N/A           | GEOMETRY                 |
| `ENUM`                 | N/A                         | N/A                                 | ENUM                   | ENUM                    | N/A           | ENUM                     |
| `SET`                  | N/A                         | N/A                                 | N/A                    | SET                     | N/A           | SET                      |
| `ARRAY`                | VARRAY                      | N/A                                 | ARRAY                  | N/A                     | N/A           | N/A                      |
| `HSTORE`               | N/A                         | N/A                                 | HSTORE (extension)     | N/A                     | N/A           | N/A                      |
| `IP Address`           | VARCHAR2(39)                | NVARCHAR(45)                        | INET, CIDR             | VARCHAR(45)             | TEXT          | INET6 (10.5+), INET4 (10.10+) |
| `MAC Address`          | VARCHAR2(17)                | NVARCHAR(17)                        | MACADDR, MACADDR8      | VARCHAR(17)             | TEXT          | VARCHAR(17)              |

- `Integer` — Stores whole numbers without decimals (e.g., 1, 200, −50).
- `Big Integer` — Stores whole numbers that exceed the range of a standard integer.
- `Small Integer` — Stores whole numbers in a smaller range, using less storage than a standard integer.
- `Tiny Integer` — Stores very small whole numbers. The range depends on the system: SQL Server supports 0–255 (unsigned only), while MySQL and MariaDB default to −128–127 (signed) or 0–255 (unsigned).
- `Boolean` — Stores true/false values. Implementation varies widely — some systems provide a native Boolean type, while others use integer substitutes. See [Variations in Behavior and Precision](#variations-in-behavior-and-precision) below for details.
- `Decimal`/`Numeric` — Stores exact numeric values with configurable precision (total digits) and scale (digits after the decimal point). Commonly used for financial data. SQLite accepts `NUMERIC` as a type affinity but does not enforce fixed precision or scale.
- `Money` — Stores currency values with fixed decimal places. Not all systems provide a dedicated money type; many use `DECIMAL` instead. In SQLite, a common approach is to store integer values representing the smallest currency unit (e.g., store 1999 for $19.99).
- `Floating Point` — Stores approximate numeric values with decimal points. Suitable for scientific calculations but subject to rounding errors.
- `Character (Fixed)` — Stores fixed-length strings, padded to the specified length.
- `Character (Variable)` — Stores variable-length strings up to a specified maximum length.
- `Text` — Stores large amounts of text, such as long descriptions or document content.
- `Date` — Stores calendar dates (e.g., 2024-01-15). In most databases, this type does not include time information. Oracle's `DATE`, however, also stores hours, minutes, and seconds.
- `Time` — Stores time-of-day values without date information (e.g., 14:30:00). MySQL and MariaDB also allow this type to represent elapsed time or durations, including negative values and durations exceeding 24 hours.
- `DateTime`/`Timestamp` — Stores a combined date and time value, useful for recording when events occur.
- `Binary` — Stores raw binary data such as images, files, or encrypted content.
- `JSON` — Stores JSON-formatted data, useful for semi-structured or flexible data storage.
- `XML` — Stores XML-formatted data. Some systems provide a native XML type with query support; others store XML as plain text.
- `UUID` — Stores a universally unique identifier, often used as a primary key in distributed systems.
- `GEOMETRY` — Stores spatial data such as points, lines, and polygons. In PostgreSQL this requires the PostGIS extension; PostgreSQL itself provides basic geometric types such as `POINT` and `POLYGON`.
- `ENUM` — Restricts a column to a predefined list of values, commonly used for categorical data. MySQL and MariaDB define enums inline in the column definition. PostgreSQL uses a separate `CREATE TYPE ... AS ENUM` statement.
- `SET` — Similar to ENUM but allows multiple selected values from a predefined list (MySQL and MariaDB only).
- `ARRAY` — Stores an ordered list of values of the same data type, typically declared using an element type (e.g., `INTEGER[]`, `TEXT[]`). PostgreSQL supports arrays natively; Oracle provides a similar capability through `VARRAY`.
- `HSTORE` — Stores text-based key-value pairs for semi-structured data. Requires the `hstore` extension in PostgreSQL.
- `IP Address` — Stores IP addresses. PostgreSQL provides native `INET` and `CIDR` types; MariaDB provides `INET6` (since 10.5) and `INET4` (since 10.10). Other systems store IP addresses as character strings.
- `MAC Address` — Stores hardware MAC addresses. PostgreSQL provides `MACADDR` (48-bit) and `MACADDR8` (64-bit); other systems use character strings.

### Differences in Data Type Availability

Each DBMS has its own set of supported data types. Some advanced types, such as `ARRAY` or `UUID`, may be available in one system but not in another. This can cause issues when migrating databases or writing SQL that must work across multiple platforms. For example:

- PostgreSQL supports `ARRAY`, `JSONB`, and `HSTORE`, but these types do not exist in MySQL in the same form.
- MySQL and MariaDB support `ENUM` and `SET`, but these are not available in SQL Server or Oracle.

### Differences in Data Type Naming

Even when a similar data type exists across multiple systems, it may have a different name. For example:

- `NUMBER(p, s)` in Oracle is equivalent to `DECIMAL(p, s)` or `NUMERIC(p, s)` in PostgreSQL and MySQL.
- `DATETIME` in MySQL corresponds to `TIMESTAMP WITHOUT TIME ZONE` in PostgreSQL.
- `TEXT` in PostgreSQL is similar to `CLOB` (Character Large Object) in Oracle and `VARCHAR(MAX)` in SQL Server.

These naming differences mean that a statement written for one database may not work in another without modification.

### Variations in Behavior and Precision

Even when data types share the same name, they may not behave identically across systems. Key differences include:

- **String storage** — `CHAR` and `VARCHAR` behavior varies between databases. PostgreSQL pads `CHAR` values with trailing spaces to the declared length, while MySQL trims trailing spaces on retrieval. Oracle automatically converts empty strings (`''`) to NULL, whereas MySQL and PostgreSQL treat them as distinct empty-string values.

- **Date and time handling** — `TIMESTAMP` in PostgreSQL stores values with microsecond precision. MySQL's `DATETIME` has second precision by default; fractional seconds (up to microseconds) require the `DATETIME(fsp)` syntax (available since MySQL 5.6.4). PostgreSQL's `TIMESTAMP WITH TIME ZONE` supports time-zone-aware values, but stores them normalized to UTC — the original time zone identifier is not preserved.

- **SQL Server TIMESTAMP** — In SQL Server, `TIMESTAMP` is a deprecated synonym for `ROWVERSION`, an automatically generated binary value used for tracking row changes. It is **not** a date/time type. Use `DATETIME`, `DATETIME2`, or `DATETIMEOFFSET` for date and time values.

- **Boolean representation** — PostgreSQL and Oracle (23ai+) provide a native `BOOLEAN` type. MySQL and MariaDB use `BOOLEAN` as an alias for `TINYINT(1)` — the column is not restricted to 0 and 1; any nonzero value evaluates to true in Boolean contexts. SQL Server uses `BIT`, and SQLite conventionally represents Boolean values using integers 0 and 1.

---

[← Previous: SQL (Structured Query Language)](06_sql.md) | [Next: SQL Data Definition Language (DDL) →](08_sql_ddl.md)
