# 30 · Vibe Check #10: A stranger can run up your AI bill

The API key is safely on the server, but the endpoint that calls the AI is open to anyone, and the
request decides how long the answer can be. The "AI" here is a fake that only counts tokens; nothing is sent anywhere.
Prices are **example prices**: $3 per million input tokens, $15 per million output tokens, with an example
model maximum of 8,192 output tokens.

```bash
python ai_bill.py     # ~30 seconds, everything on 127.0.0.1
```

**What I found**

| | Vulnerable: open endpoint, no limits | Fixed: login + 20/day + capped lengths + $5/day budget |
|---|---|---|
| A normal question | $0.0045 | $0.0045 |
| One bot, 10,000 requests (giant prompt, max answer) | **all accepted: $1,638.30** | no login: **1,000 of 1,000 rejected** (401) |
| Same bot at 1 request/second for 24 hours | **$14,155** | real account: **20 accepted, 980 blocked** (429) |
| Giant prompt | accepted | rejected (413) |
| Total bill | | **$0.15** (ceiling: $5/day for the whole app) |

**The fix:** require login, rate-limit per user, cap prompt and answer length on the server, set a hard daily
budget for the whole app, and turn on your AI provider's spending limit if it offers one.
