---
module: "System Design / Low-Level Design"
topic: "Design Search Engine (Inverted Index)"
subtopic: "Positional inverted index, Strategy tokenization & stemming, length-normalized TF-IDF, shortest-first AND intersection, and ReadWriteLock"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/iterator-pattern.md", "../../04-concurrency/producer-consumer.md"]
difficulty: "advanced"
tags: ["06-lld", "lld", "search-engine", "inverted-index", "tf-idf", "java", "tokenization"]
status: "unread"
---

# Design Search Engine (Inverted Index)

```mermaid
classDiagram
    class SearchEngine {
        -index: InvertedIndex
        -documents: Map~String, Document~
        -tokenizer: Tokenizer
        -rwLock: ReentrantReadWriteLock
        +indexDocument(doc) void
        +deleteDocument(docId) void
        +search(query, topK) List
        +searchAnd(query, topK) List
    }
    class InvertedIndex {
        -postings: Map~String, List~
        -docCount: int
        +addPosting(term, posting) void
        +getPostings(term) List
        +removeDoc(docId) void
    }
    class Posting {
        -docId: String
        -termFrequency: int
        -positions: List~Integer~
    }
    class Document {
        -docId: String
        -title: String
        -content: String
        -wordCount: int
    }
    class Tokenizer {
        -stemmer: Stemmer
        +tokenize(text) List
    }
    class Stemmer {
        <<interface>>
        +stem(word) String
    }
    SearchEngine *-- InvertedIndex
    SearchEngine o-- Document
    SearchEngine --> Tokenizer
    InvertedIndex *-- Posting
    Tokenizer --> Stemmer
    Stemmer <|.. NullStemmer
    Stemmer <|.. SimpleSuffixStemmer
```

## 1. The Problem & Intuition

This lesson builds on the [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md) for pluggable tokenization and the [Producer-Consumer](../../04-concurrency/producer-consumer.md) model for concurrent indexing. Asked at Amazon, Google, and LinkedIn. Design an in-memory full-text search engine that indexes documents into a positional inverted index, supports document updates and deletions, handles keyword and boolean `AND` queries, generates contextual snippets, and ranks top-K results using length-normalized TF-IDF.

**Clarifying Q&A and scope:**

- *Core structure?* Positional inverted index mapping `term -> List<Posting(docId, tf, positions)>`.
- *Ranking?* Length-normalized TF-IDF (with BM25 mentioned as the production upgrade).
- *Query modes & updates?* Ranked multi-keyword OR scoring plus shortest-first boolean `AND` intersection; support document updates/deletes cleanly.
- *Text processing?* Lowercase, strip punctuation, remove stopwords, and pluggable `Stemmer` strategy.

**Why naive designs break.** Scanning every document's text per query costs `O(num_docs x avg_len)` and collapses under latency targets. Using raw term counts without dividing by document length lets long keyword-stuffed documents dominate short, focused matches. Applying one stemmer at index time and a different (or missing) stemmer at query time causes `"running"` to miss `"run"`. And updating a document without purging its stale postings leaves ghost hits pointing to deleted or modified text.

## 2. First-Principles Mechanics

### Core entities and TF-IDF scoring

| Entity | Classification | Responsibility |
|---|---|---|
| `SearchEngine` | Facade / Orchestrator | Coordinates indexing, updates, deletion, TF-IDF ranking, snippets, and `ReentrantReadWriteLock` |
| `InvertedIndex` | Index Store | Maps normalized `term` to postings list + tracks document frequency (`df`) |
| `Posting` | Value Record | Stores `(docId, termFrequency, positions[])` for ranking and phrase proximity |
| `Document` | Entity | Holds `docId`, `title`, `content`, and tokenized `wordCount` |
| `Tokenizer` & `Stemmer` | Strategy Pipeline | Lowercases, strips punctuation, filters stopwords, and applies pluggable `Stemmer` |
| `SearchResult` | DTO | Returns `(docId, title, roundedScore, snippet)` |

**Normalized TF-IDF math:**
- `TF(t, d) = termFrequency(t, d) / doc.wordCount` (normalizes for document length).
- `IDF(t) = ln((N + 1) / (df(t) + 1)) + 1` (smoothed so `df = N` stays positive and unseen terms never divide by zero).
- `score(d, q) = sum_{t in q} TF(t, d) * IDF(t)`.

