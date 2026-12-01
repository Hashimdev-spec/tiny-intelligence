# 20 · Why your transfer says "Pending" (message queues)

A payment processor that handles **200 transfers/second**. Normal traffic is 120/s. At 12:00 on salary day,
everyone sends money at once: **1,000 transfers/second for 60 seconds**.

```bash
python message_queue.py
```

**What I found**

| | Without a queue | With a queue |
|---|---|---|
| Transfers that failed | **48,000** (80% of the rush) | **0** |
| Longest wait | none (rejected instantly) | **4 minutes** ("Pending") |
| Peak line length | none | 48,000 transfers |
| Back to normal | n/a | line empty ~11 minutes after 12:00 |

A queue turns "Transaction failed" into "Pending": the request is saved and processed in order as soon as there's capacity.
It doesn't make the system faster. It makes the spike survivable. (And if you retry a pending transfer, you need
idempotency keys from experiment 19.)
