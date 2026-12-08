"""Vibe Check #10: "A stranger can run up your AI bill."

Your app has an AI feature. The API key is safely on the server (good!), but the endpoint
that calls the AI is open to anyone. Two versions of that endpoint on localhost:
  VULNERABLE  - no login, no limits, the request decides how long the answer can be (up to the
                model maximum, 8,192 tokens in this example)
  FIXED       - login required, 20 requests per user per day, answers capped at 500 tokens,
                prompts capped at 2,000 tokens, and a hard $5/day budget for the whole app

The "AI" is a fake that only counts tokens; nothing is sent anywhere.
Prices are EXAMPLE prices: $3 per million input tokens, $15 per million output tokens.
Run:  python3 ai_bill.py
"""
import json, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

IN_PRICE, OUT_PRICE = 3 / 1e6, 15 / 1e6
TOKENS = lambda text: max(1, int(len(text.split()) * 1.3))      # rough words-to-tokens estimate


class AIEndpoint:
    def __init__(self, fixed):
        self.fixed, self.lock = fixed, threading.Lock()
        self.spend, self.calls, self.used = 0.0, 0, {}
        self.sessions = {"tok_alice": "alice"}            # one real signed-in user

    def chat(self, body, auth):
        prompt = str(body.get("prompt", ""))
        tin, tout = TOKENS(prompt), min(int(body.get("max_tokens", 4096)), 8192)   # 8,192 = example model maximum
        if self.fixed:
            user = self.sessions.get(auth)
            if not user:
                return 401, {"error": "log in first"}
            if tin > 2000:
                return 413, {"error": "prompt too long"}
            tout = min(max(tout, 1), 500)
            with self.lock:
                if self.used.get(user, 0) >= 20:
                    return 429, {"error": "daily limit reached"}
                cost = tin * IN_PRICE + tout * OUT_PRICE
                if self.spend + cost > 5.00:
                    return 503, {"error": "AI budget for today is used up"}
                self.used[user] = self.used.get(user, 0) + 1
        cost = tin * IN_PRICE + tout * OUT_PRICE          # the fake model always writes the max length
        with self.lock:
            self.spend += cost; self.calls += 1
        return 200, {"reply": "...", "tokens_in": tin, "tokens_out": tout}


def serve(ep, port):
    class Hd(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            code, out = ep.chat(body, self.headers.get("Authorization", "").replace("Bearer ", ""))
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    ThreadingHTTPServer.request_queue_size = 128
    srv = ThreadingHTTPServer(("127.0.0.1", port), Hd)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def post(port, body, token=""):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/chat", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except OSError:
        return 0


LONG = "write the longest possible essay about everything " * 1500        # ~9,750 tokens


def bot(port, n=10_000, token="", workers=8):
    body = {"prompt": LONG, "max_tokens": 100_000}
    t0 = time.perf_counter()
    with ThreadPoolExecutor(workers) as ex:
        codes = list(ex.map(lambda _: post(port, body, token), range(n)))
    return codes, time.perf_counter() - t0


if __name__ == "__main__":
    vul, fix = AIEndpoint(False), AIEndpoint(True)
    s1, s2 = serve(vul, 8801), serve(fix, 8802)

    print("=== a normal user ===")
    post(8801, {"prompt": "summarise my notes please", "max_tokens": 300})
    print(f"  one normal question costs ${vul.spend:.4f}")
    vul.spend = 0; vul.calls = 0

    print("\n=== VULNERABLE: open endpoint, request picks the answer length ===")
    codes, dt = bot(8801)
    per = vul.spend / max(1, vul.calls)
    print(f"  one bot, 10,000 requests: {codes.count(200):,} accepted in {dt:.1f} s")
    print(f"  bill: ${vul.spend:,.2f}  (${per:.2f} per request; a normal question was a fraction of a cent)")
    print(f"  if the bot runs just 1 request per second for a day: ${per * 86400:,.0f}")

    print("\n=== FIXED: login + 20/day per user + capped lengths + $5/day budget ===")
    codes, _ = bot(8802, n=1000)
    print(f"  1,000 requests with no login: {codes.count(401):,} rejected (401), bill ${fix.spend:.2f}")
    short = {"prompt": "write the longest possible essay", "max_tokens": 100_000}
    codes = [post(8802, short, "tok_alice") for _ in range(1000)]
    print(f"  1,000 requests from a real account: {codes.count(200)} accepted, {codes.count(429)} blocked (429)")
    codes = [post(8802, {"prompt": LONG, "max_tokens": 100_000}, "tok_alice") for _ in range(5)]
    print(f"  giant prompt: {codes.count(413)} of 5 rejected (413 too long)")
    print(f"  total bill: ${fix.spend:.4f}  (hard ceiling: $5.00 per day for the whole app)")
    s1.shutdown(); s2.shutdown()
