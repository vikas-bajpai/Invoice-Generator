~"""
database.py
------------
Handles all SQLite database operations for the Invoice Generator.

Tables:
    customers        -> stores customer details
    invoices         -> stores invoice header info (linked to a customer)
    invoice_items     -> stores line items for each invoice
"""

import sqlite3
import os
import hashlib

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "invoices.db")


def _hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection():
    """Create and return a new SQLite connection with foreign keys enabled."""
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not already exist. Call once at app startup."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    # Create a default admin account on first run: admin / admin123
    cur.execute("SELECT COUNT(*) as cnt FROM users")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", _hash_password("admin123")),
        )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            email       TEXT,
            phone       TEXT,
            address     TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_no    TEXT UNIQUE NOT NULL,
            customer_id   INTEGER NOT NULL,
            date          TEXT NOT NULL,
            tax_percent   REAL DEFAULT 0,
            discount      REAL DEFAULT 0,
            total         REAL NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS invoice_items (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id    INTEGER NOT NULL,
            description   TEXT NOT NULL,
            quantity      REAL NOT NULL,
            unit_price    REAL NOT NULL,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id)
        )
    """)

    conn.commit()
    conn.close()


# ---------- Customer operations ----------

def add_customer(name, email, phone, address):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO customers (name, email, phone, address) VALUES (?, ?, ?, ?)",
        (name, email, phone, address),
    )
    conn.commit()
    customer_id = cur.lastrowid
    conn.close()
    return customer_id


def get_all_customers():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    conn.close()
    return rows


def get_customer(customer_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    conn.close()
    return row


# ---------- Invoice operations ----------

def generate_invoice_number():
    """Generate the next invoice number like INV-0001."""
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) as cnt FROM invoices").fetchone()
    conn.close()
    next_id = row["cnt"] + 1
    return f"INV-{next_id:04d}"


def save_invoice(invoice_no, customer_id, date, tax_percent, discount, total, items):
    """
    Save an invoice and its line items.
    items: list of tuples (description, quantity, unit_price)
    Returns the new invoice id.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO invoices
           (invoice_no, customer_id, date, tax_percent, discount, total)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (invoice_no, customer_id, date, tax_percent, discount, total),
    )
    invoice_id = cur.lastrowid

    for description, qty, unit_price in items:
        cur.execute(
            """INSERT INTO invoice_items (invoice_id, description, quantity, unit_price)
               VALUES (?, ?, ?, ?)""",
            (invoice_id, description, qty, unit_price),
        )

    conn.commit()
    conn.close()
    return invoice_id


def get_all_invoices():
    """Return all invoices joined with customer name, most recent first."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT invoices.*, customers.name as customer_name
        FROM invoices
        JOIN customers ON invoices.customer_id = customers.id
        ORDER BY invoices.id DESC
    """).fetchall()
    conn.close()
    return rows


def get_invoice_items(invoice_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM invoice_items WHERE invoice_id = ?", (invoice_id,)
    ).fetchall()
    conn.close()
    return rows


def get_invoice_by_id(invoice_id):
    conn = get_connection()
    row = conn.execute("""
        SELECT invoices.*, customers.name as customer_name, customers.email,
               customers.phone, customers.address
        FROM invoices
        JOIN customers ON invoices.customer_id = customers.id
        WHERE invoices.id = ?
    """, (invoice_id,)).fetchone()
    conn.close()
    return row


def delete_invoice(invoice_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM invoice_items WHERE invoice_id = ?", (invoice_id,))
    cur.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
    conn.commit()
    conn.close()


# ---------- User / auth operations ----------

def verify_login(username, password):
    """Return True if username/password match a stored user."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    if row is None:
        return False
    return row["password_hash"] == _hash_password(password)


def add_user(username, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, _hash_password(password)),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def change_password(username, new_password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET password_hash = ? WHERE username = ?",
        (_hash_password(new_password), username),
    )
    conn.commit()
    updated = cur.rowcount > 0
    conn.close()
    return updated
