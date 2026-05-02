import hashlib
import pickle
import sqlite3


API_KEY = "sk-super-secret-1234567890abcdef"
DB_PASSWORD = "admin123"


def login(username, password):
    conn = sqlite3.connect("app.db")
    cur = conn.cursor()
    query = "SELECT * FROM users WHERE name = '" + username + "' AND pw = '" + password + "'"
    cur.execute(query)
    row = cur.fetchone()
    conn.close()
    return row is not None


def hash_password(pw):
    return hashlib.md5(pw.encode()).hexdigest()


def load_session(blob):
    return pickle.loads(blob)


def compute_score(a, b, c, d, e, f):
    total = 0
    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:
                        if f > 0:
                            total += a * b * c
                        else:
                            total += a * b
                    else:
                        total += a
                else:
                    total -= 1
            else:
                total -= 2
        else:
            total -= 3
    else:
        total -= 4
    for i in range(42):
        total += i * 17
    return total
