"""Dayo Tries #16: How a rate limiter stops a DDoS attack.

A server that can handle 100 requests per second.
200 normal users send about 50 requests per second in total.
Requests that wait more than 2 seconds time out ("network error").
Then an attacker floods the server, and we try a token-bucket rate limiter.
"""
import random
from collections import deque

CAPACITY = 100          # requests the server can finish per second
TIMEOUT = 2.0           # seconds before the user's app gives up
DT = 0.01               # simulation step (10 ms)


class TokenBucket:
    """each IP gets a bucket of tokens. Every request costs 1 token. Tokens refill at `rate` per second.
    Empty bucket = request rejected instantly (HTTP 429: too many requests)."""
    def __init__(self, rate, burst):
        self.rate, self.burst, self.buckets = rate, burst, {}

    def allow(self, ip, now):
        tokens, last = self.buckets.get(ip, (self.burst, now))
        tokens = min(self.burst, tokens + (now - last) * self.rate)
        if tokens >= 1:
            self.buckets[ip] = (tokens - 1, now); return True
        self.buckets[ip] = (tokens, now); return False


def simulate(attack=None, limiter=None, seconds=60, seed=0):
    """attack: None | ("single", requests_per_second) | ("botnet", n_bots, requests_per_second_each)"""
    rng = random.Random(seed)
    users = [f"user{i}" for i in range(200)]
    queue = deque()                       # (arrival time, is_normal_user)
    served = timed_out = blocked_bot = blocked_user = sent = 0
    budget = 0.0
    t = 0.0
    while t < seconds:
        arrivals = []
        for u in users:                    # each normal user: ~0.25 requests per second
            if rng.random() < 0.25 * DT:
                arrivals.append((u, True))
        if attack:
            if attack[0] == "single":
                k = int(attack[1] * DT) + (rng.random() < (attack[1] * DT) % 1)
                arrivals += [("bot", False)] * k
            else:
                n_bots, each = attack[1], attack[2]
                for b in range(n_bots):
                    if rng.random() < each * DT:
                        arrivals.append((f"bot{b}", False))
        rng.shuffle(arrivals)                  # requests within the same 10 ms arrive in random order
        for ip, normal in arrivals:
            if normal:
                sent += 1
            if limiter and not limiter.allow(ip, t):
                if normal:
                    blocked_user += 1
                else:
                    blocked_bot += 1
                continue
            queue.append((t, normal))
        budget += CAPACITY * DT            # server works through the queue
        while budget >= 1 and queue:
            arr, normal = queue.popleft()
            if t - arr > TIMEOUT:          # user already gave up; wasted work is skipped
                if normal:
                    timed_out += 1
                continue
            budget -= 1
            if normal:
                served += 1
        t += DT
    timed_out += sum(1 for _, n in queue if n)
    return dict(success=served / sent, sent=sent, blocked_bot=blocked_bot, blocked_user=blocked_user)


if __name__ == "__main__":
    rows = [
        ("Normal day", None, None),
        ("Attack: 1 bot, 2,000 req/s", ("single", 2000), None),
        ("Attack + rate limiter (5 req/s per IP)", ("single", 2000), TokenBucket(5, 10)),
        ("Botnet: 1,000 bots x 2 req/s", ("botnet", 1000, 2), None),
        ("Botnet + same rate limiter", ("botnet", 1000, 2), TokenBucket(5, 10)),
    ]
    for name, attack, lim in rows:
        r = simulate(attack, lim)
        print(f"{name:42s} normal users served: {r['success']:6.1%}   bot requests blocked: {r['blocked_bot']:>9,}"
              f"   real users blocked: {r['blocked_user']}")
