# Storing Binary Data

This chapter focuses on binary data specifically — what it is, how it differs from other types of data, and the different ways to store it.

## What Is Binary Data?

All digital data is ultimately represented as bits and bytes. However, in the context of data storage and processing, a distinction is commonly made between **text data** and **binary data**:

- **Text data** — Bytes interpreted as characters according to a character encoding, such as ASCII or UTF-8. Text data is human-readable and can be meaningfully processed as strings.

- **Binary data** — Bytes treated as raw data without requiring a particular character encoding. Their meaning depends on the data format and the software interpreting them (an image viewer, a media player, a PDF reader, etc.).

For example, the byte sequence `48 65 6C 6C 6F` (five bytes written in hexadecimal notation) can be stored as a raw binary value or interpreted as the UTF-8 text `Hello`.

<img src="../pics/interpretation.png" alt="segment" width="650">

Common examples of binary data include:

| Category                      | Examples                                              |
| ----------------------------- | ----------------------------------------------------- |
| **Images**                    | JPEG, PNG, GIF, TIFF                                  |
| **Documents**                 | PDF, DOCX, XLSX, PPTX                                 |
| **Audio and video**           | MP3, WAV, MP4, AVI                                    |
| **Archives and compressed data** | ZIP, TAR, GZIP                                     |
| **Cryptographic data**        | Ciphertext, raw hashes, digital signatures, DER-encoded certificates |
| **Binary serialization**      | Protocol Buffers, MessagePack, CBOR                    |
| **Executable files**          | ELF, EXE, shared libraries                             |

> **Note:** Text-based formats such as SVG, JSON, XML, and CSV can also be stored in binary columns when preserving their original bytes is important.

The next question is how to store it. There are two broad approaches: **database-managed storage**, where the data lives inside the database, and **external storage**, where it lives outside the database and the database keeps only a reference.

<img src="../pics/binary-data-storage-hierarchy.png" alt="Binary data storage hierarchy: database-managed storage (relational and NoSQL databases) and external storage (filesystem and object storage)" width="600">

## Database-Managed Storage

Binary data can be stored directly inside a database — either a relational database or a NoSQL database. The database manages the data alongside other columns and rows, which simplifies backups, access control, and transactional consistency. The trade-off is that large or numerous binary values can strain database performance.

### Relational Databases

Standard column types — `INTEGER`, `VARCHAR`, `DATE` — store structured values that the database can interpret and operate on. Binary types are fundamentally different:

| Characteristic       | Standard types (text, numeric, date)                       | Binary types                                                                           |
| -------------------- | ---------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| **Interpretation**   | The database understands the values                        | The database treats values as opaque bytes (raw data it does not interpret)             |
| **Searching**        | Built-in operators for comparing, filtering, and matching  | Byte-level comparison only; content-aware search requires application logic or extensions |
| **Sorting**          | Meaningful ordering (numeric, alphabetical, chronological) | Byte-level ordering only                                                               |

For example, PostgreSQL can compare two `BYTEA` values byte by byte, but it cannot tell whether two PNG images depict the same subject — interpreting the content is the application's responsibility.

#### Binary Data Types

The specific type name, behavior, and maximum size vary by database engine. The table below lists commonly used binary types:

| Type                       | Description                   | Database        | Maximum size                              |
| -------------------------- | ----------------------------- | --------------- | ----------------------------------------- |
| `TINYBLOB`                 | Very small binary value       | MySQL / MariaDB | 255 bytes                                 |
| `BLOB`                     | Binary large object           | MySQL / MariaDB | 64 KiB − 1 byte                           |
| `MEDIUMBLOB`               | Medium binary large object    | MySQL / MariaDB | 16 MiB − 1 byte                           |
| `LONGBLOB`                 | Large binary large object     | MySQL / MariaDB | 4 GiB − 1 byte                            |
| `BLOB`                     | Binary large object           | Oracle          | Block-size dependent (~8–128 TiB)         |
| `BLOB`                     | Binary large object           | SQLite          | Default ~1 GiB; configurable up to ~2 GiB |
| `BINARY(n)`                | Fixed-length binary string    | SQL Server      | 8,000 bytes                               |
| `VARBINARY(MAX)`           | Variable-length binary string | SQL Server      | 2 GiB − 1 byte                            |
| `BYTEA`                    | Variable-length binary string | PostgreSQL      | ~1 GiB                                    |
| Large Object facility      | Streaming and random access   | PostgreSQL      | 4 TiB                                     |

