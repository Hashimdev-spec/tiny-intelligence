"""Vibe Check #3: AI deleted my database.

A live shop database (SQLite): 5,000 customers and their orders. 50 of the customers are TEST accounts (@test.com).
The request: "remove the test accounts".
The quick, AI-style query: DELETE FROM customers WHERE email LIKE '%test%'
...which also matches real customers like testimony.okafor@gmail.com (Testimony is a common Nigerian name).

Then: what can you recover with no backup, with a backup, and what if you'd tried it on a copy first?
All data is randomly generated.
"""
import os, random, shutil, sqlite3, time

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE, BACKUP, STAGING = (os.path.join(HERE, f) for f in ("live.db", "backup_midnight.db", "staging.db"))
FIRST = ["Aisha", "Chinedu", "Fatima", "Tunde", "Ngozi", "Musa", "Kemi", "Emeka", "Zainab", "Segun", "Halima", "Obinna",
         "Amaka", "Yusuf", "Bola", "Ifeanyi", "Hauwa", "Funke", "Ibrahim", "Testimony", "Blessing", "Precious", "Godwin"]
LAST = ["Bello", "Okafor", "Adeyemi", "Abubakar", "Eze", "Ogunleye", "Danjuma", "Nwosu", "Lawal", "Okeke"]
BAD_QUERY = "DELETE FROM customers WHERE email LIKE '%test%'"
GOOD_QUERY = "DELETE FROM customers WHERE email LIKE '%@test.com'"


def build():
    for f in (LIVE, BACKUP, STAGING):
        if os.path.exists(f):
            os.remove(f)
    rng = random.Random(3)
    con = sqlite3.connect(LIVE)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id) ON DELETE CASCADE, amount INTEGER)")
    rows = []
    for i in range(1, 5001):
        if i <= 50:
            rows.append((i, f"Test User {i}", f"qa{i}@test.com"))
        else:
            f, l = rng.choice(FIRST), rng.choice(LAST)
            sep = rng.choice([".", "_", ""])
            rows.append((i, f"{f} {l}", f"{f.lower()}{sep}{l.lower()}{rng.randint(1, 99)}@{rng.choice(['gmail.com', 'yahoo.com', 'outlook.com'])}"))
    con.executemany("INSERT INTO customers VALUES (?, ?, ?)", rows)
    orders = [(None, rng.randint(51, 5000), rng.randrange(2_000, 150_000, 500)) for _ in range(12_000)]
    con.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
    con.commit()
    # midnight backup
    b = sqlite3.connect(BACKUP); con.backup(b); b.close()
    # the day goes on: new customers and orders after the backup
    con.executemany("INSERT INTO orders VALUES (?, ?, ?)", [(None, rng.randint(51, 5000), rng.randrange(2_000, 150_000, 500)) for _ in range(240)])
    con.commit(); con.close()


def stats(path):
    con = sqlite3.connect(path)
    c = con.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    o, s = con.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM orders").fetchone()
    con.close()
    return c, o, s


def run(path, query):
    con = sqlite3.connect(path); con.execute("PRAGMA foreign_keys = ON")
    cur = con.execute(query); n = cur.rowcount
    con.commit(); con.close()
    return n


if __name__ == "__main__":
    build()
    c0, o0, s0 = stats(LIVE)
    print(f"LIVE before: {c0:,} customers, {o0:,} orders (NGN {s0:,})")
    con = sqlite3.connect(LIVE)
    real_with_test = con.execute("SELECT COUNT(*) FROM customers WHERE email LIKE '%test%' AND email NOT LIKE '%@test.com'").fetchone()[0]
    print(f"Real customers whose email contains 'test' (Testimony, ...): {real_with_test}")
    con.close()

    # 1. what SHOULD have happened: try it on a copy first
    shutil.copy(LIVE, STAGING)
    n = run(STAGING, BAD_QUERY)
    print(f"\n[STAGING COPY] quick query would delete {n} customers (we expected 50) -> STOP, something is wrong")
    shutil.copy(LIVE, STAGING)
    n = run(STAGING, GOOD_QUERY)
    print(f"[STAGING COPY] fixed query deletes {n} customers -> matches expectation")

    # 2. what the quick version did: ran it straight on LIVE
    n = run(LIVE, BAD_QUERY)
    c1, o1, s1 = stats(LIVE)
    print(f"\n[LIVE] quick query deleted {n} customers. Orders lost with them (cascade): {o0 - o1:,} worth NGN {s0 - s1:,}")
    print(f"       Real customers gone: {n - 50}.  With NO backup, recovered: 0")

    # 3. restore from the midnight backup
    t = time.perf_counter()
    shutil.copy(BACKUP, LIVE)
    rest = time.perf_counter() - t
    c2, o2, s2 = stats(LIVE)
    print(f"\n[RESTORE] from midnight backup in {rest * 1000:.0f} ms -> {c2:,} customers, {o2:,} orders back")
    print(f"          but the {o0 - o2} orders placed AFTER midnight are still gone -> back up often")
    for f in (LIVE, BACKUP, STAGING):
        os.remove(f)
