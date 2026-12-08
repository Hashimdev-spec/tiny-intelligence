"""Vibe Check #11: "I made myself admin by adding one word to my signup."

A tiny app on localhost with a signup and a profile-update endpoint, in two versions:
  VULNERABLE  - copies EVERY field from the request into the user record (user.update(request.json))
  FIXED       - only accepts the fields a user is allowed to set (an allowlist); the server sets the rest

Fake users only, everything on 127.0.0.1.
Run:  python3 mass_assignment.py
"""
import json, threading, time, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ALLOWED_SIGNUP = {"email", "password", "name"}
ALLOWED_PROFILE = {"name", "bio"}


class App:
    def __init__(self, fixed):
        self.fixed, self.users, self.lock = fixed, {}, threading.Lock()

    def defaults(self, uid):
        return {"id": uid, "role": "user", "plan": "free", "credits": 10, "email_verified": False,
                "is_admin": False, "balance": 0, "discount": 0, "verified_badge": False, "can_delete_users": False,
                "subscription_ends": "2026-12-31", "referral_bonus": 0, "trial_days": 7}

    def signup(self, body):
        with self.lock:
            uid = len(self.users) + 1
            user = self.defaults(uid)
            if self.fixed:
                extra = set(body) - ALLOWED_SIGNUP
                if extra:
                    return 400, {"error": f"unknown fields: {sorted(extra)}"}
                user.update({k: body[k] for k in ALLOWED_SIGNUP if k in body})
            else:
                user.update(body)                                # BUG: whatever you send, we save
            self.users[uid] = user
            return 200, {k: v for k, v in user.items() if k != "password"}

    def profile(self, uid, body):
        with self.lock:
            user = self.users[uid]
            if self.fixed:
                user.update({k: body[k] for k in ALLOWED_PROFILE if k in body})
            else:
                user.update(body)
            return 200, {k: v for k, v in user.items() if k != "password"}


def serve(app, port):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/signup":
                code, out = app.signup(body)
            else:
                code, out = app.profile(int(self.path.rsplit("/", 1)[1]), body)
            data = json.dumps(out).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def post(port, path, body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


SENSITIVE = {"role": "admin", "is_admin": True, "plan": "premium", "credits": 1_000_000, "email_verified": True,
             "balance": 50_000, "discount": 100, "verified_badge": True, "can_delete_users": True,
             "subscription_ends": "2099-12-31", "referral_bonus": 9_999, "trial_days": 36_500}


def run(port, label, app):
    print(f"\n=== {label} ===")
    code, out = post(port, "/signup", {"email": "dayo@example.com", "password": "pw", "name": "Dayo"})
    print(f"  normal signup               -> HTTP {code} role={out.get('role')} credits={out.get('credits')}")
    t0 = time.perf_counter()
    code, out = post(port, "/signup", {"email": "evil@example.com", "password": "pw", "name": "Evil", "role": "admin"})
    ms = (time.perf_counter() - t0) * 1000
    print(f"  signup + \"role\": \"admin\"    -> HTTP {code} {out if code != 200 else 'role=' + str(out.get('role'))} ({ms:.1f} ms)")
    took = 0
    for k, v in SENSITIVE.items():
        code, out = post(port, "/signup", {"email": f"{k}@example.com", "password": "pw", "name": "x", k: v})
        if code == 200 and out.get(k) == v and app.defaults(0).get(k) != v:
            took += 1
    print(f"  {len(SENSITIVE)} sensitive fields tried at signup: {took} accepted")
    code, out = post(port, "/signup", {"email": "p@example.com", "password": "pw", "name": "P"})
    uid = out.get("id")
    code, out = post(port, f"/profile/{uid}", {"bio": "hi", "plan": "premium", "credits": 1_000_000})
    print(f"  profile update + plan/credits -> plan={out.get('plan')} credits={out.get('credits'):,}")
    return took


if __name__ == "__main__":
    vul, fix = App(False), App(True)
    s1, s2 = serve(vul, 8811), serve(fix, 8812)
    run(8811, "VULNERABLE: user.update(request.json)", vul)
    run(8812, "FIXED: allowlist of fields", fix)
    s1.shutdown(); s2.shutdown()
