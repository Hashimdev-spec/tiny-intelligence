# 25 · Vibe Check #5: Your app stores passwords like this?!

1,000 fake users sign up and, like real people, many pick predictable passwords. Then the database leaks.
How much does an attacker with a 2,667-word dictionary of common patterns recover?

```bash
python password_storage.py     # ~1 second
```

**What I found** (timings from my machine, plain Python, one CPU core)

| How passwords were stored | Result |
|---|---|
| Plain text | **1,000 / 1,000** readable instantly |
| Fast hash (SHA-256, no salt) | **611 cracked (61%) in ~1 ms**; 131 users share an identical hash with someone else |
| Slow + salted (PBKDF2-HMAC-SHA256, 600,000 rounds) | ~80 ms per guess, so the same attack takes **~2.4 days**, about **180 million times slower** |
| Random 10–14 character passwords (389 users) | **0 cracked** in every case |

**The fix:** never store passwords, store a **slow, salted hash** (Argon2id, bcrypt, scrypt, or PBKDF2 with
600,000+ rounds) using your framework's built-in password hasher. Real attackers use GPUs, which makes **both**
faster, so slow hashing buys time, while a strong unique password is what actually saves the user.
All passwords here are randomly generated.
