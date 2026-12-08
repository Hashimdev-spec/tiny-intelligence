# 33 · Vibe Check #13: I logged out, and my login still worked

A tiny app on localhost with signed login tokens (JWT-style, HMAC-SHA256). The first version gives out
**30-day tokens**; "logout" only deletes the token in the browser, and changing your password doesn't touch
old tokens. What can someone who copied your token (shared computer, cybercafe, leaked log) still do?
"Days later" is simulated by moving the server's clock.

```bash
python logout_token.py     # ~1 second, fake users, everything on 127.0.0.1
```

**What I found**

| Copied token used... | Vulnerable: 30-day token, browser-only logout | Fixed: 15-min token + server-side sessions |
|---|---|---|
| right away | works | works |
| after the real user **logs out** | **still works** | 401 session revoked |
| after the user **changes password** | **still works** | 401 session revoked |
| day 1 / 7 / 29 | **works / works / works** | 401 |
| day 31 | 401 (expired by itself) | 401 |
| with a faked signature | 401 | 401 |

The signature was never the problem: the server simply never forgot the token. **The fix:** short-lived
access tokens plus a server-side list of live sessions; logout removes that session, a password change
removes all of them. Test your own app: copy your token, log out, then try the copy.