### Patterns applied and indexing tradeoffs

- **Strategy (`Stemmer` inside `Tokenizer`, and `Ranker`):** Allows swapping `NullStemmer`, `SimpleSuffixStemmer`, or `PorterStemmer`, and upgrading TF-IDF to BM25 without changing `SearchEngine`.
- **Boolean `AND` optimization:** Collect posting `Set<String>` per query term, **sort sets ascending by size**, and call `retainAll()` from shortest to longest so rare terms prune candidates immediately.
- **Updates at scale (tombstones vs eager removal):** Eagerly scanning all vocabulary terms on `removeDoc(docId)` is `O(vocab_size)`—fine in-memory for moderate corpora (or `O(doc_terms)` with a forward `docId -> terms` map). In large-scale Lucene-style engines, mark old `docId`s in a **tombstone bitset** (`O(1)` delete) and drop them lazily during background segment compaction.
- **Concurrency:** `ReentrantReadWriteLock` lets parallel `search()` threads read concurrently while `indexDocument()` / `deleteDocument()` acquire the exclusive write lock.

## 3. Worked Numerical / Trace Example

Index three documents (`N = 3`, stopwords `"is"`, `"for"`, `"with"` removed):

- `D1`: `"Python is great for data science"` -> `[python, great, data, science]` (`wordCount = 4`)
- `D2`: `"Data science with Python"` -> `[data, science, python]` (`wordCount = 3`)
- `D3`: `"Java is great for backend"` -> `[java, great, backend]` (`wordCount = 3`)

Query: `"python data science"` -> terms `[python, data, science]`:

| Term | `df` | `IDF = ln((3+1)/(df+1)) + 1` | `D1` Contribution (`tf=1/4`) | `D2` Contribution (`tf=1/3`) | `D3` Contribution |
|---|---|---|---|---|---|
| `python` | `2` | `ln(4/3) + 1 ≈ 1.2877` | `0.25 x 1.2877 = 0.3219` | `0.3333 x 1.2877 = 0.4292` | `0` |
| `data` | `2` | `1.2877` | `0.3219` | `0.4292` | `0` |
| `science` | `2` | `1.2877` | `0.3219` | `0.4292` | `0` |
| **Total** | — | — | **`0.9658`** | **`1.2877`** | **`0.0`** |

Result ranking: **`D2 (1.2877) > D1 (0.9658)`** (`D3` excluded because score is `0`). `D2` wins because it is denser (`3` words vs `4`).

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Set;
import java.util.concurrent.locks.ReentrantReadWriteLock;

class Document {
    private final String docId;
    private final String title;
    private final String content;
    private int wordCount;

    public Document(String docId, String title, String content) {
        this.docId = docId;
        this.title = title;
        this.content = content;
    }

    public String getDocId() { return docId; }
    public String getTitle() { return title; }
    public String getContent() { return content; }
    public int getWordCount() { return wordCount; }
    public void setWordCount(int wordCount) { this.wordCount = wordCount; }
}

class Posting {
    private final String docId;
    private final int termFrequency;
    private final List<Integer> positions;

    public Posting(String docId, int termFrequency, List<Integer> positions) {
        this.docId = docId;
        this.termFrequency = termFrequency;
        this.positions = Collections.unmodifiableList(positions);
    }

    public String getDocId() { return docId; }
    public int getTermFrequency() { return termFrequency; }
    public List<Integer> getPositions() { return positions; }
}

interface Stemmer {
    String stem(String word);
}

class NullStemmer implements Stemmer {
    @Override public String stem(String word) { return word; }
}

class SimpleSuffixStemmer implements Stemmer {
    @Override
    public String stem(String word) {
        if (word.length() > 4 && word.endsWith("ing")) return word.substring(0, word.length() - 3);
        if (word.length() > 3 && word.endsWith("s")) return word.substring(0, word.length() - 1);
        return word;
    }
}

class Tokenizer {
    private static final Set<String> STOP_WORDS = Set.of(
        "the", "is", "a", "an", "in", "of", "and", "or", "to", "for", "with"
    );
    private final Stemmer stemmer;

    public Tokenizer(Stemmer stemmer) {
        this.stemmer = stemmer != null ? stemmer : new NullStemmer();
    }

