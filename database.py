# all the database stuff for spendwise
# uses sqlite so everything is saved in a file

import sqlite3
import os
import hashlib
import datetime
import math

conn = None

starters = ["Food", "Housing", "Transport", "Entertainment", "Education",
                     "Health", "Salary", "Other"]


class Problem(Exception):
    # this gets raised when the user types something wrong
    pass


def connect(path):
    global conn
    if path != ":memory:":
        folder = os.path.dirname(path)
        if folder != "":
            os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
        pw TEXT NOT NULL,
        role TEXT NOT NULL)""")

    conn.execute("""CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        cap REAL NOT NULL DEFAULT 0)""")

    conn.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        cid INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
        date TEXT NOT NULL,
        amount REAL NOT NULL,
        kind TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '')""")
    conn.commit()

    # first time running, add some categories so the user can start right away
    count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if count == 0:
        for name in starters:
            conn.execute("INSERT INTO categories (name, cap) VALUES (?, 0)", (name,))
        conn.commit()


# passwords

def hashpw(password):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200000)
    return salt.hex() + "$" + h.hex()


def checkpw(password, stored):
    parts = stored.split("$")
    if len(parts) != 2:
        return False
    try:
        salt = bytes.fromhex(parts[0])
    except ValueError:
        return False
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200000)
    return h.hex() == parts[1]


# users

def numusers():
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def newuser(username, password):
    username = username.strip()
    if len(username) < 3 or len(username) > 30:
        raise Problem("Username must be 3 to 30 characters.")
    if len(password) < 6:
        raise Problem("Password must be at least 6 characters.")
    # the first person to make an account is the admin
    if numusers() == 0:
        role = "admin"
    else:
        role = "user"
    try:
        conn.execute("INSERT INTO users (username, pw, role) VALUES (?, ?, ?)",
                     (username, hashpw(password), role))
        conn.commit()
    except sqlite3.IntegrityError:
        raise Problem("Username " + username + " is taken.")
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def login(username, password):
    user = conn.execute("SELECT * FROM users WHERE username = ?",
                        (username.strip(),)).fetchone()
    if user is None or not checkpw(password, user["pw"]):
        raise Problem("Incorrect username or password.")
    return user


# categories

def getallc(search=""):
    return conn.execute("SELECT * FROM categories WHERE name LIKE ? ORDER BY name COLLATE NOCASE",
                        ("%" + search + "%",)).fetchall()


def getc(cid):
    row = conn.execute("SELECT * FROM categories WHERE id = ?", (cid,)).fetchone()
    if row is None:
        raise Problem("Category not found.")
    return row


def checkc(name, limit):
    name = str(name).strip()
    if name == "":
        raise Problem("Category name is required.")
    if len(name) > 30:
        raise Problem("Name must be at most 30 characters.")
    limit = str(limit).strip()
    if limit == "":
        limit = "0"
    try:
        limit = float(limit)
    except ValueError:
        raise Problem("Monthly limit must be a number.")
    if math.isnan(limit) or math.isinf(limit):
        raise Problem("Monthly limit must be a number.")
    if limit < 0 or limit > 1000000000:
        raise Problem("Monthly limit must be zero or a positive amount.")
    return name, round(limit, 2)


def addc(name, limit="0"):
    name, limit = checkc(name, limit)
    try:
        conn.execute("INSERT INTO categories (name, cap) VALUES (?, ?)", (name, limit))
        conn.commit()
    except sqlite3.IntegrityError:
        raise Problem("Category " + name + " already exists.")


def editc(cid, name, limit="0"):
    name, limit = checkc(name, limit)
    try:
        cur = conn.execute("UPDATE categories SET name = ?, cap = ? WHERE id = ?",
                              (name, limit, cid))
        conn.commit()
    except sqlite3.IntegrityError:
        raise Problem("Category " + name + " already exists.")
    if cur.rowcount == 0:
        raise Problem("Category not found.")


def delc(cid):
    try:
        cur = conn.execute("DELETE FROM categories WHERE id = ?", (cid,))
        conn.commit()
    except sqlite3.IntegrityError:
        raise Problem("This category has transactions and cannot be deleted.")
    if cur.rowcount == 0:
        raise Problem("Category not found.")


# transactions

def checkt(date, amount, kind, cid, desc):
    try:
        day = datetime.date.fromisoformat(str(date).strip())
    except ValueError:
        raise Problem("Date must be a date as YYYY-MM-DD.")
    try:
        amount = float(str(amount).strip())
    except ValueError:
        raise Problem("Amount must be a number.")
    if math.isnan(amount) or math.isinf(amount):
        raise Problem("Amount must be a number.")
    amount = round(amount, 2)
    if amount <= 0 or amount > 1000000000:
        raise Problem("Amount must be greater than zero.")
    if kind != "Expense" and kind != "Income":
        raise Problem("Choose Expense or Income.")
    if cid is None:
        raise Problem("Choose a category.")
    desc = str(desc).strip()
    if len(desc) > 100:
        raise Problem("Description must be at most 100 characters.")
    getc(cid)  # makes sure the category is real
    return day.isoformat(), amount, kind, cid, desc


def getallt(uid, search=""):
    s = "%" + search + "%"
    return conn.execute(
        "SELECT t.*, c.name AS cname FROM transactions t "
        "JOIN categories c ON c.id = t.cid "
        "WHERE t.uid = ? AND (c.name LIKE ? OR t.description LIKE ? "
        "OR t.date LIKE ? OR t.kind LIKE ?) "
        "ORDER BY t.date DESC, t.id DESC", (uid, s, s, s, s)).fetchall()


def gett(tid, uid):
    row = conn.execute("SELECT * FROM transactions WHERE id = ? AND uid = ?",
                       (tid, uid)).fetchone()
    if row is None:
        raise Problem("Transaction not found.")
    return row


def addt(uid, date, amount, kind, cid, desc=""):
    date, amount, kind, cid, desc = checkt(
        date, amount, kind, cid, desc)
    cur = conn.execute(
        "INSERT INTO transactions (uid, cid, date, amount, kind, description) "
        "VALUES (?, ?, ?, ?, ?, ?)", (uid, cid, date, amount, kind, desc))
    conn.commit()
    return gett(cur.lastrowid, uid)


def editt(tid, uid, date, amount, kind, cid, desc=""):
    gett(tid, uid)  # error if its not theirs
    date, amount, kind, cid, desc = checkt(
        date, amount, kind, cid, desc)
    conn.execute(
        "UPDATE transactions SET cid = ?, date = ?, amount = ?, kind = ?, description = ? "
        "WHERE id = ? AND uid = ?",
        (cid, date, amount, kind, desc, tid, uid))
    conn.commit()
    return gett(tid, uid)


def delt(tid, uid):
    cur = conn.execute("DELETE FROM transactions WHERE id = ? AND uid = ?",
                          (tid, uid))
    conn.commit()
    if cur.rowcount == 0:
        raise Problem("Transaction not found.")


def warning(t):
    # returns a message if this expense put the category over its limit
    if t["kind"] != "Expense":
        return None
    c = getc(t["cid"])
    limit = c["cap"]
    if limit <= 0:
        return None
    month = t["date"][:7]
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE uid = ? AND cid = ? "
        "AND kind = 'Expense' AND substr(date, 1, 7) = ?",
        (t["uid"], t["cid"], month)).fetchone()[0]
    if spent <= limit:
        return None
    return (c["name"] + " spending for " + month + " is $" + format(spent, ",.2f")
            + ", over the $" + format(limit, ",.2f") + " limit.")
