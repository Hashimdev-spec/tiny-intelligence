"""Dayo Tries #17: Consistent hashing, how big apps add servers without chaos.

1,000,000 users' data is spread across 10 cache servers.
Then traffic grows and we add ONE more server. How much data has to move?
  1. The obvious way:      server = hash(user) % number_of_servers
  2. Consistent hashing:   servers and users sit on a ring; each user goes to the next server clockwise
  3. + virtual nodes:      each server sits on the ring 100 times, so the ring is shared fairly
"""
import bisect, hashlib
from collections import Counter

N_USERS = 1_000_000


def h(s):
    return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big")


USERS = [f"user{i}" for i in range(N_USERS)]
UH = [h(u) for u in USERS]


def modulo(n):
    return [x % n for x in UH]


class Ring:
    def __init__(self, servers, vnodes=1):
        pts = sorted((h(f"{s}#{v}"), s) for s in servers for v in range(vnodes))
        self.keys = [p for p, _ in pts]; self.owner = [s for _, s in pts]

    def lookup(self, x):
        i = bisect.bisect(self.keys, x) % len(self.keys)
        return self.owner[i]


def ring_assign(n, vnodes=1):
    r = Ring([f"server{i}" for i in range(n)], vnodes)
    return [r.lookup(x) for x in UH]


def moved(a, b):
    return sum(1 for x, y in zip(a, b) if x != y) / N_USERS


def busiest(assign, n):
    c = Counter(assign)
    return max(c.values()) / (N_USERS / n), min(c.values()) / (N_USERS / n)


if __name__ == "__main__":
    print("Adding 1 server to a cluster of 10 (1,000,000 users)\n")
    a, b = modulo(10), modulo(11)
    print(f"1. hash % N:               {moved(a, b):6.1%} of users' data has to move")
    a, b = ring_assign(10), ring_assign(11)
    hi, lo = busiest(b, 11)
    print(f"2. consistent hashing:     {moved(a, b):6.1%} moves | busiest server has {hi:.1f}x its fair share, quietest {lo:.2f}x")
    a, b = ring_assign(10, 100), ring_assign(11, 100)
    hi, lo = busiest(b, 11)
    print(f"3. + 100 virtual nodes:    {moved(a, b):6.1%} moves | busiest server has {hi:.2f}x its fair share, quietest {lo:.2f}x")
    print(f"\nThe best possible: {1 / 11:.1%} (the new server's fair share)")
