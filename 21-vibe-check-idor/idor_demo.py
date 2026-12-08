"""Vibe Check #1: I hacked my own app by changing ONE number.

A tiny "ajo" savings app API (Python standard library only). 1,000 FAKE users.
The quick version checks that you're LOGGED IN... but not WHO you are.
So a logged-in user can ask for /api/users/418 instead of /api/users/417 and get someone else's data.
(This is called IDOR: Insecure Direct Object Reference / broken access control.)

All data is randomly generated. Never run this against an app you don't own.
"""
import json, random, secrets, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FIRST = ["Aisha", "Chinedu", "Fatima", "Tunde", "Ngozi", "Musa", "Kemi", "Emeka", "Zainab", "Segun", "Halima", "Obinna",
         "Amaka", "Yusuf", "Bola", "Ifeanyi", "Hauwa", "Dayo", "Funke", "Ibrahim"]
LAST = ["Bello", "Okafor", "Adeyemi", "Abubakar", "Eze", "Ogunleye", "Danjuma", "Nwosu", "Lawal", "Okeke"]
CITIES = ["Kano", "Lagos", "Abuja", "Ibadan", "Enugu", "Kaduna", "Port Harcourt", "Jos"]


def make_users(n=1000, seed=7):
    rng = random.Random(seed)
    users = {}
    for uid in range(1, n + 1):
        users[uid] = {"id": uid, "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                      "phone": f"0{rng.choice([7, 8, 9])}0{rng.randint(10_000_000, 99_999_999)}",
                      "address": f"{rng.randint(1, 120)} Fake Street, {rng.choice(CITIES)}",
                      "ajo_balance": rng.randrange(5_000, 2_000_000, 500)}
    return users


USERS = make_users()
TOKENS = {secrets.token_hex(16): uid for uid in USERS}           # one login token per user
TOKEN_OF = {uid: tok for tok, uid in TOKENS.items()}
MODE = {"secure": False}


class API(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        token = self.headers.get("Authorization", "").replace("Bearer ", "")
        me = TOKENS.get(token)
        if me is None:                                            # both versions check you're logged in
            return self.reply(401, {"error": "please log in"})
        if not self.path.startswith("/api/users/"):
            return self.reply(404, {"error": "not found"})
        uid = int(self.path.rsplit("/", 1)[1])
        if MODE["secure"] and uid != me:                          # THE FIX: is this YOUR data?
            return self.reply(403, {"error": "not your account"})
        if uid not in USERS:
            return self.reply(404, {"error": "no such user"})
        return self.reply(200, USERS[uid])

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)


def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def attack(base, my_token, n=1000):
    """logged in as ONE normal user, just counting up the number in the URL"""
    t0 = time.perf_counter()
    stolen, blocked = [], 0
    for uid in range(1, n + 1):
        code, body = get(f"{base}/api/users/{uid}", my_token)
        if code == 200:
            stolen.append(body)
        else:
            blocked += 1
    return stolen, blocked, time.perf_counter() - t0


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8765), API)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:8765"
    me = 417
    my_token = TOKEN_OF[me]

    print("I log in as user 417 and open my profile:")
    print("  GET /api/users/417 ->", get(f"{base}/api/users/417", my_token))
    print("\nNow I change ONE number in the URL:")
    print("  GET /api/users/418 ->", get(f"{base}/api/users/418", my_token))

    stolen, blocked, secs = attack(base, my_token)
    total = sum(u["ajo_balance"] for u in stolen)
    print(f"\nQUICK VERSION: looped 1 -> 1,000: got {len(stolen)} users' phone numbers, addresses and balances "
          f"in {secs:.2f} s (NGN {total:,} of savings visible)")

    MODE["secure"] = True
    print("\nThe fix (1 line): if requested_id != logged_in_user: return 403")
    print("  GET /api/users/418 ->", get(f"{base}/api/users/418", my_token))
    stolen, blocked, secs = attack(base, my_token)
    print(f"FIXED VERSION: same attack -> got {len(stolen)} user(s) (only myself), blocked {blocked} in {secs:.2f} s")
    srv.shutdown()