> **Note:** Several databases use the name `BLOB`, but the maximum size differs significantly — MySQL's `BLOB` holds up to 64 KiB, while Oracle's `BLOB` can store terabytes. Always check the specific limit for your database.

> **Note:** Not every binary type is a BLOB. `BINARY(n)` stores a fixed number of bytes, while `VARBINARY` and `BYTEA` are variable-length. `CLOB` (Character Large Object) is sometimes confused with `BLOB`, but it stores *text*, not binary data.

> **Note:** These are data type limits, not recommended production sizes. Protocol restrictions, configuration, and available memory can impose lower practical limits. For a full cross-database comparison, see [SQL Data Types](07_sql_data_types.md).

#### Example: Storing and Retrieving Binary Data in PostgreSQL

```sql
CREATE TABLE documents (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(255) NOT NULL,
    data  BYTEA NOT NULL
);

-- Insert binary data using a hex literal
INSERT INTO documents (name, data)
VALUES ('sample.bin', '\xDEADBEEF');

-- Retrieve the binary data
SELECT name, data
FROM documents;

-- Retrieve metadata only (avoids fetching binary content)
SELECT name, octet_length(data) AS size_bytes
FROM documents;
```

In practice, binary data is usually inserted from application code rather than SQL literals — the application reads a file into memory and passes the bytes as a parameterized query argument. For very large values, applications may use streaming or chunked APIs rather than reading an entire file into memory.

#### Performance Considerations

Relational databases *can* store binary data, but doing so at scale introduces several challenges:

- **Row size and page efficiency** — Large binary values stored inline take up space that could hold additional rows, reducing the number of rows per page. Databases can move large values out-of-line (e.g., via [TOAST](39_storage_layout.md) in PostgreSQL or LOB segments in Oracle), but reading those values then requires additional disk I/O.

    <img src="../pics/toast.png" alt="TOAST: PostgreSQL moves oversized values out of the main tuple into a separate TOAST table" width="600">

- **Query performance** — Fetching large binary values increases both disk reads and network transfer time. Queries that do not select the binary column can often avoid this overhead entirely.

- **Backup and restore** — Binary content adds to the overall database size, which increases the time and storage needed for backups and recovery.

- **Replication** — Writing large values generates more entries in the transaction log (e.g., the Write-Ahead Log in PostgreSQL). This increases network traffic between replicas and can cause replication lag.

