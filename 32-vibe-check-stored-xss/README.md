# 32 · Vibe Check #12: I posted one comment and logged in as 20 people

A tiny forum on localhost whose comment section shows comments **as raw HTML**, with a session cookie
that JavaScript can read. One comment hides a script. 20 fake users then open the page in a real
browser engine ([jsdom](https://github.com/jsdom/jsdom), run by Node) with their own session cookie.
An attacker server on 127.0.0.1 records whatever the script sends. This bug is called **stored XSS**.

```bash
npm install jsdom@24
python stored_xss.py     # ~15 seconds, fake users, everything on 127.0.0.1
```

**What I found**

| | Vulnerable: raw HTML + JS-readable cookie | Fixed: escaping + HttpOnly cookie + CSP |
|---|---|---|
| Attacker posts 1 comment | "Nice post!" + hidden `<script>` | same |
| 20 users read the comments | **20 session cookies arrive at the attacker** | **0** |
| Attacker reuses the cookies | **logged in as 20 different users, no passwords** | 0 |

**The fix (3 layers):** escape user text before showing it (`html.escape`), so code shows up as plain text and
never runs; mark the session cookie `HttpOnly` so scripts can't read it; send a `Content-Security-Policy`
header so the browser blocks scripts you didn't write. (jsdom doesn't enforce CSP; real browsers do.)
