"""Vibe Check #2: Your secret key is in your website.

1. A quick AI-built "recipe helper" site puts its paid AI API key inside the JavaScript (so the browser can call the AI directly).
2. Anyone can open the site, read the JavaScript, and copy the key. I wrote a scanner that does it automatically.
3. With the key, a stranger can use the AI on YOUR bill. (A fake AI provider here charges an EXAMPLE price per request.)
4. The fix: the key lives only on your server; the browser talks to YOUR endpoint, which checks login and rate-limits.

Everything runs on localhost with fake keys. Never use keys you find on other people's sites.
"""
import json, re, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SECRET = "sk-live-FAKE9f3c2a7b1e8d4c6a0f5e2b9d7c3a1f8e"   # fake key, for the demo only
PRICE_NGN = 15                                         # EXAMPLE price per AI request
USAGE = {}                                             # key -> requests billed

# ---------------- the fake AI provider: bills whoever's key is used ----------------
class Provider(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def do_POST(self):
        key = self.headers.get("Authorization", "").replace("Bearer ", "")
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if key != SECRET:
            return self._r(401, {"error": "bad key"})
        USAGE[key] = USAGE.get(key, 0) + 1
        return self._r(200, {"answer": "Here is your jollof recipe..."})
    def _r(self, code, body):
        b = json.dumps(body).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

# ---------------- the website (quick version vs fixed version) ----------------
QUICK = {
    "/": b'<html><body><h1>Recipe Helper</h1><script src="/assets/app.3f9a.js"></script></body></html>',
    "/assets/app.3f9a.js": ('!function(){const e={model:"chef-1",temperature:.7};'
                            f'const AI_KEY="{SECRET}";'
                            'async function a(t){return fetch("http://127.0.0.1:8802/v1/chat",{method:"POST",'
                            'headers:{Authorization:"Bearer "+AI_KEY},body:JSON.stringify({...e,q:t})})}window.ask=a}();').encode(),
}
FIXED = {
    "/": b'<html><body><h1>Recipe Helper</h1><script src="/assets/app.9b1c.js"></script></body></html>',
    "/assets/app.9b1c.js": b'!function(){async function a(t){return fetch("/api/ask",{method:"POST",credentials:"include",'
                           b'body:JSON.stringify({q:t})})}window.ask=a}();',
}
SITE = {"files": QUICK}
SESSIONS = {"good-user-cookie": "ada"}
RATE = {}

class Site(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        body = SITE["files"].get(self.path)
        if body is None:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):                                   # FIXED backend: /api/ask holds the key server-side
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        user = SESSIONS.get(self.headers.get("Cookie", "").replace("session=", ""))
        if self.path != "/api/ask" or SITE["files"] is QUICK:
            self.send_response(404); self.end_headers(); return
        if not user:
            self.send_response(401); self.end_headers(); return
        now = time.time(); hits = [h for h in RATE.get(user, []) if now - h < 60]
        if len(hits) >= 10:                              # 10 questions per minute per user
            RATE[user] = hits; self.send_response(429); self.end_headers(); return
        RATE[user] = hits + [now]
        req = urllib.request.Request("http://127.0.0.1:8802/v1/chat", data=b"{}", method="POST",
                                     headers={"Authorization": f"Bearer {SECRET}"})   # key never leaves the server
        urllib.request.urlopen(req).read()
        self.send_response(200); self.end_headers()


KEY_PATTERNS = [r"sk-[A-Za-z0-9\-]{20,}", r"AIza[0-9A-Za-z\-_]{35}", r"AKIA[0-9A-Z]{16}"]


def scan(site):
    """what any visitor (or bot) can do: download the page and its scripts, look for key-shaped strings"""
    t0 = time.perf_counter()
    html = urllib.request.urlopen(site + "/").read().decode()
    found = []
    for src in re.findall(r'<script src="([^"]+)"', html):
        js = urllib.request.urlopen(site + src).read().decode()
        for p in KEY_PATTERNS:
            found += re.findall(p, js)
    return found, time.perf_counter() - t0


def abuse(key, seconds=10, workers=8):
    end = time.time() + seconds
    def worker():
        n = 0
        while time.time() < end:
            req = urllib.request.Request("http://127.0.0.1:8802/v1/chat", data=b'{"q":"write 1000 words"}', method="POST",
                                         headers={"Authorization": f"Bearer {key}"})
            try:
                urllib.request.urlopen(req).read(); n += 1
            except (urllib.error.URLError, OSError):
                time.sleep(0.01)
        return n
    with ThreadPoolExecutor(workers) as ex:
        return sum(ex.map(lambda _: worker(), range(workers)))


if __name__ == "__main__":
    for port, h in ((8802, Provider), (8801, Site)):
        threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), h).serve_forever, daemon=True).start()
    site = "http://127.0.0.1:8801"

    keys, secs = scan(site)
    print(f"QUICK SITE: scanner found {len(keys)} key(s) in {secs * 1000:.0f} ms -> {keys[0][:14]}...")
    n = abuse(keys[0], seconds=10)
    print(f"Stranger used the stolen key for 10 seconds: {n:,} AI requests billed to YOU "
          f"(at an example NGN {PRICE_NGN}/request = NGN {n * PRICE_NGN:,})")

    SITE["files"] = FIXED
    keys, secs = scan(site)
    print(f"\nFIXED SITE: scanner found {len(keys)} key(s) in {secs * 1000:.0f} ms")
    def post(cookie=None):
        req = urllib.request.Request(site + "/api/ask", data=b"{}", method="POST", headers={"Cookie": f"session={cookie}"} if cookie else {})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code
    print("Stranger calls /api/ask without logging in ->", post())
    codes = [post("good-user-cookie") for _ in range(15)]
    print(f"Logged-in user asks 15 times in a row -> {codes.count(200)} answered, {codes.count(429)} slowed down (429)")
