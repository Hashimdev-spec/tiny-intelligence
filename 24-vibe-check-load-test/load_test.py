"""Vibe Check #4: It works for 1 user. What about 1,000?

A social "feed" API (Python standard library + SQLite): 2,000 users, 20,000 posts.
QUICK version (works fine when YOU test it alone):
  - returns ALL posts every time (no pagination)
  - for every post, runs a separate query to get the author's name (the "N+1 queries" problem)
FIXED version:
  - returns 20 posts per page, with ONE query that JOINs the author names, using an index
Then I load-test both with more and more users at the same time. A request that takes over 5 s counts as failed.
"""
import json, os, random, sqlite3, statistics, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "feed.db")
MODE = {"fixed": False}
ACTIVE = {"n": 0}
_LOCK = threading.Lock()


def build():
    if os.path.exists(DB):
        os.remove(DB)
    rng = random.Random(1)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    con.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, text TEXT, created INTEGER)")
    con.executemany("INSERT INTO users VALUES (?, ?)", [(i, f"user{i}") for i in range(1, 2001)])
    con.executemany("INSERT INTO posts VALUES (?, ?, ?, ?)",
                    [(i, rng.randint(1, 2000), "Just shipped my app with AI! " * 2, i) for i in range(1, 20001)])
    con.commit(); con.close()


def feed_quick(con):
    posts = con.execute("SELECT id, user_id, text, created FROM posts ORDER BY created DESC").fetchall()
    out = []
    for pid, uid, text, created in posts:                                    # N+1: one extra query per post
        name = con.execute("SELECT name FROM users WHERE id = ?", (uid,)).fetchone()[0]
        out.append({"id": pid, "author": name, "text": text})
    return out


def feed_fixed(con, page=0):
    rows = con.execute("SELECT p.id, u.name, p.text FROM posts p JOIN users u ON u.id = p.user_id "
                       "ORDER BY p.created DESC LIMIT 20 OFFSET ?", (page * 20,)).fetchall()
    return [{"id": a, "author": b, "text": c} for a, b, c in rows]


class Server(ThreadingHTTPServer):
    daemon_threads = True
    def handle_error(self, request, client_address):
        pass


class API(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        with _LOCK:
            ACTIVE["n"] += 1
        try:
            self._serve()
        except (BrokenPipeError, ConnectionResetError):
            pass                                   # the user already gave up
        finally:
            with _LOCK:
                ACTIVE["n"] -= 1

    def _serve(self):
        con = sqlite3.connect(DB)
        body = json.dumps(feed_fixed(con) if MODE["fixed"] else feed_quick(con)).encode()
        con.close()
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)


def one_request(url, timeout=5.0):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            n = len(r.read())
        dt = time.perf_counter() - t
        return (dt if dt <= timeout else None), n
    except Exception:
        return None, 0


def load(url, users, duration=8.0):
    """`users` people refreshing the feed over and over for `duration` seconds"""
    end = time.time() + duration
    results = []
    lock = threading.Lock()
    def user():
        while time.time() < end:
            r = one_request(url)
            with lock:
                results.append(r)
    with ThreadPoolExecutor(users) as ex:
        for _ in range(users):
            ex.submit(user)
    ok = [r[0] for r in results if r[0] is not None]
    fail = len(results) - len(ok)
    avg = statistics.mean(ok) if ok else -0.001
    p95 = sorted(ok)[int(len(ok) * 0.95) - 1] if ok else -0.001
    size = next((r[1] for r in results if r[1]), 0)
    return len(results), fail, avg, p95, size


def serve_and_test(fixed, users):
    """one isolated run: fresh server process, so leftover work from a crashed test can't slow the next one"""
    MODE["fixed"] = fixed
    srv = Server(("127.0.0.1", 0), API)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return load(f"http://127.0.0.1:{srv.server_address[1]}/feed", users)


if __name__ == "__main__":
    import subprocess, sys
    if len(sys.argv) == 3:                     # child process: one test
        n, fail, avg, p95, size = serve_and_test(sys.argv[1] == "fixed", int(sys.argv[2]))
        print(json.dumps([n, fail, avg, p95, size])); os._exit(0)
    build()
    for fixed in (False, True):
        if fixed:
            con = sqlite3.connect(DB); con.execute("CREATE INDEX idx_created ON posts(created)"); con.commit(); con.close()
        print("\nFIXED version (20 per page, 1 JOIN query, index)" if fixed else "QUICK version (all posts, N+1 queries)")
        for users in (1, 10, 50, 100):
            out = subprocess.run([sys.executable, __file__, "fixed" if fixed else "quick", str(users)], capture_output=True, text=True)
            n, fail, avg, p95, size = json.loads(out.stdout.strip().splitlines()[-1])
            print(f"  {users:>3} users at once: {n:>6} requests, failed {fail / max(1, n):6.1%}, "
                  f"avg {avg * 1000:8.0f} ms, slowest 5% {p95 * 1000:8.0f} ms, response size {size / 1024:7.0f} KB")
    os.remove(DB)