    public List<String> tokenize(String text) {
        if (text == null || text.isBlank()) return Collections.emptyList();
        String cleaned = text.toLowerCase().replaceAll("[^\\w\\s]", " ").trim();
        if (cleaned.isEmpty()) return Collections.emptyList();
        List<String> out = new ArrayList<>();
        for (String tok : cleaned.split("\\s+")) {
            if (!tok.isEmpty() && !STOP_WORDS.contains(tok)) {
                out.add(stemmer.stem(tok));
            }
        }
        return out;
    }
}

class InvertedIndex {
    private final Map<String, List<Posting>> index = new HashMap<>();
    private final Map<String, Set<String>> forwardTerms = new HashMap<>(); // O(doc_terms) deletion

    public void addPosting(String term, Posting posting) {
        index.computeIfAbsent(term, k -> new ArrayList<>()).add(posting);
        forwardTerms.computeIfAbsent(posting.getDocId(), k -> new HashSet<>()).add(term);
    }

    public List<Posting> getPostings(String term) {
        return index.getOrDefault(term, Collections.emptyList());
    }

    public void removeDoc(String docId) {
        Set<String> terms = forwardTerms.remove(docId);
        if (terms == null) return;
        for (String term : terms) {
            List<Posting> list = index.get(term);
            if (list != null) {
                list.removeIf(p -> p.getDocId().equals(docId));
                if (list.isEmpty()) index.remove(term);
            }
        }
    }
}

class SearchResult {
    private final String docId;
    private final String title;
    private final double score;
    private final String snippet;

    public SearchResult(String docId, String title, double score, String snippet) {
        this.docId = docId;
        this.title = title;
        this.score = score;
        this.snippet = snippet;
    }

    public String getDocId() { return docId; }
    public String getTitle() { return title; }
    public double getScore() { return score; }
    public String getSnippet() { return snippet; }
}

class SearchEngine {
    private final InvertedIndex index = new InvertedIndex();
    private final Map<String, Document> documents = new HashMap<>();
    private final Tokenizer tokenizer;
    private final ReentrantReadWriteLock rwLock = new ReentrantReadWriteLock();

    public SearchEngine(Tokenizer tokenizer) {
        this.tokenizer = tokenizer;
    }

    public void indexDocument(Document doc) {
        rwLock.writeLock().lock();
        try {
            if (documents.containsKey(doc.getDocId())) {
                index.removeDoc(doc.getDocId());
            }
            List<String> tokens = tokenizer.tokenize(doc.getContent());
            doc.setWordCount(tokens.size());
            Map<String, List<Integer>> termPositions = new LinkedHashMap<>();
            for (int pos = 0; pos < tokens.size(); pos++) {
                termPositions.computeIfAbsent(tokens.get(pos), k -> new ArrayList<>()).add(pos);
            }
            for (Map.Entry<String, List<Integer>> e : termPositions.entrySet()) {
                index.addPosting(e.getKey(), new Posting(doc.getDocId(), e.getValue().size(), e.getValue()));
            }
            documents.put(doc.getDocId(), doc);
        } finally {
            rwLock.writeLock().unlock();
        }
    }

    public void deleteDocument(String docId) {
        rwLock.writeLock().lock();
        try {
            if (documents.remove(docId) != null) index.removeDoc(docId);
        } finally {
            rwLock.writeLock().unlock();
        }
    }

    public List<SearchResult> search(String query, int topK) {
        return scoreQuery(query, topK, false);
    }

    public List<SearchResult> searchAnd(String query, int topK) {
        return scoreQuery(query, topK, true);
    }

