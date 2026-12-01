# 17 · Consistent hashing: adding servers without chaos

1,000,000 users' data spread across 10 cache servers. Traffic grows and we add **one** server.
How much data has to move?

```bash
python consistent_hashing.py     # ~2 seconds
```

**What I found**

| Method | Data that moves | Busiest server | Quietest server |
|---|---|---|---|
| `hash(user) % N` | **90.9%** | n/a | n/a |
| Consistent hashing (plain ring) | 17.7% | 2.2× fair share | 0.04× fair share |
| Consistent hashing + 100 virtual nodes | **9.6%** | 1.10× | 0.90× |
| Best possible | 9.1% | 1.00× | 1.00× |

With `% N`, adding one server changes almost every remainder, so nearly every cache entry lands on the wrong server
and the database gets hammered. A ring only moves the new server's neighbours. Putting each server on the ring
100 times (virtual nodes) smooths out the unlucky gaps.
