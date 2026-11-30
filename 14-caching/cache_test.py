"""Dayo Tries #14: I built a cache and made my app way faster.

A real SQLite database: 5,000 products and 1,000,000 reviews.
Opening a product page = "average rating + number of reviews" = a real query that scans the reviews table.
Traffic is realistic: a few products are VERY popular, most are rarely opened (Zipf distribution).
Then I put a tiny LRU cache (written from scratch) in front of the database.
"""
import os, random, sqlite3, time
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "shop.db")
N_PRODUCTS, N_REVIEWS = 5_000, 1_000_000


def build_db():
    if os.path.exists(DB):
        return
    rng = random.Random(0)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE reviews (product_id INTEGER, rating INTEGER)")
    con.executemany("INSERT INTO reviews VALUES (?, ?)",
                    ((rng.randrange(N_PRODUCTS), rng.randint(1, 5)) for _ in range(N_REVIEWS)))
    con.commit(); con.close()


def product_page(con, pid):
    """the 'slow' work: no index, so the database scans all 1,000,000 reviews"""
    return con.execute("SELECT AVG(rating), COUNT(*) FROM reviews WHERE product_id = ?", (pid,)).fetchone()


class LRUCache:
    """keep the N most recently used answers; throw out the least recently used one when full"""
    def __init__(self, size, ttl=None):
        self.size, self.ttl, self.data = size, ttl, OrderedDict()
        self.hits = self.misses = 0

    def get(self, key, now):
        if key in self.data:
            value, saved_at = self.data[key]
            if self.ttl is None or now - saved_at < self.ttl:
                self.data.move_to_end(key); self.hits += 1
                return value
        self.misses += 1
        return None

    def put(self, key, value, now):
        self.data[key] = (value, now); self.data.move_to_end(key)
        if len(self.data) > self.size:
            self.data.popitem(last=False)


def traffic(n, seed=1, s=1.1):
    """Zipf: product #1 is opened most, #2 half as often, ... (like real shops)"""
    rng = random.Random(seed)
    weights = [1 / (k + 1) ** s for k in range(N_PRODUCTS)]
    ids = list(range(N_PRODUCTS)); rng.shuffle(ids)
    return [ids[k] for k in rng.choices(range(N_PRODUCTS), weights, k=n)]


def run(requests, cache_size=None):
    con = sqlite3.connect(DB)
    cache = LRUCache(cache_size) if cache_size else None
    t0 = time.perf_counter()
    for pid in requests:
        if cache:
            v = cache.get(pid, 0)
            if v is None:
                cache.put(pid, product_page(con, pid), 0)
        else:
            product_page(con, pid)
    total = time.perf_counter() - t0
    con.close()
    return total, (cache.hits / len(requests) if cache else 0.0)


def stale_demo():
    """the catch: the cache doesn't know when the database changes"""
    con = sqlite3.connect(DB)
    cache = LRUCache(100, ttl=60)            # answers live for 60 "seconds"
    pid = 42
    first = cache.get(pid, 0) or product_page(con, pid); cache.put(pid, first, 0)
    con.executemany("INSERT INTO reviews VALUES (?, 1)", [(pid,)] * 500)       # 500 angry 1-star reviews arrive
    shown = cache.get(pid, 10)               # 10 seconds later, user opens the page
    truth = product_page(con, pid)
    later = cache.get(pid, 61) or product_page(con, pid)                         # after TTL expires
    con.rollback(); con.close()
    return first, shown, truth, later


if __name__ == "__main__":
    build_db()
    reqs = traffic(2_000)
    con = sqlite3.connect(DB)
    t = time.perf_counter(); product_page(con, reqs[0]); one = time.perf_counter() - t; con.close()
    print(f"One product page straight from the database: {one * 1000:.1f} ms")
    base, _ = run(reqs)
    print(f"2,000 page views, no cache:            {base:6.2f} s")
    for size in (50, 500):
        tot, hit = run(reqs, size)
        print(f"2,000 page views, cache of {size:3d} items ({size / N_PRODUCTS:4.0%} of products): {tot:6.2f} s"
              f"  | hit rate {hit:5.1%} | {base / tot:4.1f}x faster")
    con = sqlite3.connect(DB); c = LRUCache(500); c.put(1, (4.2, 200), 0)
    t = time.perf_counter()
    for _ in range(100_000):
        c.get(1, 0)
    print(f"One cache hit: {(time.perf_counter() - t) / 100_000 * 1e6:.2f} microseconds")
    first, shown, truth, later = stale_demo()
    print(f"\nStale data: rating before {first[0]:.2f} ({first[1]} reviews) | 500 one-star reviews arrive")
    print(f"  cache shows {shown[0]:.2f} ({shown[1]} reviews) but the truth is {truth[0]:.2f} ({truth[1]} reviews)")
    print(f"  after the 60 s TTL expires the page shows {later[0]:.2f} ({later[1]} reviews)")
