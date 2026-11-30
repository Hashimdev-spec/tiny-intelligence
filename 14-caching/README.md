# 14 · I built a cache. My app got 240,000× faster… kind of

A real **SQLite** database (5,000 products, 1,000,000 reviews) with an **LRU cache** written from scratch in front of it.
Traffic follows a Zipf distribution: a few products are very popular, most are rarely opened (like real shops).

```bash
python cache_test.py     # builds shop.db on first run (~1 min), then runs the tests (~2 min)
```

**What I found** (timings from my machine)

| | Time |
|---|---|
| One product page from the database | 31.5 ms |
| One cache hit | 0.13 µs (**~240,000× faster**) |

| 2,000 page views | Total time | Hit rate | Speed-up |
|---|---|---|---|
| No cache | 71.8 s | none | 1× |
| Cache 1% of products | 37.0 s | 47.0% | 1.9× |
| Cache 10% of products | 21.9 s | 68.8% | 3.3× |

A tiny cache catches half the traffic, but the whole app only gets as fast as its **misses**.

**The catch: stale data.** A product had a 2.99★ rating. 500 one-star reviews arrived. The cache kept showing **2.99★**
while the truth was **1.56★**, until the 60-second TTL expired. Caching is easy; knowing when to forget is the hard part.
