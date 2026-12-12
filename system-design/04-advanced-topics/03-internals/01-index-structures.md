---
module: "System Design / Advanced Topics"
topic: "Index Structures"
subtopic: "B-tree, hash, LSM-tree, inverted index, composite and covering indexes, planner selectivity"
prerequisites: ["../../01-foundations/03-database-foundations/01-databases.md", "../../03-scaling/02-database-internals.md"]
difficulty: "intermediate"
tags: ["indexes", "b-tree", "lsm-tree", "inverted-index", "databases", "internals"]
status: "unread"
---

# Index Structures

```mermaid
flowchart TD
    Q["Query shape"] --> E{"Exact match only?"}
    E -->|"yes"| H["Hash index (O(1) lookup)"]
    E -->|"no"| R{"Range / ORDER BY?"}
    R -->|"yes, read-heavy"| B["B-tree (in-place pages)"]
    R -->|"yes, write-heavy"| L["LSM-tree (memtable + SSTables)"]
    R -->|"text / arrays / JSON"| I["Inverted index (term to postings)"]
```

## 1. The Problem & Intuition

The [database foundations](../../01-foundations/03-database-foundations/01-databases.md) lesson established that a database is mostly a storage engine plus a query planner; this lesson opens the storage engine and shows what the index structures inside it actually look like.

A table of one billion rows with no index answers `WHERE id = 450` by reading every row. At 100 bytes per row that is 100 GB; even at 1 GB/s of sequential disk bandwidth the **full table scan** takes about 100 seconds for a query that should take a millisecond. An index trades extra storage and slower writes for the ability to jump straight to the answer, like a library catalogue that says "Harry Potter, shelf 4, row 2" instead of making you walk every shelf.

The catch is that no single index structure serves every query shape. Exact-match lookups, range scans, sorted output, full-text search, and write-heavy ingest each pull the design in a different direction, so the senior question is never "do we have an index?" but "which structure matches this access pattern, and what does it cost on the write path?"

## 2. First-Principles Mechanics

### B-tree: sorted pages with high fan-out

A B-tree (strictly a B+tree in PostgreSQL and InnoDB) stores keys sorted in fixed-size pages, typically 8 KB (PostgreSQL) or 16 KB (InnoDB). Internal pages hold separator keys plus child pointers; leaf pages hold the keys and either the row (clustered, InnoDB) or a pointer to the row (heap, PostgreSQL), and are linked left-to-right. Because a page holds hundreds of entries, fan-out is huge and the tree is shallow, so one lookup is a handful of page reads. Range queries work because the leaf level is sorted: find the lower bound, then follow leaf links until the upper bound. The cost is on writes: an insert must land in the right leaf, and a full leaf splits, which can cascade upward. These are **in-place random writes**, and every secondary index on the table repeats the work.

### Hash index

A hash function maps the key to a bucket, giving O(1) expected exact-match lookup. Adjacent keys land in unrelated buckets, so a hash index cannot serve range scans, prefix matches, or `ORDER BY`. Redis and in-memory hash tables are the typical home; PostgreSQL supports hash indexes but they are rarely preferred over a B-tree.

### LSM-tree: turn random writes into sequential ones

An LSM-tree (Cassandra, RocksDB, LevelDB) appends each write to a write-ahead log and an in-memory sorted **memtable**. When the memtable fills it is flushed as an immutable sorted **SSTable**. Background **compaction** merges SSTables, discards overwritten values and tombstones, and bounds read cost. A read checks the memtable and then candidate SSTables; **Bloom filters** let it skip files that definitely do not contain the key ([Bloom filter](../../02-building-blocks/02-performance/04-bloom-filter.md)).

| | B-tree (PostgreSQL, InnoDB) | LSM-tree (Cassandra, RocksDB) |
|---|---|---|
| Write path | Find leaf, modify page in place (random I/O), WAL for durability | Append to WAL and memtable, flush sequentially |
| Write amplification | Page rewrites plus splits | Compaction rewrites data several times, but sequentially |
| Read path | One root-to-leaf traversal | Memtable plus several SSTables, Bloom filters mitigate |
| Space | Fragmentation after splits | Temporary space amplification during compaction |
| Best for | Read-heavy, range-heavy OLTP | Write-heavy ingest, time-series |