- **Memory pressure** — When the database reads a large binary value, it occupies space in the buffer cache (the database's in-memory page pool) and in application memory, leaving less room for other data.

- **Write amplification** — Updating a large binary value can trigger additional internal writes — both to the data files and to the transaction log — beyond the size of the value itself.

> **Practical guideline:** Relational databases work well for small binary values (up to a few MB) — such as thumbnails, small documents, or configuration blobs. For larger values (tens of MB and above), the challenges described above become significant, and the approaches in the next sections are usually a better fit.

### NoSQL Databases

Some NoSQL databases provide built-in support for binary data:

- **MongoDB** — Stores binary values inside documents using the BSON (Binary JSON) `BinData` type, as long as the value fits within the 16 MiB document size limit. For larger files, MongoDB provides **GridFS**, which splits the data into smaller chunks and stores each chunk as a separate document.

- **Cassandra** — Provides a `blob` column type for storing binary values. It works well for relatively small values, but large ones should be avoided or split into chunks by the application — by default, Cassandra rejects mutations larger than 16 MiB.

NoSQL databases are a good fit when binary data is tightly coupled with documents — for example, storing attachments alongside the records they belong to. However, they face similar scalability challenges when binary sizes grow large.

> **Note:** MongoDB GridFS does not support multi-document transactions, so storing a file across multiple GridFS chunks does not have the same transactional guarantees as inserting a single binary value into one document.

## External Storage

When binary data outgrows what a database handles comfortably, it can be stored outside the database — in a filesystem or in object storage. The database keeps only a reference (such as a file path or object key) alongside any metadata. This reduces the load on the database but introduces the challenge of keeping the database records and external data in sync.

### Filesystem

Binary data can be stored as ordinary files in a local or shared filesystem, such as ext4, XFS, NFS, or SMB-accessible file shares. The database stores the file path and associated metadata rather than the actual file content:

```sql
CREATE TABLE attachments (
    id         SERIAL PRIMARY KEY,
    file_path  TEXT NOT NULL,       -- e.g., '/data/uploads/2024/report.pdf'
    file_size  BIGINT,
    mime_type  VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

This approach is suitable for applications running on a single server, on-premises systems, and applications requiring filesystem semantics (e.g., shell-based tooling, direct file access, or integration with legacy systems).

**Limitations:**

- Files and database records must be backed up independently.
- Database transactions do not cover filesystem operations — failures between the two can leave orphaned files or dangling references.
- Scaling across multiple servers requires shared storage (NFS, clustered filesystems) or a move to object storage.

### Object Storage

Object storage is a storage architecture that manages data as **objects** rather than filesystem files or addressable storage blocks. Each object consists of three components:

- **Data payload** — The actual content (text or binary data)
- **Metadata** — Attributes such as content type, size, and creation date
- **Object key** — A unique identifier used to retrieve the object

Object storage systems — such as Amazon S3, Azure Blob Storage, Google Cloud Storage, and MinIO — are particularly well suited to storing large volumes of binary data. They offer:

- Storage capacity that scales independently of the database
- HTTP-based access, with optional CDN (Content Delivery Network) integration for content delivery
- Often lower storage cost per GB (depending on access, transfer, and request costs)
- Binary payloads excluded from the database's storage, replication, and backup workload

The standard pattern is to store the **data in object storage** and store only a **reference** (bucket name and object key) in the relational database alongside any metadata:

```sql
CREATE TABLE user_avatars (
    user_id     INT PRIMARY KEY REFERENCES users(id),
    bucket_name TEXT NOT NULL,
    object_key  TEXT NOT NULL,       -- e.g., 'avatars/user-42.png'
    file_size   BIGINT,
    mime_type   VARCHAR(100),
    uploaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

The application uploads the data to object storage, records the bucket and object key in the database, and generates an access URL when needed. Storing the object key rather than a URL avoids issues with URL changes and the expiration of presigned URLs (temporary URLs that grant time-limited access to private objects).

> **Note:** If the application always uses the same bucket, `bucket_name` can be kept in application configuration rather than stored per row.

> **Note:** The database and external storage system generally do not participate in the same atomic transaction. Failures between the two operations can result in orphaned objects or database records referencing missing objects. Applications must handle these scenarios through cleanup, retries, reconciliation, or by uploading the data first and only inserting the database row on success.

## Choosing a Storage Strategy

| Scenario                                                      | Recommended approach                             |
| ------------------------------------------------------------- | ------------------------------------------------ |
| Small binary values requiring atomic updates with database records | Relational database (`BLOB` / `BYTEA`)       |
| Large binary values requiring database-managed storage and partial access | Database large-object facility (e.g., PostgreSQL Large Objects) |
| Local or shared file access with filesystem semantics         | Filesystem with database references              |
| Binary attachments associated with documents                  | Relational or document database                  |
| Large-scale media and document storage                        | Object storage with database references          |
| Distributed applications serving files over HTTP              | Object storage, optionally with a CDN            |
| Long-term backups and archives                                | Object storage with appropriate storage tiers    |

Size is only one consideration. Access patterns, transactional requirements, storage costs, backup policies, and operational complexity are equally important factors. The right threshold depends on the specific application.

> **Tip:** When in doubt, start with the simplest approach that meets current requirements. Storing small values in the database keeps the architecture simple (single backup, transactional consistency, no external dependencies). Move to external storage when binary data size or volume begins to affect database performance or operational costs.

---

[← Previous: Row-Oriented Storage](39_storage_layout.md) | [Next: Column-Oriented Storage →](41_column_oriented_storage.md)
