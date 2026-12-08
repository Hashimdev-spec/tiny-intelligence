# 29 · Vibe Check #9: Nobody paid, but my store shipped

A tiny shop on localhost with a **payment webhook**: the endpoint a payment provider calls to say
"this order was paid". The first version believes any POST that says `"status": "paid"`.

```bash
python fake_payment_webhook.py     # ~10 seconds, fake orders, fake provider, fake secret, no real money
```

**What I found** (timings from my machine)

| | Vulnerable: trusts any webhook | Fixed: HMAC signature + timestamp + amount + duplicates |
|---|---|---|
| One forged "paid" message, no signature | **order PAID, shipping** (8 ms) | 401 bad signature |
| Forged "paid $1" for a $999 order | **PAID** | 400 amount mismatch (when signed) |
| 100 fake orders | **all paid in under 0.1 s: $99,900 of phones for $0** | n/a |
| Random / guessed-secret signature | n/a | 401 |
| Real signature replayed 10 minutes later | n/a | 401 too old |
| Real provider webhook | paid | **paid** |
| 1,000 forged webhooks | n/a | **0 orders paid** |

**The fix:** verify the provider's signature (HMAC with a secret only you and the provider know, compared in
constant time), reject old timestamps, check the amount matches the order, and ignore duplicate events.
For extra safety, confirm the payment by calling the provider's API before shipping.
