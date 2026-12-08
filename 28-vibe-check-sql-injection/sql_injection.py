"""Vibe Check #8: "I logged in as admin without a password."

A tiny app on localhost with a login and a product search, backed by SQLite, in two versions:
  VULNERABLE  - builds SQL by pasting user input into the query string (f-strings)
  FIXED       - parameterized queries (the database treats input as data, never as SQL)

1,000 fake users, everything on 127.0.0.1.
Run:  python3 sql_injection.py
"""
import hashlib, json, random, sqlite3, threading, time, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

H = lambda p: hashlib.sha256(p.encode()).hexdigest()


def make_db():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, pw_hash TEXT, role TEXT)")
    db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL)")
    random.seed(8)
    db.execute("INSERT INTO users (email, pw_hash, role) VALUES (?, ?, 'admin')", ("admin@example.com", H(str(random.random()))))
    for i in range(999):
        db.execute("INSERT INTO users (email, pw_hash, role) VALUES (?, ?, 'user')", (f"user{i}@example.com", H(str(random.random()))))
    for n, p in (("Phone", 999), ("Headphones", 199), ("Charger", 25), ("Phone case", 15)):
        db.execute("INSERT INTO products (name, price) VALUES (?, ?)", (n, p))
    return db


class App:
    def __init__(self, fixed):
        self.fixed, self.db, self.lock = fixed, make_db(), threading.Lock()

    def login(self, email, pw):
        with self.lock:
            if self.fixed:
                row = self.db.execute("SELECT email, role FROM users WHERE email = ? AND pw_hash = ?", (email, H(pw))).fetchone()
            else:
                row = self.db.execute(f"SELECT email, role FROM users WHERE email = '{email}' AND pw_hash = '{H(pw)}'").fetchone()
        return (200, {"logged_in_as": row[0], "role": row[1]}) if row else (401, {"error": "wrong email or password"})

    def search(self, q):
        with self.lock:
            if self.fixed:
                rows = self.db.execute("SELECT name, price FROM products WHERE name LIKE ?", (f"%{q}%",)).fetchall()
            else:
                rows = self.db.execute(f"SELECT name, price FROM products WHERE name LIKE '%{q}%'").fetchall()
        return 200, {"results": rows}


def serve(app, port):
    class Hd(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
            try:
                if u.path == "/login":
                    code, out = app.login(q.get("email", ""), q.get("password", ""))
                else:
                    code, out = app.search(q.get("q", ""))
            except sqlite3.Error as e:
                code, out = 500, {"error": "database error"}
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), Hd)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def get(port, path, **params):
    url = f"http://127.0.0.1:{port}{path}?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


BYPASS = ["admin@example.com' --", "' OR '1'='1' --", "' OR 1=1 --", "admin@example.com'/*", "' OR 'a'='a' --",
          "x' OR email LIKE '%admin%' --", "' OR role='admin' --", "') OR ('1'='1' --"]
DUMP = "zzz' UNION SELECT email, pw_hash FROM users --"


def run(port, label):
    print(f"\n=== {label} ===")
    code, out = get(port, "/login", email="admin@example.com", password="wrong-password")
    print(f"  normal wrong password        -> HTTP {code} {out}")
    code, out = get(port, "/login", email="admin@example.com' --", password="anything")
    print(f"  email: admin@example.com' -- -> HTTP {code} {out}")
    ok = sum(1 for p in BYPASS if get(port, "/login", email=p, password="anything")[0] == 200)
    print(f"  {len(BYPASS)} classic login-bypass payloads: {ok} logged in")
    t0 = time.perf_counter(); code, out = get(port, "/search", q=DUMP); ms = (time.perf_counter() - t0) * 1000
    rows = out.get("results", [])
    leaked = [r for r in rows if "@" in str(r[0])]
    print(f"  search box: {DUMP!r}")
    print(f"    -> {len(rows)} rows back, {len(leaked)} are user emails + password hashes ({ms:.1f} ms)")
    if leaked:
        print(f"    e.g. {leaked[0][0]}  {leaked[0][1][:16]}...")
    code, out = get(port, "/search", q="phone")
    print(f"  normal search 'phone'        -> {out['results']}")
    return ok, len(leaked)


if __name__ == "__main__":
    s1, s2 = serve(App(False), 8781), serve(App(True), 8782)
    run(8781, "VULNERABLE: f-string SQL")
    run(8782, "FIXED: parameterized queries")
    s1.shutdown(); s2.shutdown()
