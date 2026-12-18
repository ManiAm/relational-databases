# Sample Database

The examples from [Chapter 10](10_sql_dql.md) onward use a small sample database. Think of it as a simple online toy store — there are vendors who supply products, customers who place orders, and individual items within each order.

## Tables

The database has five tables:

- **`vendors`** — The companies that supply products. Each vendor has a unique ID (`vend_id`) used to link it to its products.

- **`products`** — The toy catalog. Each product has a unique ID (`prod_id`) and a `vend_id` that tells us which vendor supplies it.

- **`customers`** — The people who buy products. Each customer has a unique ID (`cust_id`).

- **`orders`** — A record of each customer order. Each order has a unique number (`order_num`) and a `cust_id` that tells us which customer placed it. This table tracks *when* an order was placed, but not *what* was ordered — that detail lives in the next table.

- **`order_items`** — The individual line items inside each order. For example, if a customer orders three different products in one order, that order will have three rows here. Each row is identified by the combination of `order_num` and `order_item` (item 1, item 2, etc.) and includes the `prod_id` of the product ordered.

## ER Diagram

The following diagram shows the relationships between the five tables:

<img src="../pics/schema-postgres.png" width="550"/>

## Sample Data

Here is a small preview of the data in each table to give you a feel for what's inside:

**vendors** (6 rows total)

| vend_id | vend_name       | vend_city  | vend_country |
|---------|-----------------|------------|--------------|
| BRS01   | Bears R Us      | Bear Town  | USA          |
| DLL01   | Doll House Inc. | Dollsville | USA          |
| FNG01   | Fun and Games   | London     | England      |

**products** (9 rows total)

| prod_id | vend_id | prod_name           | prod_price |
|---------|---------|---------------------|------------|
| BR01    | BRS01   | 8 inch teddy bear   | 5.99       |
| BNBG01  | DLL01   | Fish bean bag toy   | 3.49       |
| RYL01   | FNG01   | King doll           | 9.49       |

**customers** (5 rows total)

| cust_id    | cust_name    | cust_city | cust_contact |
|------------|--------------|-----------|--------------|
| 1000000001 | Village Toys | Detroit   | John Smith   |
| 1000000003 | Fun4All      | Muncie    | Jim Jones    |

**orders** (5 rows total)

| order_num | order_date | cust_id    |
|-----------|------------|------------|
| 20005     | 2020-05-01 | 1000000001 |
| 20006     | 2020-01-12 | 1000000003 |

**order_items** (18 rows total)

| order_num | order_item | prod_id | quantity | item_price |
|-----------|------------|---------|----------|------------|
| 20005     | 1          | BR01    | 100      | 5.49       |
| 20005     | 2          | BR03    | 100      | 10.99      |
| 20006     | 1          | BR01    | 20       | 5.99       |

Notice how the tables connect: vendor `BRS01` supplies product `BR01`, customer `1000000001` placed order `20005`, and order `20005` contains items `BR01` and `BR03`. These links illustrate how related data can be organized across multiple tables and connected through primary and foreign keys in a relational database.

## Setting Up

A Python script ([setup_db.py](../scripts/setup_db.py)) is provided to create and populate all five tables automatically. Before running the examples, make sure you have a PostgreSQL instance running and then execute:

```bash
pip install psycopg2-binary   # only needed once
python3 scripts/setup_db.py
```

The script automatically creates a dedicated database called `sample_db` (if it doesn't already exist) and populates it with all five tables. By default it connects to `127.0.0.1:5434` as user `postgres`. To change the connection settings, either edit the variables at the top of `scripts/setup_db.py` or set environment variables before running it:

```bash
PGHOST=localhost PGPORT=5432 PGUSER=myuser PGPASSWORD=mypass \
    python3 scripts/setup_db.py
```

The script can be re-run to reset the sample database to its original state. It drops and recreates the five tables each time, discarding any changes made to their data.
