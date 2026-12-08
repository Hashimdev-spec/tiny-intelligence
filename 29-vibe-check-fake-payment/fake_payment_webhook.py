"""Vibe Check #9: "I got paid... without anyone paying."

A tiny shop on localhost with a payment webhook: the endpoint the payment provider calls
to say "this order was paid". Two versions:
  VULNERABLE  - believes any POST that says {"status": "paid"}
  FIXED       - checks an HMAC signature made with a secret only the provider and the shop know,
                rejects old timestamps (replays), checks the amount, and ignores duplicates

Fake orders, a fake provider and a fake secret. Everything on 127.0.0.1, no real money.
Run:  python3 fake_payment_webhook.py
"""
import hashlib, hmac, json, random, secrets, threading, time, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

SECRET = secrets.token_bytes(32)          # shared between the provider and the shop (never in the frontend)


def sign(body, ts, key=SECRET):
    return hmac.new(key, f"{ts}.".encode() + body, hashlib.sha256).hexdigest()


class Shop:
    def __init__(self, fixed):
        self.fixed, self.lock = fixed, threading.Lock()
        self.orders, self.seen, self.n = {}, set(), 0

    def new_order(self, amount):
        with self.lock:
            self.n += 1; oid = f"ord_{self.n}"
            self.orders[oid] = {"amount": amount, "status": "unpaid"}
            return oid

    def webhook(self, body, headers):
        try:
            ev = json.loads(body)
        except ValueError:
            return 400, {"error": "bad json"}
        if self.fixed:
            ts, sig = headers.get("X-Timestamp", ""), headers.get("X-Signature", "")
            if not ts.isdigit() or not hmac.compare_digest(sign(body, ts), sig):
                return 401, {"error": "bad signature"}
            if abs(time.time() - int(ts)) > 300:
                return 401, {"error": "too old (possible replay)"}
            if ev.get("event_id") in self.seen:
                return 200, {"msg": "already processed"}
        with self.lock:
            o = self.orders.get(ev.get("order_id"))
            if not o:
                return 404, {"error": "no such order"}
            if self.fixed and ev.get("amount") != o["amount"]:
                return 400, {"error": "amount mismatch"}
            if ev.get("status") == "paid":
                o["status"] = "PAID, shipping"
            self.seen.add(ev.get("event_id"))
        return 200, {"msg": "ok"}


def serve(shop, port):
    class Hd(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            code, out = shop.webhook(body, self.headers)
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), Hd)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def post(port, body, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/webhooks/payment", body, headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def forged(oid, amount):
    return json.dumps({"event_id": secrets.token_hex(8), "order_id": oid, "status": "paid", "amount": amount}).encode()


if __name__ == "__main__":
    vul, fix = Shop(False), Shop(True)
    s1, s2 = serve(vul, 8791), serve(fix, 8792)

    print("=== VULNERABLE: trusts any webhook ===")
    oid = vul.new_order(999)
    print(f"  order {oid}: $999 phone, status: {vul.orders[oid]['status']} (nobody paid)")
    t0 = time.perf_counter(); code, out = post(8791, forged(oid, 999)); ms = (time.perf_counter() - t0) * 1000
    print(f"  one forged POST (no signature) -> HTTP {code}; order status: {vul.orders[oid]['status']} ({ms:.1f} ms)")
    oid2 = vul.new_order(999); post(8791, forged(oid2, 1))
    print(f"  forged 'paid $1' for a $999 order -> {vul.orders[oid2]['status']}")
    ids = [vul.new_order(999) for _ in range(100)]
    t0 = time.perf_counter()
    for o in ids:
        post(8791, forged(o, 999))
    dt = time.perf_counter() - t0
    paid = sum(1 for o in ids if vul.orders[o]["status"].startswith("PAID"))
    print(f"  100 more fake orders: {paid} marked PAID in {dt:.2f} s, ${paid * 999:,} of phones shipped for $0")

    print("\n=== FIXED: signature + timestamp + amount + duplicate check ===")
    oid = fix.new_order(999)
    tests = []
    b = forged(oid, 999); tests.append(("no signature", b, {}))
    tests.append(("random signature", b, {"X-Timestamp": str(int(time.time())), "X-Signature": secrets.token_hex(32)}))
    ts = str(int(time.time())); tests.append(("signed with a guessed secret", b, {"X-Timestamp": ts, "X-Signature": sign(b, ts, b"my-secret")}))
    old = str(int(time.time()) - 600); tests.append(("real signature, 10 min old (replay)", b, {"X-Timestamp": old, "X-Signature": sign(b, old)}))
    b1 = forged(oid, 1); ts = str(int(time.time())); tests.append(("real signature, wrong amount", b1, {"X-Timestamp": ts, "X-Signature": sign(b1, ts)}))
    for name, body, hd in tests:
        code, out = post(8792, body, hd)
        print(f"  {name:38s} -> HTTP {code} {out}; order: {fix.orders[oid]['status']}")
    ts = str(int(time.time())); code, out = post(8792, b, {"X-Timestamp": ts, "X-Signature": sign(b, ts)})
    print(f"  {'REAL provider webhook':38s} -> HTTP {code} {out}; order: {fix.orders[oid]['status']}")

    random.seed(9); ok = 0
    ids = [fix.new_order(999) for _ in range(1000)]
    for o in ids:
        b = forged(o, random.choice([999, 1, 0]))
        ts = str(int(time.time()) - random.choice([0, 0, 600]))
        sig = random.choice([secrets.token_hex(32), sign(b, ts, secrets.token_bytes(32)), "", sign(b + b" ", ts)])
        post(8792, b, {"X-Timestamp": ts, "X-Signature": sig})
    ok = sum(1 for o in ids if fix.orders[o]["status"].startswith("PAID"))
    print(f"\n  1,000 forged webhooks (random/guessed/tampered signatures, replays): {ok} orders marked paid")
    s1.shutdown(); s2.shutdown()
