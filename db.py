import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).with_name("shopsaathi.db")

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            phone TEXT DEFAULT ''
        )""")
        con.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT NOT NULL,
            item TEXT DEFAULT '',
            quantity REAL DEFAULT 1,
            amount REAL NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('credit','payment')),
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

def add_customer(name, phone=""):
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO customers(name, phone) VALUES(?,?)", (name, phone))

def save_transactions(records):
    with connect() as con:
        for r in records:
            name = str(r.get("customer", "")).strip()
            amount = float(r.get("amount", 0) or 0)
            tx_type = str(r.get("type", "credit")).lower().strip()
            if not name or amount <= 0 or tx_type not in ("credit", "payment"):
                continue
            con.execute("INSERT OR IGNORE INTO customers(name) VALUES(?)", (name,))
            con.execute("""
                INSERT INTO transactions(customer,item,quantity,amount,type,notes)
                VALUES(?,?,?,?,?,?)
            """, (name, str(r.get("item","")), float(r.get("quantity",1) or 1),
                  amount, tx_type, str(r.get("notes",""))))

def get_transactions():
    with connect() as con:
        return pd.read_sql_query("SELECT * FROM transactions ORDER BY id DESC", con)

def get_customers():
    with connect() as con:
        return pd.read_sql_query("SELECT * FROM customers ORDER BY name", con)

def get_customer_history(name):
    with connect() as con:
        return pd.read_sql_query(
            "SELECT * FROM transactions WHERE customer=? ORDER BY id DESC", con, params=(name,)
        )

def get_customer_balance(name):
    hist = get_customer_history(name)
    if hist.empty:
        return 0.0
    credit = hist.loc[hist["type"] == "credit", "amount"].sum()
    payment = hist.loc[hist["type"] == "payment", "amount"].sum()
    return float(credit - payment)

def get_summary():
    tx = get_transactions()
    customers = len(get_customers())
    if tx.empty:
        return {"customers":customers,"credit":0.0,"payments":0.0,"pending":0.0}
    credit = float(tx.loc[tx["type"]=="credit","amount"].sum())
    payments = float(tx.loc[tx["type"]=="payment","amount"].sum())
    return {"customers":customers,"credit":credit,"payments":payments,"pending":credit-payments}
