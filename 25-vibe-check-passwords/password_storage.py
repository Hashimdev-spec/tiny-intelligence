"""Vibe Check #5: Your app stores passwords like this?!

1,000 FAKE users sign up. Like real people, many pick predictable passwords (name + year, "jesus4life", "123456"...).
Then the database leaks. How many passwords can an attacker recover, and how fast, if the app stored them as:
  1. plain text
  2. a FAST hash (SHA-256, no salt)  <- what a lot of quick code does
  3. a SLOW, SALTED hash (PBKDF2-HMAC-SHA256, 600,000 rounds, OWASP's current recommendation for PBKDF2)
The attacker uses a dictionary of common password patterns. All passwords here are randomly generated.
"""
import hashlib, os, random, secrets, string, time

NAMES = ["chioma", "tunde", "aisha", "emeka", "fatima", "musa", "ngozi", "segun", "zainab", "ifeanyi", "blessing", "precious",
         "godwin", "kemi", "bola", "yusuf", "hauwa", "obinna", "amaka", "ibrahim", "testimony", "funke", "dayo"]
WORDS = ["password", "naija", "jesus", "iloveyou", "football", "money", "lagos", "kano", "abuja", "princess", "sunshine", "love"]
COMMON = ["123456", "12345678", "123456789", "password", "qwerty", "111111", "abc123", "iloveyou", "000000", "password1"]


def guess_list():
    """the attacker's dictionary: common passwords + name/word + year/number patterns"""
    out = list(COMMON)
    for w in NAMES + WORDS:
        for suf in [""] + [str(y) for y in range(1980, 2011)] + ["123", "1", "12", "4life", "@123", "!"]:
            out += [w + suf, w.capitalize() + suf]
    return list(dict.fromkeys(out))


def make_users(n=1000, seed=4):
    rng = random.Random(seed)
    guesses = guess_list()
    users = []
    for i in range(n):
        r = rng.random()
        if r < 0.10:
            pw = rng.choice(COMMON)
        elif r < 0.62:
            pw = rng.choice(guesses)                         # predictable pattern
        else:                                                 # a genuinely random password
            pw = "".join(rng.choice(string.ascii_letters + string.digits + "!@#$") for _ in range(rng.randint(10, 14)))
        users.append((f"user{i:04d}", pw))
    return users


def sha(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


ROUNDS = 600_000


def slow(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ROUNDS).hex()


if __name__ == "__main__":
    users = make_users()
    guesses = guess_list()
    print(f"{len(users):,} users | attacker's dictionary: {len(guesses):,} common guesses\n")

    # 1. plain text
    print(f"1. PLAIN TEXT: leaked = {len(users):,}/{len(users):,} passwords readable instantly. e.g. {users[1][1]!r}")

    # 2. fast unsalted hash
    db = [(u, sha(p)) for u, p in users]
    same = len(db) - len(set(h for _, h in db))
    t = time.perf_counter()
    table = {sha(g): g for g in guesses}                     # hash every guess ONCE, check all users at once
    cracked = sum(1 for _, h in db if h in table)
    secs = time.perf_counter() - t
    rate = len(guesses) / secs
    fast_secs = secs
    print(f"2. FAST HASH (SHA-256): cracked {cracked}/{len(users)} ({cracked / len(users):.0%}) in {secs * 1000:.1f} ms "
          f"| {rate:,.0f} guesses/s in plain Python | {same} users share a hash with someone else")

    # 3. slow salted hash: measure real speed, then estimate the full attack
    salt = os.urandom(16)
    t = time.perf_counter()
    for g in guesses[:10]:
        slow(g, salt)
    per = (time.perf_counter() - t) / 10
    total = per * len(guesses) * len(users)                  # salt = must redo the whole dictionary PER USER
    print(f"3. SLOW + SALTED (PBKDF2, {ROUNDS:,} rounds): {per * 1000:.0f} ms per guess on this machine -> "
          f"same dictionary against all users = {total / 3600 / 24:,.1f} days on one core "
          f"(~{total / fast_secs:,.0f}x slower than the fast hash)")
    print(f"   random passwords ({sum(1 for _, p in users if p not in set(guesses))} users) were never in the dictionary: "
          f"0 cracked either way")
    print(f"   identical passwords now look different: 2 users with 'password' -> {slow('password', os.urandom(16))[:12]}... vs "
          f"{slow('password', os.urandom(16))[:12]}...")
