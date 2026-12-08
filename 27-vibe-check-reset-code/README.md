# 27 · Vibe Check #7: I took over an account with the "Forgot password" button

A tiny app on localhost with a normal password-reset flow: click "Forgot password", get a code by email,
type it in, choose a new password. The first version uses a **4-digit code with unlimited guesses**.
What happens when someone requests a reset for *your* email and just tries every code?

```bash
python reset_code_bruteforce.py     # ~30 seconds, fake users, everything on 127.0.0.1, nothing is emailed
```

**What I found** (timings from my machine, 8 parallel guessers)

| | Vulnerable: 4-digit code, unlimited guesses | Fixed: 6-digit `secrets` code, 5 guesses, 15-minute expiry |
|---|---|---|
| Attacker never sees the code | tries 0000, 0001, 0002… | same |
| Result | **5 of 5 accounts taken over**, fastest **2.26 s**, average **4.4 s** | guess 6 → **HTTP 429 too many attempts** |
| 1,000 full attacks (5,000 guesses) | n/a | **0 accounts taken over** (chance per attack: 5 / 1,000,000) |

**The fix:** reset codes come from a cryptographically secure generator (`secrets`), are long enough
(6+ digits, or a long random link token), die after a few wrong guesses, and expire quickly.
Also limit how often a new code can be requested and notify the real owner every time, because an attacker
who can request unlimited fresh codes still gets unlimited lottery tickets.