    private List<SearchResult> scoreQuery(String query, int topK, boolean requireAllTerms) {
        List<String> queryTerms = tokenizer.tokenize(query);
        if (queryTerms.isEmpty() || topK <= 0) return Collections.emptyList();

        rwLock.readLock().lock();
        try {
            int n = documents.size();
            if (n == 0) return Collections.emptyList();

            Set<String> allowedDocs = null;
            if (requireAllTerms) {
                List<Set<String>> sets = new ArrayList<>();
                for (String term : queryTerms) {
                    Set<String> ids = new HashSet<>();
                    for (Posting p : index.getPostings(term)) ids.add(p.getDocId());
                    if (ids.isEmpty()) return Collections.emptyList();
                    sets.add(ids);
                }
                sets.sort(Comparator.comparingInt(Set::size)); // shortest-first intersection
                allowedDocs = new HashSet<>(sets.get(0));
                for (int i = 1; i < sets.size(); i++) allowedDocs.retainAll(sets.get(i));
                if (allowedDocs.isEmpty()) return Collections.emptyList();
            }

            Map<String, Double> scores = new HashMap<>();
            for (String term : queryTerms) {
                List<Posting> postings = index.getPostings(term);
                if (postings.isEmpty()) continue;
                double idf = Math.log((double) (n + 1) / (postings.size() + 1)) + 1.0;
                for (Posting p : postings) {
                    if (allowedDocs != null && !allowedDocs.contains(p.getDocId())) continue;
                    Document doc = documents.get(p.getDocId());
                    if (doc == null || doc.getWordCount() == 0) continue;
                    double tf = (double) p.getTermFrequency() / doc.getWordCount();
                    scores.merge(p.getDocId(), tf * idf, Double::sum);
                }
            }

            // Min-heap of size topK -> O(M log K)
            PriorityQueue<Map.Entry<String, Double>> minHeap = new PriorityQueue<>(
                Comparator.comparingDouble(Map.Entry::getValue)
            );
            for (Map.Entry<String, Double> e : scores.entrySet()) {
                minHeap.offer(e);
                if (minHeap.size() > topK) minHeap.poll();
            }
            List<Map.Entry<String, Double>> top = new ArrayList<>(minHeap);
            top.sort((a, b) -> Double.compare(b.getValue(), a.getValue()));

            List<SearchResult> results = new ArrayList<>();
            for (Map.Entry<String, Double> e : top) {
                Document d = documents.get(e.getKey());
                double rounded = Math.round(e.getValue() * 10000.0) / 10000.0;
                results.add(new SearchResult(d.getDocId(), d.getTitle(), rounded, snippet(d, queryTerms)));
            }
            return results;
        } finally {
            rwLock.readLock().unlock();
        }
    }

    private String snippet(Document doc, List<String> terms) {
        String lower = doc.getContent().toLowerCase();
        for (String term : terms) {
            int idx = lower.indexOf(term);
            if (idx != -1) {
                int start = Math.max(0, idx - 20);
                int end = Math.min(doc.getContent().length(), idx + term.length() + 20);
                return "..." + doc.getContent().substring(start, end) + "...";
            }
        }
        return doc.getContent().substring(0, Math.min(40, doc.getContent().length()));
    }
}

