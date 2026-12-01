"""Dayo Tries #20: Why your transfer says "Pending".

The bank's payment processor can finish 200 transfers per second.
At 12:00 on salary day, everyone sends money at once: 1,000 transfers per second for 60 seconds.

Without a queue: if the processor is full, your request is rejected ("Transaction failed").
With a queue:    your request is saved in a line ("Pending"), and processed in order as soon as possible.
"""
from collections import deque

CAPACITY = 200          # transfers processed per second
NORMAL, SPIKE = 120, 1000
SPIKE_START, SPIKE_END, SIM_END = 60, 120, 1500
MAX_INFLIGHT = 200      # without a queue, the processor can only hold one second of work


def arrivals(t):
    return SPIKE if SPIKE_START <= t < SPIKE_END else NORMAL


def no_queue():
    sent = failed = 0
    for t in range(SIM_END):
        a = arrivals(t); sent += a
        failed += max(0, a - MAX_INFLIGHT)
    return failed / sent, failed


def with_queue():
    q = deque()                    # (arrival second, count)
    waits, total, timeline = [], 0, []
    for t in range(SIM_END):
        q.append([t, arrivals(t)])
        budget = CAPACITY
        while budget and q:
            take = min(budget, q[0][1])
            waits.append((t - q[0][0], take)); total += take
            q[0][1] -= take; budget -= take
            if q[0][1] == 0:
                q.popleft()
        timeline.append(sum(c for _, c in q))
    worst = max(w for w, c in waits if c)
    peak = max(timeline)
    drained = next(t for t in range(SPIKE_END, SIM_END) if timeline[t] == 0)
    spike_users = [(w, c) for w, c in waits if c]
    avg = sum(w * c for w, c in spike_users) / sum(c for _, c in spike_users)
    return worst, peak, drained, avg


if __name__ == "__main__":
    spike_total = (SPIKE_END - SPIKE_START) * SPIKE
    print(f"Salary day 12:00: {SPIKE:,} transfers/second for 60 s ({spike_total:,} transfers). Capacity: {CAPACITY}/s\n")
    share, failed = no_queue()
    print(f"WITHOUT a queue: {failed:,} transfers FAILED ({failed / spike_total:.0%} of the salary-day rush)")
    worst, peak, drained, avg = with_queue()
    print(f"WITH a queue:    0 failed | longest 'Pending' wait: {worst} s ({worst / 60:.1f} min)"
          f" | peak line: {peak:,} transfers | line empty again at {drained - SPIKE_START} s after 12:00")
