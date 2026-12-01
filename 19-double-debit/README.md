# 19 · Why you get debited twice (and the fix: idempotency keys)

You tap **Send**, it spins, "something went wrong", you tap again… two debit alerts.
This simulates a payment API over an unreliable network, with and without **idempotency keys**.

```bash
python double_debit.py
```

**The model** (failure rates are my assumptions, not measured bank data)
- Normal day: 1% of requests lost, 1% of responses lost, 1% too slow
- Salary day: 3% of requests lost, 3% of responses lost, 12% too slow
- The app or user retries up to 3 times

**What I found** (100,000 transfers of NGN 5,000)

| | Debited twice or more | Extra money taken |
|---|---|---|
| Normal day, no protection | 2.02% | NGN 10,315,000 |
| Salary day, no protection | **14.96%** | **NGN 84,890,000** |
| Either day, with idempotency key | **0%** | **NGN 0** |

**The fix:** the app generates one unique ID per transfer and reuses it on every retry. The server remembers
IDs it has already processed and returns the original result instead of moving the money again.