Rough numbers make the tradeoff concrete. With leveled compaction and a size ratio of 10 between levels, each byte is rewritten about 10 times per level it descends, so write amplification of 10 to 30x is normal for RocksDB-style leveled LSM, while size-tiered compaction (Cassandra's default) writes less (around 4 to 8x) but probes more SSTables per read. A B-tree rewrites a whole 8 KB or 16 KB page to change one 100-byte row, which is also roughly 80 to 160x on paper, partly absorbed by the buffer pool coalescing several changes before the page is flushed. Random keys (UUIDv4) make B-tree inserts hit arbitrary leaves, evicting hot pages and splitting at roughly 50% fill, while monotonic keys (auto-increment, UUIDv7, ULID) append to the right-most leaf and stay cache-friendly.

The one-liner: B-trees optimise reads with in-place random writes; LSM-trees optimise writes by making them sequential and pay the bill at read and compaction time.

### Inverted index

A normal index maps document to contents; an inverted index maps **term to postings list**. Real postings store `(docID, term frequency, positions)`, are delta-encoded and compressed, and carry skip pointers so intersecting `quick` and `fox` does not walk every entry. Ranking uses TF-IDF or BM25 over term and document frequencies; positions enable phrase queries. Elasticsearch/Lucene are built on this ([Elasticsearch internals](09-elasticsearch-internals.md)); PostgreSQL's **GIN** index is the same idea for arrays, JSONB and `tsvector`.

### Composite, covering, partial and specialised indexes

An index on `(a, b, c)` is one structure sorted by `a`, then `b`, then `c`. It serves `a=?`, `a=? AND b=?`, and a range on the last used column, but not `b=?` alone (the **leftmost-prefix rule**). Put equality columns before the range column: `(status, created_at)` serves `status='X' AND created_at > T`; the reverse order does not. If the index holds every column the query needs (key columns or `INCLUDE`), the database answers from the index alone, a **covering / index-only scan**, avoiding the heap trip (and InnoDB's double lookup, see [MySQL internals](07-mysql-internals.md)). Other tools: **partial indexes** (`WHERE status='active'`), **expression indexes** (`lower(email)`), **GiST/SP-GiST** for geospatial and nearest-neighbour, and **bitmap scans** that combine several medium-selectivity indexes.

### When the planner ignores your index

The planner compares estimated cost, and random index I/O is more expensive per page than sequential scanning (PostgreSQL's default `random_page_cost` is 4.0 against `seq_page_cost` 1.0). A low-selectivity predicate, stale statistics (`ANALYZE` not run after a bulk change), or a function wrapping the column (`WHERE lower(email)=...` against a plain index) each lead to a sequential scan.

## 3. Worked Numerical / Trace Example

### Tree height for one billion rows

Assume an 8 KB page and 16-byte index entries (8-byte key, 8-byte pointer), giving roughly 500 entries per page after overhead and fill factor.

```text
Level 1 (root)     :                1 page   ->            500 children
Level 2            :              500 pages ->        250,000 children
Level 3            :          250,000 pages ->    125,000,000 children
Level 4 (leaves)   :      125,000,000 pages ->  62.5 billion entries >= 1 billion
Height needed      : 4 levels (500^3 = 125M < 1B <= 500^4)
```

A lookup reads 4 pages. The root and level 2 (501 pages, about 4 MB) are always cached, so a real lookup is one or two disk reads, roughly 0.1 to 0.2 ms on SSD, against about 100 s for the full scan.

Leaf storage: 1 billion entries at about 500 per leaf is 2 million leaf pages, about 16 GB. That is the "tiny amount of space" an index costs, and it is why you cannot index every column.

### Why the planner picks a sequential scan

Table of 10 million rows, 100 bytes each, about 81 rows per 8 KB page, so about 123,000 heap pages. Query matches 1% of rows (100,000 rows) scattered across the table.

```text
Index scan : up to 100,000 random heap page reads x 4.0 = 400,000 cost units
Seq scan   : 123,000 sequential page reads x 1.0         = 123,000 cost units
```

The sequential scan wins even at 1% selectivity when matches are scattered. That is why indexing `gender` or a boolean is useless, and why a high-cardinality column or a partial index is the right tool.

### Leftmost-prefix trace

Index `(country, city, created_at)`:

| Query predicate | Uses index? | Why |
|---|---|---|
| `country='IN'` | Yes | Leftmost prefix |
| `country='IN' AND city='Pune'` | Yes | Two-column prefix |
| `country='IN' AND created_at > T` | Partially | Seeks on `country`; `created_at` is filtered, not seeked, because `city` is skipped |
| `city='Pune'` | No | Leftmost column skipped |

## 4. Minimal Code / Config / Execution Pattern

```sql
-- Composite index: equality column first, range column last
CREATE INDEX idx_orders_status_created ON orders (status, created_at);

-- Covering index: the query is answered without touching the heap
CREATE INDEX idx_orders_cover ON orders (customer_id) INCLUDE (total, status);

-- Partial index: tiny index over the hot subset
CREATE INDEX idx_orders_active ON orders (created_at) WHERE status = 'active';

-- Expression index so lower(email) lookups can use an index
CREATE INDEX idx_users_email_lower ON users (lower(email));

-- GIN index for JSONB containment / full-text
CREATE INDEX idx_docs_tags ON docs USING GIN (tags_jsonb);

-- Verify: look for Index Only Scan vs Seq Scan, and row estimate vs actual
EXPLAIN (ANALYZE, BUFFERS)
SELECT total, status FROM orders WHERE customer_id = 42;
```

A minimal inverted index with intersection shows the term-to-postings idea:

```python
from collections import defaultdict

def build(docs):
    index = defaultdict(list)
    for doc_id, text in docs.items():
        for term in set(text.lower().split()):
            index[term].append(doc_id)
    for postings in index.values():
        postings.sort()
    return index

def search(index, query):
    lists = [set(index.get(t, [])) for t in query.lower().split()]
    return sorted(set.intersection(*lists)) if lists else []

docs = {1: "the quick brown fox", 2: "fox in the box", 4: "quick quick"}
print(search(build(docs), "quick fox"))  # [1]
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Index never used | Query still scans the whole table | Leftmost column skipped, function on column, or low selectivity | Reorder the index, add an expression index, check `EXPLAIN` |
| Bad plan after bulk load | Sudden slowdown, wrong row estimates | Stale planner statistics | Run `ANALYZE` after large data changes |
| Slow writes | INSERT/UPDATE latency grows with each added index | Every index is updated on every write | Drop unused indexes, use partial indexes |
| Double lookup | Index hit but still heap I/O | Query needs columns not in the index | Add `INCLUDE` columns for the hot query |
| Read latency creeping up on LSM store | More SSTables probed per read | Compaction behind or wrong strategy | Tune compaction, rely on Bloom filters, add capacity |
| Huge index footprint | Index larger than the table, RAM no longer holds hot pages | Indexing every column | Index only for real query shapes |

What breaks first in practice is write throughput: every added index multiplies the write cost and the hot index pages must fit in RAM. The second failure is a "missing" index that exists but is silently skipped by the planner, so always confirm with `EXPLAIN` rather than assuming.

## 6. Interview Angles

**[Easy] What is the difference between a B-tree index and a hash index?**
A B-tree stores sorted keys in a balanced, shallow tree, so it serves equality, range queries and `ORDER BY`. A hash index maps the key to a bucket, giving O(1) exact-match lookups but no ordering, so no ranges.
**Cross-questions to expect:** Why is B-tree height only about 4 for a billion rows? Can a hash index serve `LIKE 'abc%'`?
**Trap:** Saying hash is "always faster", when a B-tree lookup with cached upper levels is already one or two I/Os and also covers ranges.

**[Medium] You have an index on `(a, b)` and the query filters only on `b`. Is the index used? Why might a new index not speed a query up?**
Normally no: the index is sorted by `a` first, so `b`-only lookups cannot seek (leftmost-prefix rule). Reorder the index or add one leading with `b`. A new index may not help because of low selectivity (the planner prefers a sequential scan), stale statistics, a function wrapping the column, or because the query needs columns outside the index so it still pays heap trips.
**Cross-questions to expect:** How do you design an index for `status = ? AND created_at > ?`? What is a covering index?
**Trap:** Putting the range column first in a composite index.

**[Hard] Why is Cassandra fast at writes yet may need several reads per lookup, and how does that compare to PostgreSQL?**
Cassandra is an LSM-tree: writes append to the commit log and memtable (sequential I/O, no read-before-write), flushed to immutable SSTables. A read may check the memtable and several SSTables, merged by timestamp; Bloom filters and compaction bound the cost. PostgreSQL's B-tree modifies pages in place (random I/O, and MVCC adds tuple and index writes) but reads are a single traversal.
**Cross-questions to expect:** What is write amplification in each? How does compaction strategy change read/write balance? When would you choose RocksDB over InnoDB?
**Trap:** Claiming LSM is "just faster". It moves cost to read and compaction time and adds space amplification.

**[Medium] How does Elasticsearch do full-text search quickly, and how does ranking work?**
It tokenises on ingest and builds an inverted index mapping each term to a compressed postings list of `(docID, frequency, positions)`. A multi-term query intersects postings lists, using skip pointers, then scores with BM25 or TF-IDF; positions enable phrase queries.
**Cross-questions to expect:** Why is deleting a document costly? How does sharding affect IDF?
**Trap:** Describing it as scanning documents for the word.

## 7. Takeaways & Connections

- Pick the structure from the query shape: hash for exact match, B-tree for range and read-heavy, LSM for write-heavy, inverted for text.
- A B-tree stays about four levels deep at a billion rows because fan-out is in the hundreds; the upper levels live in cache.
- Composite order is equality columns first, range last; skipping the leftmost column disables the index.
- The planner is cost-based: low selectivity, stale stats and wrapped columns all lead to sequential scans, so verify with `EXPLAIN`.
- Every index taxes every write; index for real queries only.

Related lessons: [Database internals](../../03-scaling/02-database-internals.md), [Databases foundations](../../01-foundations/03-database-foundations/01-databases.md), [Bloom filters](../../02-building-blocks/02-performance/04-bloom-filter.md), [PostgreSQL internals](06-postgresql-internals.md), [MySQL internals](07-mysql-internals.md), [Cassandra internals](05-cassandra-internals.md), [Elasticsearch internals](09-elasticsearch-internals.md).

Applied in: [Autocomplete](../../05-hld-problems/01-easy/autocomplete.md), [Typeahead search](../../05-hld-problems/02-medium/typeahead-search.md), [RAG system](../../05-hld-problems/03-hard/rag-system.md), [Web search engine](../../05-hld-problems/03-hard/search-system.md).
