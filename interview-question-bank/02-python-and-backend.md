---
module: "Interview Question Bank"
topic: "Revision Questions"
subtopic: "Python, APIs, databases, SQL and testing"
prerequisites: ["README.md"]
difficulty: "intermediate"
tags: ["interview-prep", "python", "backend", "sql", "question-bank"]
status: "unread"
---
# 2. Python and backend fundamentals

AI engineer roles at this level are software roles first. Expect Python depth, API design and database questions, often in a "build a small service" round. ★ = asked very often. Deeper notes: [Python patterns for AI](../ai-engineering/02-python-and-api-foundations/01-python-patterns-for-ai.md), [async and resilience](../ai-engineering/02-python-and-api-foundations/02-async-concurrency-and-resilience.md), [SQL for interviews](../ml/02-data/04-sql-for-interviews.md).

## A. Python language

**Q1 [Easy] ★ List vs tuple vs set vs dict.** List: ordered, mutable. Tuple: ordered, immutable, hashable if its items are. Set: unique, unordered, O(1) membership. Dict: key-value, insertion-ordered since 3.7, O(1) average lookup.

**Q2 [Medium] ★ What is the GIL and what does it mean for you?** One thread runs Python bytecode at a time in CPython. CPU-bound work: use multiprocessing or native libraries (NumPy, PyTorch release the GIL). I/O-bound work (LLM API calls): threads or asyncio work well. Python 3.13 has an experimental free-threaded build.

**Q3 [Medium] ★ asyncio vs threads vs processes.** asyncio: one thread, cooperative, best for many concurrent network calls (fan-out to an LLM API). Threads: blocking I/O libraries. Processes: CPU-bound work. Trap: a blocking call (requests, time.sleep) inside async code freezes the event loop; use httpx/aiohttp or run_in_executor.

**Q4 [Medium] ★ Generators and why they matter.** Lazy iteration with yield; O(1) memory for streaming large files or LLM token streams. Generator expressions vs list comprehensions.

**Q5 [Medium] Decorators.** A function that wraps another; used for retries, timing, caching (functools.lru_cache), auth. Use functools.wraps to keep the name and docstring.

**Q6 [Medium] Context managers.** with handles setup and teardown (files, locks, DB sessions); write one with __enter__/__exit__ or contextlib.contextmanager.

**Q7 [Medium] ★ Mutable default argument trap.** def f(x=[]) shares one list across calls. Use None and create inside.

**Q8 [Medium] Shallow vs deep copy.** copy.copy copies the outer object only; copy.deepcopy copies nested objects.

**Q9 [Medium] `is` vs `==`.** Identity vs equality. Small ints and some strings are cached, so `is` can look like it works; never rely on it.

**Q10 [Medium] How does a dict work?** Hash table with open addressing; keys must be hashable; average O(1), worst O(n) on collisions.

**Q11 [Medium] Type hints and Pydantic.** Hints are not enforced at runtime; Pydantic validates and parses at runtime, which is why it's used for API payloads and LLM structured output.

**Q12 [Hard] Memory leaks in long-running Python services.** Growing caches, global lists, reference cycles with __del__, holding big tensors in closures. Find with tracemalloc or objgraph.

## B. APIs and web services

**Q13 [Easy] ★ REST basics: methods and status codes.** GET (read, safe), POST (create), PUT (replace, idempotent), PATCH (partial), DELETE (idempotent). 200, 201, 204, 400, 401, 403, 404, 409, 422, 429, 500, 503.

**Q14 [Medium] ★ What is idempotency and how do you make POST idempotent?** Same request repeated gives the same effect. Client sends an Idempotency-Key; the server stores the key with the result and returns the stored result on retries. Critical for agents that call tools which write.

**Q15 [Medium] ★ How would you build an LLM-backed API in FastAPI?** Async endpoint, Pydantic request/response models, httpx async client with timeouts, retries with backoff, streaming via SSE (StreamingResponse), auth, rate limiting per user, structured logging with a request id, health and readiness endpoints.

**Q16 [Medium] ★ SSE vs WebSockets for streaming LLM output.** SSE: one-way server to client over HTTP, simple, auto-reconnect, enough for token streaming. WebSockets: two-way, for voice or collaborative apps.

**Q17 [Medium] Authentication vs authorisation; JWT vs sessions.** AuthN = who you are, AuthZ = what you may do. JWT is stateless and signed (hard to revoke early); sessions are server-side state (easy to revoke).

**Q18 [Medium] Pagination.** Offset/limit is simple but slow and unstable for deep pages; cursor (keyset) pagination is stable and fast.

**Q19 [Medium] ★ Caching layers.** Client, CDN, app cache (Redis), DB cache. Strategies: cache-aside, write-through, TTLs. Invalidation is the hard part. For LLMs: exact-match cache and semantic cache.

**Q20 [Hard] Handling a slow downstream service.** Timeouts, retries with jitter only on retryable errors, circuit breaker, bulkheads (separate pools), fallback response, queue the work and process async.

## C. Databases

**Q21 [Medium] ★ SQL vs NoSQL.** SQL: schema, joins, transactions, strong consistency. NoSQL: flexible schema, horizontal scale, specific access patterns (key-value, document, wide-column). Choose by access pattern and consistency needs.

**Q22 [Medium] ★ How does an index speed up a query and what does it cost?** B-tree index turns a scan into O(log n) lookups; costs extra writes and storage. Composite index order matters (leftmost prefix).

**Q23 [Medium] ACID and isolation levels.** Atomicity, consistency, isolation, durability. Read committed, repeatable read, serializable; anomalies: dirty read, non-repeatable read, phantom.

**Q24 [Medium] ★ SQL: top N per group.** ROW_NUMBER() OVER (PARTITION BY group ORDER BY value DESC) and filter rn ≤ N. Know RANK vs DENSE_RANK.

**Q25 [Medium] SQL: running total and day-over-day change.** SUM(x) OVER (ORDER BY day); LAG(x) OVER (ORDER BY day).

**Q26 [Medium] What is the N+1 query problem?** Loading a list, then one query per item. Fix with joins or eager loading.

**Q27 [Medium] Postgres with pgvector vs a dedicated vector DB.** pgvector: one system, transactions, joins with metadata, fine to a few million vectors. Dedicated (Qdrant, Pinecone, Weaviate): better filtered search at scale, sharding, managed ops.

## D. Engineering practice

**Q28 [Medium] ★ How do you test code that calls an LLM?** Unit-test the deterministic parts; mock the client for contract tests; record-and-replay fixtures; an eval suite with thresholds for quality; seed and temperature 0 where possible, but don't assume determinism.

**Q29 [Medium] Docker basics asked in AI roles.** Layer caching (copy requirements before code), multi-stage builds, slim base images, no secrets in images, non-root user, health checks.

**Q30 [Medium] Git: merge vs rebase.** Merge keeps history with a merge commit; rebase rewrites onto a new base for a linear history. Never rebase shared branches.

**Q31 [Medium] Logging, metrics, tracing.** Logs: events. Metrics: aggregated numbers (latency p95, error rate). Traces: one request across services. OpenTelemetry covers all three.
