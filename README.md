<div align="center">

# 🧠 Tiny Intelligence

**Tiny experiments. Real intelligence. Surprising results.**

Neural networks, learning agents, simulations and algorithms, built from first principles,
run for real, and explained in under 60 seconds.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-arrays-013243?logo=numpy&logoColor=white)
![C](https://img.shields.io/badge/C-performance-A8B9CC?logo=c&logoColor=black)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

</div>

---

## Why this exists

Most "AI content" is someone typing into a chatbot. This repo is the opposite: every experiment here
**builds the intelligence itself**, trains or simulates it, measures it honestly, and then tries to break it.

Each experiment is a short video in the **Dayo Tries** series. Every number shown on screen comes from running the code in this repo.

## 🔬 The experiments

| # | Experiment | What it shows | Key result |
|---|-----------|---------------|------------|
| 33 | [**Vibe Check #13: I logged out, and my login still worked**](33-vibe-check-logout-token) | Security: session revocation, token expiry | copied token worked after logout, password change, **day 29**; fixed: rejected at once |
| 32 | [**Vibe Check #12: One comment stole everyone's login**](32-vibe-check-stored-xss) | Security: stored XSS, output escaping, HttpOnly, CSP | **20 of 20** sessions stolen by one comment; fixed: **0** |
| 31 | [**Vibe Check #11: I made myself admin by adding one word**](31-vibe-check-mass-assignment) | Security: mass assignment, field allowlists | **12 of 12** forbidden fields accepted; fixed: **0** |
| 30 | [**Vibe Check #10: A stranger can run up your AI bill**](30-vibe-check-ai-bill) | Security: rate limiting, quotas, cost controls for AI features | open endpoint: **$1,638** from one bot; fixed: **$0.15** |
| 29 | [**Vibe Check #9: Nobody paid, but my store shipped**](29-vibe-check-fake-payment) | Security: webhook signatures (HMAC), replay protection | **100 fake orders paid in <0.1 s**; fixed: **0 of 1,000** forged webhooks |
| 28 | [**Vibe Check #8: I logged in as admin without the password**](28-vibe-check-sql-injection) | Security: SQL injection, parameterized queries | **7 of 8** bypasses + **1,000 users dumped in 8 ms**; fixed: **0** |
| 27 | [**Vibe Check #7: I took over an account with the "Forgot password" button**](27-vibe-check-reset-code) | Security: brute force, password reset flows, attempt limits, secure randomness | 4-digit code: **5 of 5 accounts** taken in **~4 s**; fixed: **0 of 1,000** attacks |
| 26 | [**Vibe Check #6: I bought a $999 phone for $1 on my own app**](26-vibe-check-price-tampering) | Security: never trust the client, server-side pricing, input validation | $1 and $0 phones accepted; bots took **all 50 phones in under a second**; fixed: **0 of 1,000** tampered carts got through |
| 25 | [**Vibe Check #5: Your app stores passwords like this?!**](25-vibe-check-passwords) | Security: password hashing, salting, slow hashes vs. fast hashes | Fast hash: **61% cracked in ~1 ms**; slow + salted: **~180 million× slower** |
| 24 | [**Vibe Check #4: It works for 1 user. What about 100 at once?**](24-vibe-check-load-test) | Performance: load testing, N+1 queries, pagination | Quick version: **100% failed** at 50 users; fixed: **129 ms** at 100 |
| 23 | [**Vibe Check #3: AI deleted my database**](23-vibe-check-database-disaster) | Databases: destructive queries, staging copies, backups & restore | "Remove test accounts" deleted **215 real customers**; staging copy caught it first |
| 22 | [**Vibe Check #2: Your secret key is in your website**](22-vibe-check-leaked-key) | Security: secrets management, backend proxies, rate limits | Key found in **14 ms**; **12,921** requests on your bill in 10 s |
| 21 | [**Vibe Check #1: I hacked my own app by changing ONE number**](21-vibe-check-idor) | Security: broken access control (IDOR), secrets management, password hashing, authentication vs. authorization | **1,000 users** leaked in **0.72 s**; one-line fix blocked **999** |
| 20 | [**Why your transfer says "Pending"**](20-message-queue) | System design: message queues, backpressure, spike handling | Salary-day rush: **48,000 failed** without a queue, **0 failed** with one |
| 19 | [**Why you get debited twice**](19-double-debit) | System design: retries, at-least-once delivery, idempotency keys | Salary day: **15%** double-debited; idempotency key: **0%** |
| 18 | [**Why your bank shows your OLD balance after a transfer**](18-replication-lag) | System design: primary/replica databases, replication lag, read-your-writes | Salary day: **47%** saw an old balance; read-your-writes: **0%** |
| 17 | [**Consistent hashing: adding servers without chaos**](17-consistent-hashing) | System design: hashing, sharding, virtual nodes | Adding 1 server moved **91%** of data… consistent hashing moved **9.6%** |
| 16 | [**How a rate limiter stops a DDoS attack**](16-rate-limiter) | System design: token-bucket rate limiting, DDoS, botnets | Real users served **5% → 100%**… until a botnet of polite bots shows up |
| 15 | [**Why databases need indexes**](15-database-indexes) | System design: database indexes, query plans, read/write trade-offs | One line of SQL: **161×** faster reads… **6.5×** slower writes |
| 14 | [**I built a cache. My app got 240,000× faster… kind of**](14-caching) | System design: LRU caching, hit rates, Zipf traffic, stale data | Cache hit **240,000×** faster, whole app only **3.3×**, plus a cache that lied about ratings |
| 13 | [**Why bank apps crash on salary day**](13-salary-day-servers) | System design: queueing theory, load balancing, tail latency | 99% busy = **60× slower**; smart load balancing = **5× faster** on the same servers |
| 12 | [**Evolving danfo drivers with natural selection**](12-danfo-evolution) | Genetic algorithms, neuroevolution, emergent behaviour | 51 m → **284 m** per trip; they evolved to drive slow **99.8%** of the time |
| 11 | [**An AI that reads your rock-paper-scissors habits**](11-rock-paper-scissors-ai) | Markov models, sequence prediction, why randomness is unbeatable | Beat human-like players **57% vs 20%**, stuck at **33%** against pure randomness |
| 10 | [**Building an AI that catches scam SMS**](10-scam-sms-detector) | Naive Bayes from scratch, text classification, false positives vs. false negatives | **89%** accurate… but flagged a real salary alert as **100% scam** |
| 09 | [**Teaching an AI to cross a Lagos road**](09-lagos-road-ai) | Reinforcement learning (Q-learning), reward design, reward hacking | Hit rate **86% → 3%**… then it learned to **never cross at all** |
| 02 | [**Teaching a neural network to read handwriting**](02-handwriting-ai) | Neural networks, train/test split, dataset bias | 96.7% accuracy… but it read a Nigerian-style "1" as a **2** |
| 08 | [**Training a language model on Nigerian Pidgin**](08-pidgin-ai) | N-gram language models, overfitting vs. underfitting | Small data either talks nonsense or **copies 48%** of its training set |
| 06 | [**Simulating phantom traffic jams**](06-phantom-traffic-jam) | Agent-based simulation (Nagel–Schreckenberg) | Removing random braking cut stopped cars from **30.6% → 1.2%** |
| 03 | [**How fast can a laptop guess a password?**](03-password-cracker) | Brute-force search, hashing, security engineering | 4-digit PIN: **0.001 s** · 5-word passphrase: **368,000+ years** |
| 07 | [**Is shuffle actually random?**](07-is-shuffle-random) | Probability, Monte Carlo (100,000 trials), UX vs. true randomness | **99.99%** of truly random shuffles cluster an artist |
| 05 | [**Optimal naira change**](05-naira-change) | Greedy vs. dynamic programming, proof by exhaustive check | Greedy was optimal for all **20,000** amounts |
| 04 | [**Counting to a billion**](04-count-to-a-billion) | Interpreted vs. compiled code, compiler optimisation, math | Python **63 s** → C **1.9 s** → `gcc -O2` **0 s** |
| 01 | [**The worst way to sort numbers**](01-worst-way-to-sort) | Algorithmic complexity: O(n log n) vs. O(n²) vs. O(n·n!) | Bubble sort ≈ **7.5 h** for 1M items; bogosort ≈ **100,000+ years** for 20 |

## ⚡ Quick start

```bash
git clone https://github.com/Hashimdev-spec/tiny-intelligence.git
cd tiny-intelligence
pip install -r requirements.txt

cd 02-handwriting-ai && python digits_ai.py
```

Every folder is self-contained, with its own README explaining the experiment, how to run it and what I found.
Timings will differ on your machine, and that's part of the fun.

## 🛠️ Skills on display

- **Machine learning:** neural networks, language models, reinforcement learning, overfitting and dataset bias
- **Simulation and modelling:** agent-based systems, Monte Carlo experiments, genetic algorithms
- **Algorithms and complexity:** greedy vs. dynamic programming, sorting, brute-force search
- **System design:** queueing theory, load balancing, tail latency (p99), caching, database indexing, rate limiting, consistent hashing, replication, idempotency, message queues
- **Performance engineering:** Python vs. NumPy vs. C, compiler optimisation
- **Security fundamentals:** hashing, password entropy, why passphrases win, broken access control (IDOR), secrets management, password hashing, server-side validation (never trust the client), brute-force protection, SQL injection, webhook signatures, cost limits for AI features, mass assignment, XSS, session revocation
- **Communicating technical ideas:** every experiment is explained for a general audience in under a minute

## 👋 About me

I'm **Hasheem**, a software engineer from Kano, Nigeria, building mobile and web products with
**Flutter, Next.js/React and Firebase**, and exploring AI one experiment at a time.

📺 Watch the experiments: **@dayodeploys** on TikTok, YouTube and Instagram
💼 Open to collaborations and opportunities · [Connect on LinkedIn](https://www.linkedin.com/in/hashim-aliyu-hashim-71b29529b/)

## 💡 Suggest an experiment

Got an idea Dayo should try? Comment on any video or open an issue. If it can be built and measured, it's fair game.

<sub>MIT licensed · Built with curiosity, Python, and a generator. ⚡</sub>
