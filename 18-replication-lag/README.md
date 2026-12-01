# 18 · Why your bank shows your OLD balance right after a transfer

Big apps split their database: a **primary** takes every write, and **replicas** (copies) serve the reads.
Replicas copy changes a little late (**replication lag**). Send money, check your balance a moment later,
and if your read lands on a replica that hasn't caught up, you see the old balance.

```bash
python replication_lag.py
```

**What I found** (100,000 simulated users checking their balance 0.3-3 s after a transfer)

| Scenario | Saw their OLD balance | Primary load* |
|---|---|---|
| Normal day (replicas ~150 ms behind) | 0.8% | 17% |
| Salary day (replicas ~2 s behind) | **47.1%** | 17% |
| Fix 1: read everything from the primary | 0% | **350%** (overloaded) |
| Fix 2: read-your-writes (just-transferred users read from the primary for 5 s) | **0%** | **50%** |

*Primary load is estimated from the traffic model: 1,000 reads/s, 50 writes/s, primary capacity 300 ops/s.

Read-your-writes gives each user a consistent view of *their own* changes without sending everyone to the primary.
