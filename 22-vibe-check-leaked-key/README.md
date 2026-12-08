# 22 · Vibe Check #2: Your secret key is in your website

A quick AI-built "recipe helper" site calls a paid AI API **straight from the browser**, so the API key ships inside
the JavaScript. Anyone (or any bot) can read it. Then they use the AI on **your** bill.

```bash
python leaked_key_demo.py     # fake site + fake AI provider on localhost, fake key
```

**What I found** (on localhost; the price is an example, not a real provider's)

| | Quick version | Fixed version |
|---|---|---|
| Scanner looks for key-shaped strings in the site's JS | **1 key found in 14 ms** | **0 keys** |
| Stranger uses the key for 10 seconds | **12,921 requests** billed to you (≈ NGN 193,815 at NGN 15 each) | key never leaves the server |
| Stranger calls the app's AI endpoint | n/a | `401` (must log in) |
| Logged-in user spams 15 questions | n/a | 10 answered, 5 rate-limited (`429`) |

**The fix**
1. Keep the key on the **server** (an environment variable), never in frontend code.
2. The browser calls **your** endpoint (`/api/ask`), which checks login and rate-limits each user.
3. Set a **spending limit** on your AI provider's dashboard.
4. If a key ever leaked: **rotate it** immediately (deleting the file isn't enough).

**Context:** GitGuardian found 1,275,105 AI-service secrets leaked on public GitHub in 2025, up 81% in a year
([State of Secrets Sprawl 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/)).
Never use keys you find on other people's sites.
