# 24 · Vibe Check #4: It works for 1 user. What about 100 at once?

A social feed API (Python standard library + SQLite, 2,000 users, 20,000 posts) built the quick way, then
**load-tested** with more and more people refreshing at the same time. Requests over 5 s count as failed.

```bash
python load_test.py     # ~1-2 minutes; each test runs on a fresh server
```

**Quick version:** returns **all** posts on every refresh (no pagination), and runs one extra query per post to fetch the
author's name (**N+1 queries**).
**Fixed version:** **20 posts per page**, **one JOIN** query, and an **index** on the sort column.

| People refreshing at once | Quick: avg response | Quick: failed | Fixed: avg response | Fixed: failed |
|---|---|---|---|---|
| 1 | 120 ms | 0% | **1 ms** | 0% |
| 10 | 1,697 ms | 0% | 13 ms | 0% |
| 50 | n/a | **100%** | 64 ms | 0.1% |
| 100 | n/a | **100%** | **129 ms** | 0.1% |
| Size of each refresh | **2,068 KB** | | **2 KB** | |

Timings are from my machine, so yours will differ. The pattern won't: testing alone tells you nothing about launch day.
