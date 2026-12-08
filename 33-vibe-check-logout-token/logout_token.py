"""Vibe Check #13: "I logged out... and my login still worked."

A tiny app on localhost that uses signed login tokens (JWT-style, HMAC-SHA256), in two versions:
  VULNERABLE  - 30-day tokens; "logout" only deletes the token in the browser; changing your
                password does not touch old tokens
  FIXED       - 15-minute tokens + a server-side session id; logout and password change revoke
                every old token immediately

Someone copies your token (a shared computer, a cybercafe, a leaked log...). What can they do?
Fake users only, everything on 127.0.0.1. "Days later" is simulated by moving the server's clock.
Run:  python3 logout_token.py
"""
import base64, hashlib, hmac, json, secrets, threading, time, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

KEY = secrets.token_bytes(32)
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def make_token(claims):
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()); body = b64(json.dumps(claims).encode())
    sig = b64(hmac.new(KEY, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}"


def read_token(tok):
    try:
        head, body, sig = tok.split(".")
        good = b64(hmac.new(KEY, f"{head}.{body}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return None
        return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    except Exception:
        return None


class App:
    def __init__(self, fixed):
        self.fixed, self.clock_offset = fixed, 0
        self.live_sessions = set()                         # fixed version only

    def now(self):
        return time.time() + self.clock_offset

    def login(self, user):
        if self.fixed:
            sid = secrets.token_hex(8); self.live_sessions.add(sid)
            return make_token({"sub": user, "sid": sid, "exp": self.now() + 15 * 60})
        return make_token({"sub": user, "exp": self.now() + 30 * 86400})

    def me(self, tok):
        c = read_token(tok)
        if not c or c["exp"] < self.now():
            return 401, {"error": "invalid or expired token"}
        if self.fixed and c["sid"] not in self.live_sessions:
            return 401, {"error": "session revoked"}
        return 200, {"logged_in_as": c["sub"], "balance": "$2,400"}

    def logout(self, tok):
        c = read_token(tok)
        if self.fixed and c:
            self.live_sessions.discard(c["sid"])
        return 200, {"msg": "logged out"}                  # vulnerable: browser just forgets the token

    def change_password(self, tok):
        c = read_token(tok)
        if self.fixed and c:
            self.live_sessions.clear()                     # sign out everywhere (one user in this demo)
        return 200, {"msg": "password changed"}


def serve(app, port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            code, out = app.me(self.headers.get("Authorization", "").replace("Bearer ", ""))
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def do_POST(self):
            tok = self.headers.get("Authorization", "").replace("Bearer ", "")
            code, out = app.logout(tok) if self.path == "/logout" else app.change_password(tok)
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def call(port, tok, method="GET", path="/me"):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", b"" if method == "POST" else None,
                                 {"Authorization": f"Bearer {tok}"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def run(port, app, label):
    print(f"\n=== {label} ===")
    tok = app.login("dayo")
    copied = tok                                            # someone copies it
    print(f"  attacker uses the copied token      -> {call(port, copied)}")
    call(port, tok, "POST", "/logout")
    print(f"  after the real user LOGS OUT        -> {call(port, copied)}")
    tok2 = app.login("dayo"); call(port, tok2, "POST", "/password")
    print(f"  after the user CHANGES PASSWORD     -> {call(port, copied)}")
    results = []
    for days in (1, 7, 29, 31):
        app.clock_offset = days * 86400
        results.append((days, call(port, copied)[0]))
    app.clock_offset = 0
    print("  days later: " + ", ".join(f"day {d}: HTTP {c}" for d, c in results))
    forged = copied.rsplit(".", 1)[0] + "." + b64(secrets.token_bytes(32))
    print(f"  edited token with a fake signature  -> HTTP {call(port, forged)[0]}  (the signature itself was never the problem)")
    working = sum(1 for _, c in results if c == 200)
    return working


if __name__ == "__main__":
    vul, fix = App(False), App(True)
    s1, s2 = serve(vul, 8831), serve(fix, 8832)
    run(8831, vul, "VULNERABLE: 30-day token, logout only in the browser")
    run(8832, fix, "FIXED: 15-minute token + server-side session, revoked on logout/password change")
    s1.shutdown(); s2.shutdown()
