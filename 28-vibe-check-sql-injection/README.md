# 28 · Vibe Check #8: I logged in as admin without the password

A tiny app on localhost with a login page and a product search, backed by SQLite and 1,000 fake users.
The first version builds its SQL by pasting whatever you type into the query string (f-strings).

```bash
python sql_injection.py     # ~1 second, fake users, everything on 127.0.0.1
```

**What I found** (timings from my machine)

| | Vulnerable: f-string SQL | Fixed: parameterized queries |
|---|---|---|
| Email `admin@example.com' --`, any password | **logged in, role: admin** | wrong email or password |
| 8 classic login-bypass payloads | **7 logged in** | **0 logged in** |
| Search box: `zzz' UNION SELECT email, pw_hash FROM users --` | **all 1,000 emails + password hashes in 8 ms** | 0 rows |
| Normal search "phone" | works | works |

**Why it works:** the quote closes the email string early and `--` turns the rest of the query
(the password check) into a comment. **The fix:** send the query and the user's input separately
(`db.execute("... WHERE email = ?", (email,))`), so input is always data and never SQL.
Search your code for SQL built with `+` or f-strings around user input.
