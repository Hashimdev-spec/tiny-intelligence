"""Dayo Tries #18: Why your bank shows the OLD balance right after a transfer.

Big apps don't use one database. They use a PRIMARY (all writes go here) and REPLICAS (copies that serve reads).
Replicas copy every change from the primary... a little late. That delay is replication lag.

You send money (a write to the primary), then open your balance (a read, served by a random replica).
If the replica hasn't caught up yet, you see your OLD balance.
"""
import random

READS_PER_S, WRITES_PER_S = 1000, 50          # whole app
PRIMARY_CAPACITY = 300                         # operations per second the primary can handle
REPLICAS = 3


def simulate(mean_lag_ms, strategy="replicas", users=100_000, seed=0, sticky_s=5.0):
    """strategy: replicas (all reads -> random replica) | primary (all reads -> primary) | read_your_writes"""
    rng = random.Random(seed)
    stale = 0
    for _ in range(users):
        lags = [rng.expovariate(1 / mean_lag_ms) for _ in range(REPLICAS)]    # how far behind each replica is
        check_after = rng.uniform(300, 3000)                                    # user opens balance 0.3-3 s later
        if strategy == "primary" or (strategy == "read_your_writes" and check_after < sticky_s * 1000):
            continue                                                            # primary is always up to date
        if check_after < rng.choice(lags):
            stale += 1
    if strategy == "replicas":
        primary_ops = WRITES_PER_S
    elif strategy == "primary":
        primary_ops = WRITES_PER_S + READS_PER_S
    else:   # only the people who JUST wrote read from the primary (about 2 balance checks each in the next 5 s)
        primary_ops = WRITES_PER_S + WRITES_PER_S * 2
    return stale / users, primary_ops / PRIMARY_CAPACITY


if __name__ == "__main__":
    print("You send money, then check your balance 0.3-3 seconds later (100,000 users)\n")
    for label, lag in (("Normal day (replicas ~150 ms behind)", 150), ("Salary day (replicas ~2 s behind)", 2000)):
        stale, load = simulate(lag)
        print(f"{label:40s} saw their OLD balance: {stale:6.1%} | primary load {load:5.0%}")
    print("\nFixes on salary day:")
    for label, strat in (("Read everything from the primary", "primary"), ("Read-your-writes (5 s)", "read_your_writes")):
        stale, load = simulate(2000, strat)
        print(f"{label:40s} saw their OLD balance: {stale:6.1%} | primary load {load:5.0%}")
