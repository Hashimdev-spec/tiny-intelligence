# 26 · Vibe Check #6: I bought a $999 phone for $1 on my own app

A tiny shop on localhost with a phone, headphones and a charger. The first checkout trusts the cart the
browser sends, **including the price**. What happens when someone edits the request?

```bash
python price_tampering.py     # ~2 seconds, everything on 127.0.0.1, fake products, no real payments
```

**What I found** (timings from my machine)

| Attack | Vulnerable checkout (trusts the browser) | Fixed checkout (server decides the price) |
|---|---|---|
| Normal customer | charged **$999** | charged **$999** |
| Price edited to $1 | charged **$1**, order shipped | charged **$999** (client price ignored) |
| Price edited to $0 | charged **$0**, order shipped | charged **$999** |
| 1 phone + **-66** phone cases | charged **$9** | **rejected** (bad quantity) |
| 200 bot attempts at $1 | **all 50 phones gone in under a second**: $49,950 of stock sold for $50 | n/a |
| 1,000 random tampered carts | n/a | **0 accepted at a wrong price** (816 rejected, 184 charged the real price) |

**The fix:** the browser only sends *what* and *how many*. The server looks up every price from its own
database, only accepts whole-number quantities in a sane range, and rejects totals that are zero or negative.
The same rule applies to discounts, shipping fees and coupon values: if the client sends it, an attacker can change it.
