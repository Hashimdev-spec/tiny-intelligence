"""Vibe Check #6: "I bought a $999 phone for $1 on my own app."

A tiny shop on localhost, in two versions:
  VULNERABLE  - the checkout trusts the cart the browser sends (including the PRICE)
  FIXED       - the server looks up prices itself and validates quantities

Everything runs on 127.0.0.1 with fake products and a fake card. No real payments.
Run:  python3 price_tampering.py
"""
import json, random, threading, time, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PRODUCTS = {
    "phone": {"name": "Phone", "price": 999.00},
    "headphones": {"name": "Headphones", "price": 199.00},
    "charger": {"name": "Charger", "price": 25.00},
    "case": {"name": "Phone case", "price": 15.00},
}


class Shop:
    def __init__(self, fixed, stock_phones=50):
        self.fixed, self.lock = fixed, threading.Lock()
        self.stock = {"phone": stock_phones, "headphones": 200, "charger": 500, "case": 500}
        self.orders = []          # (charged, list_value)

    def checkout(self, cart):
        items = cart.get("items")
        if not isinstance(items, list) or not items:
            return 400, {"error": "empty cart"}
        total, value = 0.0, 0.0
        for it in items:
            pid = it.get("id")
            if pid not in PRODUCTS:
                return 400, {"error": "unknown product"}
            qty = it.get("qty")
            if self.fixed:
                # FIX: price comes from OUR database, quantity must be a sane whole number
                if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= 10:
                    return 400, {"error": "bad quantity"}
                price = PRODUCTS[pid]["price"]
            else:
                # BUG: whatever the browser says the price and quantity are, we believe it
                price = float(it.get("price", PRODUCTS[pid]["price"]))
                qty = int(qty)
            total += price * qty
            value += PRODUCTS[pid]["price"] * max(qty, 0)
        if self.fixed and total <= 0:
            return 400, {"error": "bad total"}
        with self.lock:
            for it in items:
                if it["qty"] > 0 and self.stock[it["id"]] < it["qty"]:
                    return 409, {"error": "sold out"}
            for it in items:
                self.stock[it["id"]] -= int(it["qty"])
            self.orders.append((round(total, 2), round(value, 2)))
        return 200, {"charged": round(total, 2), "status": "paid, shipping"}


def serve(shop, port):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            try:
                code, out = shop.checkout(json.loads(body))
            except Exception:
                code, out = 400, {"error": "bad request"}
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    ThreadingHTTPServer.request_queue_size = 128
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def post(port, cart):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/checkout", json.dumps(cart).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def attacks(port, label):
    print(f"\n=== {label} ===")
    tests = [
        ("normal customer", {"items": [{"id": "phone", "qty": 1, "price": 999.00}]}),
        ("price changed to $1", {"items": [{"id": "phone", "qty": 1, "price": 1.00}]}),
        ("price changed to $0", {"items": [{"id": "phone", "qty": 1, "price": 0}]}),
        ("negative quantity", {"items": [{"id": "phone", "qty": 1, "price": 999.00},
                                         {"id": "case", "qty": -66, "price": 15.00}]}),
    ]
    res = {}
    for name, cart in tests:
        t0 = time.perf_counter(); code, out = post(port, cart); ms = (time.perf_counter() - t0) * 1000
        res[name] = (code, out)
        print(f"  {name:22s} -> HTTP {code}  {out}  ({ms:.1f} ms)")
    return res


def bot_run(port, shop, n_bots=200, workers=8):
    """200 bot attempts (8 at a time) to buy a phone for $1 each"""
    from concurrent.futures import ThreadPoolExecutor

    def bot(_):
        try:
            return post(port, {"items": [{"id": "phone", "qty": 1, "price": 1.00}]})[0] == 200
        except OSError:
            return False
    t0 = time.perf_counter()
    with ThreadPoolExecutor(workers) as ex:
        got = sum(ex.map(bot, range(n_bots)))
    return got, time.perf_counter() - t0


def fuzz(port, n=1000):
    random.seed(26)
    bad_accepted = good = 0
    weird = [0, -1, -66, 0.5, 1e9, "1", True, None, 999999]
    for _ in range(n):
        pid = random.choice(list(PRODUCTS))
        cart = {"items": [{"id": pid, "qty": random.choice(weird + [1, 2]), "price": random.choice([0, 1, -5, 0.01, 999])}]}
        code, out = post(port, cart)
        if code == 200:
            honest = PRODUCTS[pid]["price"] * cart["items"][0]["qty"]
            if abs(out["charged"] - honest) > 0.001:
                bad_accepted += 1
            else:
                good += 1
    return bad_accepted, good


if __name__ == "__main__":
    vul, fix = Shop(fixed=False), Shop(fixed=True)
    s1, s2 = serve(vul, 8761), serve(fix, 8762)
    attacks(8761, "VULNERABLE: checkout trusts the browser")

    vul2 = Shop(fixed=False, stock_phones=50); s3 = serve(vul2, 8763)
    sold, dt = bot_run(8763, vul2)
    charged = sum(o[0] for o in vul2.orders); value = sum(o[1] for o in vul2.orders)
    print(f"\n  200 bots, $1 phones: {sold} phones sold in {dt:.2f} s, charged ${charged:,.2f}, "
          f"worth ${value:,.2f}, lost ${value - charged:,.2f}, stock left {vul2.stock['phone']}")

    attacks(8762, "FIXED: server decides the price")
    bad, good = fuzz(8762)
    print(f"\n  fuzz: 1,000 tampered carts -> {bad} accepted at a wrong price, {good} accepted at the correct price, "
          f"{1000 - bad - good} rejected")
    for s in (s1, s2, s3):
        s.shutdown()
