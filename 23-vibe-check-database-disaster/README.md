# 23 · Vibe Check #3: AI deleted my database

A live shop database (SQLite, randomly generated): **5,000 customers, 12,240 orders**. 50 customers are test
accounts (`@test.com`). The request: *"remove the test accounts"*.

The quick query: `DELETE FROM customers WHERE email LIKE '%test%'` also matches real people, like
`testimony.okafor@gmail.com`. (Testimony is a common Nigerian name.)

```bash
python database_disaster.py
```

**What I found**

| | Result |
|---|---|
| Expected to delete | 50 test accounts |
| Quick query on a **staging copy** | 265 rows → mismatch spotted, **nothing lost** |
| Quick query on **LIVE** | **265 customers deleted** (215 real) + **480 orders (NGN 36,661,000)** via cascade |
| Recovery with **no backup** | **0** |
| Restore from **midnight backup** | everything back in **1 ms**… except the **240 orders placed after midnight** |
| Fixed query `LIKE '%@test.com'` | exactly 50 |

**Lessons:** never let anyone, human or AI, run a delete on live data first. Try it on a copy, check the row count
matches what you expect, keep automatic backups, back up often, and test that you can actually restore.
