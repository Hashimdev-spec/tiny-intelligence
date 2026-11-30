"""Dayo Tries #15: Why databases need indexes.

Same shop as #14: SQLite, 5,000 products, 1,000,000 reviews.
Without an index, finding one product's reviews means reading ALL 1,000,000 rows.
An index is like the index at the back of a textbook: a sorted list that tells you exactly where to look.
"""
import os, random, shutil, sqlite3, time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "shop_index.db")
N_PRODUCTS, N_REVIEWS = 5_000, 1_000_000


def build_db():
    if os.path.exists(DB):
        os.remove(DB)
    rng = random.Random(0)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE reviews (product_id INTEGER, rating INTEGER)")
    con.executemany("INSERT INTO reviews VALUES (?, ?)",
                    ((rng.randrange(N_PRODUCTS), rng.randint(1, 5)) for _ in range(N_REVIEWS)))
    con.commit(); con.close()


def page(con, pid):
    return con.execute("SELECT AVG(rating), COUNT(*) FROM reviews WHERE product_id = ?", (pid,)).fetchone()


def avg_query_ms(con, n):
    rng = random.Random(5)
    t = time.perf_counter()
    for _ in range(n):
        page(con, rng.randrange(N_PRODUCTS))
    return (time.perf_counter() - t) / n * 1000


def traffic(n, seed=1, s=1.1):                        # same popular-products traffic as #14
    rng = random.Random(seed)
    weights = [1 / (k + 1) ** s for k in range(N_PRODUCTS)]
    ids = list(range(N_PRODUCTS)); rng.shuffle(ids)
    return [ids[k] for k in rng.choices(range(N_PRODUCTS), weights, k=n)]


def insert_time(con, n=100_000):
    rng = random.Random(9)
    rows = [(rng.randrange(N_PRODUCTS), rng.randint(1, 5)) for _ in range(n)]
    t = time.perf_counter()
    con.executemany("INSERT INTO reviews VALUES (?, ?)", rows); con.commit()
    return time.perf_counter() - t


def rows_read(con, pid):
    plan = con.execute("EXPLAIN QUERY PLAN SELECT AVG(rating) FROM reviews WHERE product_id = ?", (pid,)).fetchall()
    return plan[0][-1]


if __name__ == "__main__":
    build_db()
    con = sqlite3.connect(DB)
    size0 = os.path.getsize(DB)
    print("Query plan WITHOUT index:", rows_read(con, 42))
    slow = avg_query_ms(con, 30)
    print(f"One product page WITHOUT index: {slow:8.3f} ms")
    reqs = traffic(2_000)
    t = time.perf_counter()
    for p in reqs:
        page(con, p)
    pv_slow = time.perf_counter() - t
    print(f"2,000 page views WITHOUT index: {pv_slow:8.2f} s")
    ins_slow = insert_time(con)
    print(f"Insert 100,000 new reviews WITHOUT index: {ins_slow:.3f} s")

    t = time.perf_counter()
    con.execute("CREATE INDEX idx_product ON reviews(product_id)"); con.commit()
    build = time.perf_counter() - t
    size1 = os.path.getsize(DB)
    print(f"\nBuilding the index took {build:.2f} s; database grew from {size0 / 1e6:.1f} MB to {size1 / 1e6:.1f} MB")
    print("Query plan WITH index:", rows_read(con, 42))
    fast = avg_query_ms(con, 2000)
    print(f"One product page WITH index: {fast:8.3f} ms  ({slow / fast:,.0f}x faster)")
    t = time.perf_counter()
    for p in reqs:
        page(con, p)
    pv_fast = time.perf_counter() - t
    print(f"2,000 page views WITH index: {pv_fast:8.2f} s  ({pv_slow / pv_fast:,.0f}x faster)")
    ins_fast = insert_time(con)
    print(f"Insert 100,000 new reviews WITH index: {ins_fast:.3f} s  ({ins_fast / ins_slow:.1f}x slower)")
    con.close(); os.remove(DB)
