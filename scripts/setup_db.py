#!/usr/bin/env python3
"""
Set up the sample database used throughout the SQL tutorial series.

Connects to PostgreSQL, creates five tables (vendors, products, customers,
orders, order_items), and populates them with sample data.

Usage:
    python3 scripts/setup_db.py

Configuration — edit the defaults below, or override with environment variables:

    export PGHOST=127.0.0.1
    export PGPORT=5434
    export PGUSER=postgres
    export PGPASSWORD=mysecretpassword
    export PGDATABASE=sample_db
"""

import os
import sys

# ── Connection settings (edit here or set env vars) ──────────────────────────
DB_HOST     = os.environ.get("PGHOST",     "127.0.0.1")
DB_PORT     = os.environ.get("PGPORT",     "5434")
DB_USER     = os.environ.get("PGUSER",     "postgres")
DB_PASSWORD = os.environ.get("PGPASSWORD", "mysecretpassword")
DB_NAME     = os.environ.get("PGDATABASE", "sample_db")
# ─────────────────────────────────────────────────────────────────────────────

# Tables in dependency order (children first for drops, parents first for creates)
TABLES = ["vendors", "customers", "products", "orders", "order_items"]

SCHEMA_SQL = """
-- vendors: toy suppliers
create table vendors (
    vend_id      varchar(10)  primary key,
    vend_name    varchar(50)  not null,
    vend_address varchar(50),
    vend_city    varchar(50),
    vend_state   varchar(5),
    vend_zip     varchar(10),
    vend_country varchar(50)
);

-- customers: retail buyers
create table customers (
    cust_id      varchar(10)  primary key,
    cust_name    varchar(50)  not null,
    cust_address varchar(50),
    cust_city    varchar(50),
    cust_state   varchar(5),
    cust_zip     varchar(10),
    cust_country varchar(50),
    cust_contact varchar(50),
    cust_email   varchar(255)
);

-- products: items for sale, each linked to a vendor
create table products (
    prod_id    varchar(10)   primary key,
    vend_id    varchar(10)   not null references vendors (vend_id),
    prod_name  varchar(255)  not null,
    prod_price decimal(8,2)  not null,
    prod_desc  varchar(1000)
);

-- orders: one row per customer order
create table orders (
    order_num  int         primary key,
    order_date date        not null,
    cust_id    varchar(10) not null references customers (cust_id)
);

-- order_items: individual line items within an order
create table order_items (
    order_num  int          not null references orders (order_num),
    order_item int          not null,
    prod_id    varchar(10)  not null references products (prod_id),
    quantity   int          not null,
    item_price decimal(8,2) not null,
    primary key (order_num, order_item)
);
"""

