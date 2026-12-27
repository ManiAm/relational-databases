# Normalization

**Normalization** is the process of organizing tables in a relational database to reduce unnecessary redundancy and improve data integrity. It involves structuring tables — and decomposing them when necessary — based on the dependencies between columns, while preserving the original information.

## Why Normalize?

Without normalization, storing the same data in multiple places leads to **data anomalies** — inconsistencies that occur when data is inserted, updated, or deleted:

- **Insertion anomaly** — you cannot add new data without also adding unrelated data. For example, you cannot record a new customer unless they have placed an order.

- **Update anomaly** — changing a value requires updating it in multiple rows. If a customer's city is stored in every order row, renaming the city means updating every one of those rows — missing even one creates an inconsistency.

- **Deletion anomaly** — deleting data unintentionally removes other useful information. For example, deleting a customer's only order might also erase the customer's details.

Normalization addresses these problems by ensuring that:

- Each fact is stored in exactly one place (reducing redundancy)
- Related data is grouped logically (improving consistency)
- Tables are structured to minimize data anomalies

> **Note:** Normalization reduces redundancy in *non-key* data, but some repetition is intentional — for example, foreign key values are deliberately repeated across tables to establish relationships. Also, while normalization improves data integrity, it does not necessarily improve query performance. Highly normalized schemas may require more joins to retrieve related data. See [Normalization vs. Denormalization](#normalization-vs-denormalization) below.

## Functional Dependencies

Since normalization decisions are based on how columns depend on each other, it helps to understand **functional dependencies** first.

A **functional dependency** exists when the value of one column (or set of columns) uniquely determines the value of another column. It is written as `X → Y`, meaning: whenever two rows have the same value for X, they must also have the same value for Y.

For example, given a table with customer and order data:

- `Customer_ID → Customer_Name` — knowing the customer ID is enough to determine the customer's name
- `Customer_ID → Customer_City` — the customer ID also determines the city
- `Order_ID → Customer_ID` — each order belongs to exactly one customer

The column(s) on the left side (`X`) are called the **determinant**. Functional dependencies are based on the business rules of the data, not merely on the values that happen to be in the table at a given time.

## Normal Forms

Normalization is applied in stages called **normal forms** (NF). Each normal form builds on the previous one, adding stricter rules. A table must satisfy all lower normal forms before it can meet a higher one.

| Normal Form | Rule |
|---|---|
| **1NF** | Each column contains atomic (indivisible) values; no repeating groups |
| **2NF** | No partial dependencies — every non-key column depends on the *entire* candidate key |
| **3NF** | No transitive dependencies — non-key columns depend *only* on candidate keys, not on other non-key columns |
| **BCNF** | For every non-trivial functional dependency, the determinant is a superkey |
| **4NF** | For every non-trivial multivalued dependency, the determinant is a superkey |
| **5NF** | Every non-trivial join dependency is implied by the candidate keys |

> **Terminology:** A **candidate key** is a minimal set of columns that uniquely identifies every row — a table may have more than one. A **superkey** is any set of columns that uniquely identifies every row (a candidate key is a minimal superkey). A **non-key column** (also called a non-prime attribute) is a column that is not part of any candidate key.

> **Note:** In practice, most databases are normalized to **3NF** or **BCNF**. Normal forms beyond 4NF are mainly of academic interest, as the problems they address rarely occur in real-world schemas.

## Normalization Example

The following example walks through 1NF, 2NF, and 3NF step by step, starting from an unnormalized table.

Consider this `Customer_Orders` table:

| Order_ID | Customer_ID | Customer_Name | Customer_City | Products_Ordered  |
|----------|-------------|---------------|---------------|-------------------|
| 101      | C1          | Alice         | New York      | Laptop, Mouse     |
| 102      | C2          | Bob           | Chicago       | Phone             |
| 103      | C1          | Alice         | New York      | Tablet, Keyboard  |

This table has several problems: the `Products_Ordered` column contains multiple values in a single cell, customer details are repeated across rows, and there is no clear primary key.

### 1NF — Atomic Values

**First Normal Form** requires that:

1. Each column contains only **atomic** (single, indivisible) values — no lists or sets.
2. Each row is uniquely identifiable.

The `Products_Ordered` column violates 1NF because it stores multiple products in a single cell. To fix this, split each product into its own row and rename the column to `Product`:

| Order_ID | Customer_ID | Customer_Name | Customer_City | Product  |
|----------|-------------|---------------|---------------|----------|
| 101      | C1          | Alice         | New York      | Laptop   |
| 101      | C1          | Alice         | New York      | Mouse    |
| 102      | C2          | Bob           | Chicago       | Phone    |
| 103      | C1          | Alice         | New York      | Tablet   |
| 103      | C1          | Alice         | New York      | Keyboard |

The [composite primary key](05_relational_database_concepts.md#composite-primary-key) is now (`Order_ID`, `Product`), which uniquely identifies each row. The table is in **1NF**.

However, customer details (`Customer_Name`, `Customer_City`) are still repeated in every row for the same customer — this redundancy can lead to update anomalies.

> **Note:** An explicit SQL `PRIMARY KEY` constraint is not formally required by 1NF, but defining one is strongly recommended in practice. The examples in this document use primary keys throughout.

### 2NF — No Partial Dependencies

**Second Normal Form** requires that every non-key column depends on the **entire** candidate key, not just part of it. A violation of this rule is called a **partial dependency**. (Partial dependencies can only occur when a candidate key has more than one column. A table whose candidate keys are all single-column is automatically in 2NF if it is in 1NF.)

In the 1NF table above, the primary key is (`Order_ID`, `Product`). The columns `Customer_ID`, `Customer_Name`, and `Customer_City` depend only on `Order_ID` — they have nothing to do with `Product`. This is a partial dependency.

To fix this, separate the partially dependent columns into their own table:

**Orders** — one row per order, with customer information:

| Order_ID | Customer_ID | Customer_Name | Customer_City |
|----------|-------------|---------------|---------------|
| 101      | C1          | Alice         | New York      |
| 102      | C2          | Bob           | Chicago       |
| 103      | C1          | Alice         | New York      |

**Order_Details** — records which products belong to each order:

| Order_ID | Product  |
|----------|----------|
| 101      | Laptop   |
| 101      | Mouse    |
| 102      | Phone    |
| 103      | Tablet   |
| 103      | Keyboard |

Every non-key column now depends on the entire primary key of its table. Both tables are in **2NF**.

However, the `Orders` table still has a problem: `Customer_Name` and `Customer_City` are repeated for every order placed by the same customer (Alice appears in rows 101 and 103). This is because these columns depend on `Customer_ID`, not directly on `Order_ID`.

### 3NF — No Transitive Dependencies

**Third Normal Form** requires that non-key columns depend **only** on candidate keys — not on other non-key columns. A violation of this rule is called a **transitive dependency**.

In the `Orders` table, the primary key is `Order_ID`. The functional dependencies are:

- `Order_ID → Customer_ID` (direct — each order has one customer)
- `Customer_ID → Customer_Name, Customer_City` (direct — each customer has one name and city)
- Therefore: `Order_ID → Customer_ID → Customer_Name, Customer_City` (transitive)

`Customer_Name` and `Customer_City` depend on `Order_ID` only *through* the non-key column `Customer_ID`. This transitive dependency causes the redundancy we observed.

To fix this, separate customer information into its own table:

**Orders** — links each order to a customer:

| Order_ID | Customer_ID |
|----------|-------------|
| 101      | C1          |
| 102      | C2          |
| 103      | C1          |

**Customers** — stores each customer's details once:

| Customer_ID | Customer_Name | Customer_City |
|-------------|---------------|---------------|
| C1          | Alice         | New York      |
| C2          | Bob           | Chicago       |

**Order_Details** — unchanged from 2NF:

| Order_ID | Product  |
|----------|----------|
| 101      | Laptop   |
| 101      | Mouse    |
| 102      | Phone    |
| 103      | Tablet   |
| 103      | Keyboard |

Now every non-key column depends directly on the primary key of its table, with no transitive dependencies. The tables are in **3NF**.

### Beyond 3NF

Most practical database designs stop at 3NF or BCNF. The higher normal forms handle increasingly rare edge cases:

- **BCNF (Boyce-Codd Normal Form)** — a stricter version of 3NF. It requires that for every non-trivial [functional dependency](#functional-dependencies), the determinant is a superkey. BCNF resolves anomalies that can still occur in 3NF when a table has multiple overlapping candidate keys.

- **4NF (Fourth Normal Form)** — eliminates **multivalued dependencies**, where a single key independently determines two or more unrelated sets of values. It requires that for every non-trivial multivalued dependency, the determinant is a superkey. For example, if an `Employees` table stores both `Skills` and `Languages` for each employee, those two sets are independent of each other and should be stored in separate `Employee_Skills` and `Employee_Languages` tables.

- **5NF (Fifth Normal Form)** — also called **Project-Join Normal Form (PJNF)**. It eliminates **join dependencies**, ensuring that a table cannot be losslessly decomposed into smaller tables and recombined in a way that introduces incorrect rows. This is relevant in complex relationships involving three or more entities.

## Normalization vs. Denormalization

While normalization reduces redundancy and improves data integrity, highly normalized schemas may require more joins to retrieve related data, which can affect read performance.

**Denormalization** is the deliberate introduction of controlled redundancy to improve the performance of specific queries, at the cost of additional storage and increased complexity when maintaining data consistency.

| Aspect              | Normalization                       | Denormalization                                |
|---------------------|-------------------------------------|------------------------------------------------|
| **Data redundancy** | Reduced                             | Intentionally increased                        |
| **Data consistency**| Easier to maintain                  | Requires additional mechanisms (e.g., triggers)|
| **Read performance**| May require more joins              | Can reduce joins for common queries            |
| **Write operations**| Fewer redundant updates             | May require updating multiple copies           |
| **Common use cases**| Transactional systems (OLTP)        | Analytics, reporting, read-heavy systems (OLAP)|

A common approach is to start with a normalized schema and selectively denormalize only where measured performance requirements justify it.

---

[← Previous: Database Migrations](40_database_migrations.md) | [Back to Table of Contents](../README.md)
