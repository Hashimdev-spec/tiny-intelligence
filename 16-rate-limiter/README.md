# 16 · How a rate limiter stops a DDoS attack

A server that handles **100 requests/second**, 200 normal users (~50 req/s total), and a 2-second timeout.
Then an attacker floods it, and a **token-bucket rate limiter** (written from scratch) tries to stop it.

**Token bucket:** every IP gets a bucket of 10 tokens. Each request costs 1 token, and tokens refill at 5 per second.
Empty bucket = rejected instantly (HTTP 429), before it ever reaches the server.

```bash
python rate_limiter.py
```

**What I found** (60 simulated seconds)

| Scenario | Real users served | Bot requests blocked |
|---|---|---|
| Normal day | **100%** | none |
| 1 bot sending 2,000 req/s | **5.2%** | 0 |
| Same attack + rate limiter | **100%** | 119,711 (and 0 real users blocked) |
| Botnet: 1,000 bots × 2 req/s each | 5.2% | 0 |
| Botnet + same rate limiter | **5.2%** | 0 |

A per-IP limiter crushes a single loud attacker, but a botnet of polite bots walks right past it.
Real systems layer defences: global limits, bot detection and DDoS-protection networks.
