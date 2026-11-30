# 15 · Why databases need indexes

The same shop as experiment 14 (SQLite, 5,000 products, 1,000,000 reviews), fixed with **one line of SQL**:

```sql
CREATE INDEX idx_product ON reviews(product_id);
```

```bash
python index_test.py     # ~1-2 minutes
```

**What I found** (timings from my machine)

| | Without index | With index |
|---|---|---|
| Query plan | `SCAN reviews` (reads all 1M rows) | `SEARCH reviews USING INDEX` |
| One product page | 32.7 ms | **0.22 ms** (147× faster) |
| 2,000 page views | 68.6 s | **0.43 s** (161× faster) |
| Insert 100,000 reviews | 0.05 s | 0.32 s (**6.5× slower**) |
| Database size | 11.8 MB | 25.1 MB (**2.1× bigger**) |

Building the index took 0.42 s. Reads get massively faster, but every write now has to update the index too
and it costs disk space. Read fast, write slow: index what you actually search by.
