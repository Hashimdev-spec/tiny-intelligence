"""Dayo Tries #19: Why you get debited twice.

You tap "Send". Your phone sends the request to the bank's server.
Things that go wrong on real networks:
  - the request gets lost on the way      -> the server never saw it (retrying is safe)
  - the server does the transfer, but the RESPONSE gets lost or is too slow
                                          -> your app thinks it failed and retries (or you tap Send again)
Without protection, every retry is a brand-new transfer. That's a double debit.

The fix: an idempotency key. The app attaches one random ID to the transfer and reuses it on every retry.
The server remembers IDs it has already processed and simply returns the first result.
"""
import random, uuid


def run(day, idempotent, transfers=100_000, seed=0, amount=5_000):
    rng = random.Random(seed)
    p_request_lost, p_response_lost, p_slow = day
    seen = {}                                     # idempotency key -> result (the server's memory)
    debits = 0
    double = 0
    money_extra = 0
    for _ in range(transfers):
        key = str(uuid.UUID(int=rng.getrandbits(128)))
        times_debited = 0
        for attempt in range(3):                  # app retries up to 3 times (user taps again)
            if rng.random() < p_request_lost:
                continue                          # never reached the server
            if idempotent and key in seen:
                result = seen[key]                # already done: return the same answer, no new debit
            else:
                times_debited += 1; debits += 1
                result = "ok"
                if idempotent:
                    seen[key] = result
            if rng.random() < p_response_lost + p_slow:
                continue                          # app never got the answer in time -> retry
            break
        if times_debited > 1:
            double += 1
            money_extra += (times_debited - 1) * amount
    return double / transfers, money_extra


if __name__ == "__main__":
    NORMAL = (0.01, 0.01, 0.01)       # 1% requests lost, 1% responses lost, 1% too slow
    SALARY = (0.03, 0.03, 0.12)       # busy network + slow servers on salary day
    print("100,000 transfers of NGN 5,000\n")
    for name, day in (("Normal day", NORMAL), ("Salary day", SALARY)):
        for idem in (False, True):
            share, extra = run(day, idem)
            tag = "with idempotency key" if idem else "no protection       "
            print(f"{name:11s} {tag}: {share:6.2%} debited twice or more | extra money taken: NGN {extra:,}")