public class SearchEngineDemo {
    public static void main(String[] args) {
        SearchEngine engine = new SearchEngine(new Tokenizer(new NullStemmer()));
        engine.indexDocument(new Document("D1", "Doc 1", "Python is great for data science"));
        engine.indexDocument(new Document("D2", "Doc 2", "Data science with Python"));
        engine.indexDocument(new Document("D3", "Doc 3", "Java is great for backend"));

        List<SearchResult> res = engine.search("python data science", 5);
        assert res.size() == 2;
        assert res.get(0).getDocId().equals("D2") && res.get(0).getScore() > res.get(1).getScore();

        // Boolean AND narrows to docs containing BOTH java and backend
        assert engine.searchAnd("java backend", 5).size() == 1;
        assert engine.searchAnd("python backend", 5).isEmpty();

        // Update D3 to contain Python and verify re-indexing works
        engine.indexDocument(new Document("D3", "Doc 3", "Python backend"));
        assert engine.searchAnd("java", 5).isEmpty();
        assert engine.searchAnd("python backend", 5).size() == 1;
        System.out.println("SearchEngineDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Long-document spam bias | 5,000-word pages always outrank 100-word answers | Unnormalized raw term frequency | Divide TF by `doc.wordCount` (or apply BM25 saturation `k1, b`) |
| Ghost hits after update | Deleted/edited document still matches old terms | Appended new postings without purging old `docId` | Track `forwardTerms` (`O(doc_terms)`) or tombstone bitsets |
| Tokenizer/stemmer skew | Query misses indexed stemmed words | Different normalization at index vs query time | Share the exact same `Tokenizer` pipeline on both paths |
| Stopword scan explosion | Common terms slow `AND` intersection | Intersecting longest posting list first | Filter stopwords + sort `AND` candidate sets smallest-first |
| Concurrent index-vs-search race | `ConcurrentModificationException` during updates | Unsynchronized `HashMap` / `ArrayList` mutations | Guard `SearchEngine` with `ReentrantReadWriteLock` |
| Torn update visible to readers | A search sees a document with no postings, or half of them | Delete and re-add done under two separate lock acquisitions | Keep `removeDoc` and the new postings inside one write-lock section, as `indexDocument` does |
| Duplicate query terms double-count | `"data data"` scores twice as high as `"data"` | `scoreQuery` loops over raw `queryTerms` | Deduplicate query terms (or keep query-term weights deliberately) |
| Snippet misses with stemming | Snippet falls back to the first 40 characters | `snippet()` searches content for the stemmed term, not the surface form | Use stored `positions` to map back to original character offsets |
| Shared `Document` mutation | Re-indexing the same object from two threads corrupts `wordCount` | `setWordCount` mutates the caller's object | Store `wordCount` in the engine's own metadata, or pass immutable documents |

**What breaks first in practice:** **O(vocab) document deletion scans** when indexing updates heavily (solved via forward-index term tracking or Lucene-style tombstones + segment compaction) and **unpruned high-frequency term intersections**.

## 6. Interview Angles

**[Easy] Explain what an inverted index stores, why TF is normalized, and why stopwords are filtered.**
An inverted index maps each normalized term to a list of `Posting(docId, tf, positions)` so lookup avoids scanning documents linearly. Normalizing TF (`tf / wordCount`) prevents verbose documents from dominating concise ones, and removing stopwords (`the`, `is`, `a`) trims index bloat because their IDF approaches zero.
**Cross-questions to expect:** Why store term positions inside `Posting`? What happens if a document is empty?
**Trap:** Using raw `tf` without length normalization or smoothing `IDF` without `+1` (causing `log(N/0)` or `0` edge cases).

**[Medium] Walk through boolean `AND` optimization, pluggable stemming, and efficient updates/deletes.**
Collect posting doc-ID sets per term, sort them ascending by size, and intersect shortest-first so rare terms immediately prune the candidate space. Inject a `Stemmer` strategy into `Tokenizer` so both indexing and querying normalize `"running"` -> `"run"` identically. Avoid `O(vocab)` full-index scans on deletes by maintaining a reverse `docId -> terms` map (`O(doc_terms)`) or tombstone markers compacted asynchronously.
**Cross-questions to expect:** Why use a min-heap of size `K` instead of sorting all matched documents? How do you handle phrase queries like `"distributed systems"`?
**Trap:** Indexing with stemming enabled while forgetting to pass queries through the exact same stemmer.

**[Hard] Design offline/online relevance evaluation (NDCG) and < 2-second index freshness when full rebuilds take 4 hours.**
Evaluate ranking changes offline against curated `(query, doc, graded_relevance)` golden sets using **NDCG@10** before shipping, then validate online via interleaved or A/B experiments tracking de-biased CTR and abandonment rate. For 2-second freshness without halting queries, adopt a **tiered segment architecture** (Lucene style): new writes append immediately to a small in-memory delta segment (with WAL) searchable alongside immutable disk segments, while background compaction merges delta segments and drops tombstoned IDs asynchronously.
**Cross-questions to expect:** How do you keep IDF accurate across the main and delta segments? How do you isolate write compaction I/O from query P99 latency?
**Trap:** Rebuilding the entire sorted inverted index synchronously on every document update.

## 7. Takeaways & Connections

- **Positional inverted index + `forwardTerms`** gives `O(1)` term lookup, phrase-ready offsets, and `O(doc_terms)` updates/deletes.
- **Length-normalized TF-IDF + min-heap top-K** bounds ranking complexity to `O(M log K)` without bias toward long documents.
- **Shortest-first `AND` intersection** and **shared `Tokenizer`/`Stemmer` pipelines** keep multi-term queries fast and consistent.
- Run the demo with `java -ea`, otherwise the `assert` lines are skipped silently.

Related: [Iterator Pattern](../../03-design-patterns/03-behavioral/iterator-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Interpreter Pattern](../../03-design-patterns/03-behavioral/interpreter-pattern.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Design S3 Object Storage](26-design-s3-object-storage.md), [Design Text Editor](31-design-text-editor.md), [HLD Web Search Engine](../../../05-hld-problems/03-hard/search-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