DATA_SQL = """
-- vendors
insert into vendors (vend_id, vend_name, vend_address, vend_city, vend_state, vend_zip, vend_country) values
    ('BRS01',  'Bears R Us',       '123 Main Street',   'Bear Town',  'MI', '44444',  'USA'),
    ('BRE02',  'Bear Emporium',    '500 Park Street',   'Anytown',    'OH', '44333',  'USA'),
    ('DLL01',  'Doll House Inc.',   '555 High Street',   'Dollsville', 'CA', '99999',  'USA'),
    ('FRB01',  'Furball Inc.',      '1000 5th Avenue',   'New York',   'NY', '11111',  'USA'),
    ('FNG01',  'Fun and Games',     '42 Galaxy Road',    'London',     null, 'N16 6PS','England'),
    ('JTS01',  'Jouets et ours',    '1 Rue Amusement',   'Paris',      null, '45678',  'France');

-- customers
insert into customers (cust_id, cust_name, cust_address, cust_city, cust_state, cust_zip, cust_country, cust_contact, cust_email) values
    ('1000000001', 'Village Toys',   '200 Maple Lane',       'Detroit',  'MI', '44444', 'USA', 'John Smith',          'sales@villagetoys.com'),
    ('1000000003', 'Fun4All',        '1 Sunny Place',        'Muncie',   'IN', '42222', 'USA', 'Jim Jones',           'jjones@fun4all.com'),
    ('1000000004', 'Fun4All',        '829 Riverside Drive',  'Phoenix',  'AZ', '88888', 'USA', 'Denise L. Stephens',  'dstephens@fun4all.com');

insert into customers (cust_id, cust_name, cust_address, cust_city, cust_state, cust_zip, cust_country, cust_contact) values
    ('1000000002', 'Kids Place',     '333 South Lake Drive', 'Columbus', 'OH', '43333', 'USA', 'Michelle Green'),
    ('1000000005', 'The Toy Store',  '4545 53rd Street',     'Chicago',  'IL', '54545', 'USA', 'Kim Howard');

-- products
insert into products (prod_id, vend_id, prod_name, prod_price, prod_desc) values
    ('BR01',   'BRS01', '8 inch teddy bear',   5.99,  '8 inch teddy bear, comes with cap and jacket'),
    ('BR02',   'BRS01', '12 inch teddy bear',  8.99,  '12 inch teddy bear, comes with cap and jacket'),
    ('BR03',   'BRS01', '18 inch teddy bear',  11.99, '18 inch teddy bear, comes with cap and jacket'),
    ('BNBG01', 'DLL01', 'Fish bean bag toy',   3.49,  'Fish bean bag toy, complete with bean bag worms with which to feed it'),
    ('BNBG02', 'DLL01', 'Bird bean bag toy',   3.49,  'Bird bean bag toy, eggs are not included'),
    ('BNBG03', 'DLL01', 'Rabbit bean bag toy', 3.49,  'Rabbit bean bag toy, comes with bean bag carrots'),
    ('RGAN01', 'DLL01', 'Raggedy Ann',         4.99,  '18 inch Raggedy Ann doll'),
    ('RYL01',  'FNG01', 'King doll',           9.49,  '12 inch king doll with royal garments and crown'),
    ('RYL02',  'FNG01', 'Queen doll',          9.49,  '12 inch queen doll with royal garments and crown');

-- orders
insert into orders (order_num, order_date, cust_id) values
    (20005, '2020-05-01', '1000000001'),
    (20006, '2020-01-12', '1000000003'),
    (20007, '2020-01-30', '1000000004'),
    (20008, '2020-02-03', '1000000005'),
    (20009, '2020-02-08', '1000000001');

-- order_items
insert into order_items (order_num, order_item, prod_id, quantity, item_price) values
    (20005, 1, 'BR01',   100, 5.49),
    (20005, 2, 'BR03',   100, 10.99),
    (20006, 1, 'BR01',   20,  5.99),
    (20006, 2, 'BR02',   10,  8.99),
    (20006, 3, 'BR03',   10,  11.99),
    (20007, 1, 'BR03',   50,  11.49),
    (20007, 2, 'BNBG01', 100, 2.99),
    (20007, 3, 'BNBG02', 100, 2.99),
    (20007, 4, 'BNBG03', 100, 2.99),
    (20007, 5, 'RGAN01', 50,  4.49),
    (20008, 1, 'RGAN01', 5,   4.99),
    (20008, 2, 'BR03',   5,   11.99),
    (20008, 3, 'BNBG01', 10,  3.49),
    (20008, 4, 'BNBG02', 10,  3.49),
    (20008, 5, 'BNBG03', 10,  3.49),
    (20009, 1, 'BNBG01', 250, 2.49),
    (20009, 2, 'BNBG02', 250, 2.49),
    (20009, 3, 'BNBG03', 250, 2.49);
"""


def connect(dbname):
    """Open a connection with autocommit enabled."""
    import psycopg2
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=dbname,
    )
    conn.autocommit = True
    return conn


def ensure_database():
    """Create the target database if it doesn't already exist."""
    print(f"Ensuring database '{DB_NAME}' exists ...")
    conn = connect("postgres")
    cur = conn.cursor()
    cur.execute("select 1 from pg_database where datname = %s;", (DB_NAME,))
    if cur.fetchone():
        print(f"  database '{DB_NAME}' already exists")
    else:
        cur.execute(f'create database "{DB_NAME}";')
        print(f"  created database '{DB_NAME}'")
    cur.close()
    conn.close()


def main():
    try:
        import psycopg2  # noqa: F401
    except ImportError:
        print("psycopg2 is not installed. Install it with:")
        print("  pip install psycopg2-binary")
        sys.exit(1)

    print(f"Connecting to PostgreSQL at {DB_HOST}:{DB_PORT} as {DB_USER} ...")
    try:
        ensure_database()
        conn = connect(DB_NAME)
        cur = conn.cursor()
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

    # 1. Drop existing tables (children first)
    print("Dropping existing tables (if any) ...")
    for table in reversed(TABLES):
        cur.execute(f"drop table if exists {table} cascade;")
        print(f"  dropped {table}")

    # 2. Create tables
    print("Creating tables ...")
    cur.execute(SCHEMA_SQL)
    print("  tables and constraints created")

    # 3. Insert sample data
    print("Inserting sample data ...")
    cur.execute(DATA_SQL)
    print("  sample data inserted")

    # 4. Verify row counts
    print("\nVerification — row counts:")
    for table in TABLES:
        cur.execute(f"select count(*) from {table};")
        count = cur.fetchone()[0]
        print(f"  {table:15s} {count} rows")

    cur.close()
    conn.close()
    print("\nDone! The sample database is ready.")


if __name__ == "__main__":
    main()
