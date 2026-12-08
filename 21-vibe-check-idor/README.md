# 21 · Vibe Check #1: I hacked my own app by changing ONE number

A tiny "ajo" savings app API (Python standard library only) with **1,000 fake users**, written the quick way:
it checks that you're **logged in**, but never checks **who** you are.

That bug is called **IDOR** (Insecure Direct Object Reference), part of *broken access control*, the #1 risk in the
OWASP Top 10. It's an easy one to ship when you build fast with AI and only test "does it work?"

```bash
python idor_demo.py     # starts the app on localhost, attacks it, fixes it, attacks again
```

**What I found**

| | Quick version | Fixed version |
|---|---|---|
| Logged in as user 417, open `/api/users/418` | Tunde's phone, address, balance | `403 not your account` |
| Loop `/api/users/1 → 1000` | **1,000 users** in **0.72 s** (NGN 986,567,500 of savings visible) | **999 blocked**, only my own profile |

**The fix is one line:**

```python
if requested_id != logged_in_user_id:
    return 403
```

**Test your own app:** log in as one user, change the ID in the URL or request, and see what you can see.
All data here is randomly generated. Only ever test apps you own.
