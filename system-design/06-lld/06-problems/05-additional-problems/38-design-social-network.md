---
module: "System Design / Low-Level Design"
topic: "Design a Social Network (LinkedIn / Facebook)"
subtopic: "Canonical-pair locking for mutual connections, Connection state machine, k-way merge feed, and hybrid push/pull fan-out"
prerequisites: ["../../03-design-patterns/03-behavioral/observer-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "hard"
tags: ["lld", "social-network", "observer", "strategy", "state", "feed-generation", "concurrency"]
status: "unread"
---

# Design a Social Network (LinkedIn / Facebook)

```mermaid
classDiagram
    class SocialNetwork {
        -Map~String, User~ users
        -Map~String, Connection~ connectionsByPair
        -Map~String, Object~ pairLocks
        -List~PostObserver~ postObservers
        +sendConnectionRequest(reqId, recId) Connection
        +acceptConnectionRequest(connId, userId)
        +createPost(authorId, content, media, vis) Post
    }
    class Connection {
        -String connectionId
        -String requesterId
        -String recipientId
        -ConnectionStatus status
        +accept()
        +reject()
    }
    class User {
        -String userId
        -Set~String~ connections
        -List~Post~ posts
    }
    class Post {
        -String postId
        -String authorId
        -Visibility visibility
        -Set~String~ likes
        -List~Comment~ comments
    }
    class FeedGenerator {
        -FeedRankingStrategy rankingStrategy
        +generateFeed(userId, limit) List~Post~
    }
    class FeedRankingStrategy {
        <<interface>>
        +rank(List~Post~ posts) List~Post~
    }
    SocialNetwork *-- User : "manages"
    SocialNetwork *-- Connection : "canonical pair key"
    User *-- Post : "authors"
    FeedGenerator --> SocialNetwork : "reads"
    FeedGenerator --> FeedRankingStrategy : "ranks via"
```

## 1. The Problem & Intuition

The Observer and Strategy lessons show how to fan an event out to many listeners; a social network pushes that to its limit, because one author can have millions of listeners and every friendship is a pair of users that must be locked together.

**Prompt:** Design a social network like Facebook or LinkedIn supporting mutual friend/connection requests, creating posts with visibility scopes, likes and comments, and generating a ranked news feed efficiently.

**Clarifying dialogue:**

- *Mutual connections or one-way follows?* Mutual—`A` sends a request to `B`, and `B` must accept before either enters the other's connection graph.
- *Feed architecture?* Start with pull-based fan-out-on-read (k-way merge across connections); discuss push fan-out-on-write and hybrid celebrity thresholds as scaling follow-ups.
- *Post format & visibility?* Text + optional media URL with `CONNECTIONS` or `PUBLIC` visibility.
- *Ranking & engagement?* Chronological by default, pluggable via `FeedRankingStrategy` for engagement-weighted ranking using likes and comments.

**Scope:** **In scope:** state-driven `Connection` lifecycle (`PENDING -> ACCEPTED / REJECTED`), canonical pair locking preventing `A->B` vs `B->A` races, post creation with likes/comments, k-way merge feed generation, pluggable ranking, and hybrid push/pull fan-out. **Out of scope:** chat messaging, media transcoding pipelines, full-text search, ads.

**Why the naive design breaks.** Representing friendships as a simple boolean or separate per-user `request(A, B)` rows fails under the classic **double-friend-request race**: if Alice requests Bob at the exact millisecond Bob requests Alice, locking per-user can deadlock (`A` then `B` vs `B` then `A`), and un-canonicalized lookups create two contradictory `PENDING` connections. Meanwhile, naive `fan-out-on-write` melts down when a celebrity with 1M connections posts (`1M` writes), while pure `fan-out-on-read` slows down when a user follows 5,000 active authors.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `User` | Identity, `Set<String> connections` (O(1) membership), and newest-first `List<Post>` |
| `Connection` | Mutual request (`requesterId`, `recipientId`, `ConnectionStatus`: `PENDING`, `ACCEPTED`, `REJECTED`) enforcing valid transitions |
| `Post` | `authorId`, `content`, `mediaUrl`, `Visibility` (`CONNECTIONS`/`PUBLIC`), `likes` set, `comments` list |
| `FeedGenerator` | Pulls visible posts across viewer's connections, runs k-way heap merge, applies `FeedRankingStrategy` |
| `FeedRankingStrategy` | Strategy interface (`ChronologicalRanking`, `EngagementRanking` with recency half-life) |
| `PostObserver` | Observer hook (`FanOutOnWriteObserver`) reacting asynchronously to new posts |
| `SocialNetwork` | Coordinator owning `canonicalPairKey(a, b)` locking and per-user post locks |

### Canonical pair locking (deadlock-free mutual connections)

Compute `pairKey = (a.compareTo(b) < 0) ? a + "#" + b : b + "#" + a` for every connection operation (`send`, `accept`, `reject`, `unfriend`). Because `alice#bob` maps both `A->B` and `B->A` to the exact same lock object and map entry, simultaneous requests serialize cleanly: the first creates `PENDING`, the second reads `PENDING` and rejects cleanly—zero duplicate rows and zero circular-wait deadlocks.

### Hybrid feed fan-out (pull vs push)

| Strategy | Write Cost | Read Cost | Weakness |
|---|---|---|---|
| **Fan-out-on-read (Pull)** | `O(1)` append to author | `O(totalPosts log N)` k-way merge | Slow for users with 5,000+ connections |
| **Fan-out-on-write (Push)** | `O(degree)` inbox inserts | `O(1)` read precomputed inbox | Celebrity posting triggers 1M+ writes (write amplification) |
| **Hybrid (Production)** | Push if `connections <= threshold` (e.g., `1,000`) | Merge cached inbox + live pull from high-degree accounts | Slightly more merge logic; best tail latency |

## 3. Worked Numerical / Trace Example

Scenario: Alice (`alice`) and Bob (`bob`) race to connect, then Bob posts twice (`10:00`, `10:05`), and Alice + outsider Carol load feeds.

| Step | Action | Pair Lock / State | Feed / Graph Outcome |
|---|---|---|---|
| 1 | `A->B` and `B->A` race on `sendConnectionRequest` | Both map to `"alice#bob"` | Winner creates `C1 (PENDING)`; loser sees `PENDING` -> rejected |
| 2 | `acceptConnectionRequest(C1, "bob")` | Under `"alice#bob"` lock | `C1 -> ACCEPTED`; `alice.connections={bob}`, `bob.connections={alice}` |
| 3 | `createPost("bob", "P1", CONNECTIONS)` @ `10:00` | Under `bob` post lock | `bob.posts = [P1]` |
| 4 | `createPost("bob", "P2", CONNECTIONS)` @ `10:05` | Under `bob` post lock | `bob.posts = [P2, P1]` (newest-first) |
| 5 | `generateFeed("alice", 10)` | Pulls `bob.posts`, k-way merge | Returns `[P2 (10:05), P1 (10:00)]` |
| 6 | `generateFeed("carol", 10)` | `carol.connections = {}` | Returns `[]` (`CONNECTIONS` posts hidden) |

## 4. Minimal Code / Schema / Execution Pattern

Self-contained Java implementation covering `SocialNetwork`, `Connection` state machine, k-way merge `FeedGenerator`, `EngagementRanking`, `FanOutOnWriteObserver`, `RateLimitedConnectionService`, and the multi-threaded concurrency test harness:

```java
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

enum ConnectionStatus { PENDING, ACCEPTED, REJECTED }
enum Visibility { CONNECTIONS, PUBLIC }

class Connection {
    private final String connectionId;
    private final String requesterId;
    private final String recipientId;
    private volatile ConnectionStatus status;
    private final LocalDateTime createdAt;
    private volatile LocalDateTime resolvedAt;

    public Connection(String connectionId, String requesterId, String recipientId,
                      ConnectionStatus status, LocalDateTime createdAt) {
        this.connectionId = connectionId;
        this.requesterId = requesterId;
        this.recipientId = recipientId;
        this.status = status;
        this.createdAt = createdAt;
    }

    public void accept() {
        if (status != ConnectionStatus.PENDING) {
            throw new IllegalStateException("Cannot accept a " + status + " connection");
        }
        status = ConnectionStatus.ACCEPTED;
        resolvedAt = LocalDateTime.now();
    }

    public void reject() {
        if (status != ConnectionStatus.PENDING) {
            throw new IllegalStateException("Cannot reject a " + status + " connection");
        }
        status = ConnectionStatus.REJECTED;
        resolvedAt = LocalDateTime.now();
    }

    public String getConnectionId() { return connectionId; }
    public String getRequesterId() { return requesterId; }
    public String getRecipientId() { return recipientId; }
    public ConnectionStatus getStatus() { return status; }
}

class PostComment {
    private final String userId;
    private final String text;
    private final LocalDateTime createdAt;

    public PostComment(String userId, String text) {
        this.userId = userId;
        this.text = text;
        this.createdAt = LocalDateTime.now();
    }
    public String getText() { return text; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}

class Post {
    private final String postId;
    private final String authorId;
    private final String content;
    private final String mediaUrl;
    private final Visibility visibility;
    private final LocalDateTime createdAt;
    private final Set<String> likes = ConcurrentHashMap.newKeySet();
    private final List<PostComment> comments = Collections.synchronizedList(new ArrayList<>());

    public Post(String postId, String authorId, String content, String mediaUrl,
                Visibility visibility, LocalDateTime createdAt) {
        this.postId = postId;
        this.authorId = authorId;
        this.content = content;
        this.mediaUrl = mediaUrl;
        this.visibility = visibility;
        this.createdAt = createdAt;
    }

    public boolean addLike(String userId) { return likes.add(userId); }
    public void addComment(PostComment c) { comments.add(c); }
    public String getPostId() { return postId; }
    public String getAuthorId() { return authorId; }
    public String getContent() { return content; }
    public Visibility getVisibility() { return visibility; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public Set<String> getLikes() { return likes; }
    public List<PostComment> getComments() { return comments; }
}

class User {
    private final String userId;
    private final Set<String> connections = ConcurrentHashMap.newKeySet();
    private final List<Post> posts = new ArrayList<>();
    private final Object postsLock = new Object();

    public User(String userId) { this.userId = userId; }

    public void addConnection(String otherId) { connections.add(otherId); }
    public void removeConnection(String otherId) { connections.remove(otherId); }
    public void prependPost(Post post) { synchronized (postsLock) { posts.add(0, post); } }
    public List<Post> snapshotPosts() { synchronized (postsLock) { return new ArrayList<>(posts); } }
    public String getUserId() { return userId; }
    public Set<String> getConnections() { return connections; }
}

interface FeedRankingStrategy {
    List<Post> rank(List<Post> posts);
}

class ChronologicalRanking implements FeedRankingStrategy {
    @Override
    public List<Post> rank(List<Post> posts) {
        List<Post> copy = new ArrayList<>(posts);
        copy.sort((a, b) -> b.getCreatedAt().compareTo(a.getCreatedAt()));
        return copy;
    }
}

class EngagementRanking implements FeedRankingStrategy {
    private static final double HALF_LIFE_HOURS = 24.0;

    @Override
    public List<Post> rank(List<Post> posts) {
        List<Post> copy = new ArrayList<>(posts);
        copy.sort((a, b) -> Double.compare(score(b), score(a)));
        return copy;
    }

    private double score(Post post) {
        double engagement = post.getLikes().size() * 1.0 + post.getComments().size() * 2.0;
        double hoursOld = Math.max(0.0, Duration.between(post.getCreatedAt(), LocalDateTime.now()).toMinutes() / 60.0);
        double decay = Math.pow(0.5, hoursOld / HALF_LIFE_HOURS);
        return engagement * decay + 0.01;
    }
}

interface PostObserver {
    void onPostCreated(Post post);
}

class FanOutOnWriteObserver implements PostObserver {
    private static final int CELEBRITY_THRESHOLD = 1000;
    private final Map<String, User> users;
    private final Map<String, Deque<Post>> precomputedFeeds = new ConcurrentHashMap<>();

    public FanOutOnWriteObserver(Map<String, User> users) { this.users = users; }

    @Override
    public void onPostCreated(Post post) {
        User author = users.get(post.getAuthorId());
        if (author == null || author.getConnections().size() > CELEBRITY_THRESHOLD) {
            return; // skip push for celebrities; readers pull at read time
        }
        for (String connId : author.getConnections()) {
            Deque<Post> inbox = precomputedFeeds.computeIfAbsent(connId, k -> new ArrayDeque<>());
            synchronized (inbox) {
                inbox.addFirst(post);
                if (inbox.size() > 1000) inbox.removeLast();
            }
        }
    }
}

class SocialNetwork {
    final Map<String, User> users = new ConcurrentHashMap<>();
    final Map<String, Connection> connectionsById = new ConcurrentHashMap<>();
    final Map<String, Connection> connectionsByPair = new ConcurrentHashMap<>();
    private final Map<String, Object> pairLocks = new ConcurrentHashMap<>();
    private final Map<String, Post> postsById = new ConcurrentHashMap<>();
    private final List<PostObserver> postObservers = new CopyOnWriteArrayList<>();

    public User registerUser(String userId) {
        User u = new User(userId);
        users.put(userId, u);
        return u;
    }

    public void addObserver(PostObserver obs) { postObservers.add(obs); }

    private String canonicalPairKey(String a, String b) {
        return a.compareTo(b) < 0 ? a + "#" + b : b + "#" + a;
    }

    public Connection sendConnectionRequest(String requesterId, String recipientId) {
        if (requesterId.equals(recipientId)) {
            throw new IllegalArgumentException("Cannot connect to self");
        }
        String pairKey = canonicalPairKey(requesterId, recipientId);
        Object lock = pairLocks.computeIfAbsent(pairKey, k -> new Object());
        synchronized (lock) {
            Connection existing = connectionsByPair.get(pairKey);
            if (existing != null && existing.getStatus() != ConnectionStatus.REJECTED) {
                throw new IllegalStateException("Connection already " + existing.getStatus());
            }
            Connection c = new Connection(UUID.randomUUID().toString(), requesterId, recipientId,
                                          ConnectionStatus.PENDING, LocalDateTime.now());
            connectionsByPair.put(pairKey, c);
            connectionsById.put(c.getConnectionId(), c);
            return c;
        }
    }

    public void acceptConnectionRequest(String connectionId, String acceptingUserId) {
        Connection c = connectionsById.get(connectionId);
        if (c == null) throw new NoSuchElementException("No such connection: " + connectionId);
        if (!c.getRecipientId().equals(acceptingUserId)) {
            throw new IllegalArgumentException("Only the recipient can accept");
        }
        String pairKey = canonicalPairKey(c.getRequesterId(), c.getRecipientId());
        Object lock = pairLocks.computeIfAbsent(pairKey, k -> new Object());
        synchronized (lock) {
            c.accept();
            users.get(c.getRequesterId()).addConnection(c.getRecipientId());
            users.get(c.getRecipientId()).addConnection(c.getRequesterId());
        }
    }

    public Post createPost(String authorId, String content, String mediaUrl, Visibility visibility) {
        User author = users.get(authorId);
        if (author == null) throw new NoSuchElementException("No such user: " + authorId);
        Post p = new Post(UUID.randomUUID().toString(), authorId, content, mediaUrl, visibility, LocalDateTime.now());
        author.prependPost(p);
        postsById.put(p.getPostId(), p);
        for (PostObserver obs : postObservers) {
            obs.onPostCreated(p);
        }
        return p;
    }
}

class FeedGenerator {
    private final SocialNetwork network;
    private final FeedRankingStrategy strategy;

    public FeedGenerator(SocialNetwork network, FeedRankingStrategy strategy) {
        this.network = network;
        this.strategy = strategy;
    }

    public List<Post> generateFeed(String userId, int limit) {
        User viewer = network.users.get(userId);
        if (viewer == null) throw new NoSuchElementException("No such user: " + userId);

        List<List<Post>> sources = new ArrayList<>();
        for (String connId : viewer.getConnections()) {
            User friend = network.users.get(connId);
            if (friend == null) continue;
            List<Post> visible = new ArrayList<>();
            for (Post p : friend.snapshotPosts()) {
                if (p.getVisibility() == Visibility.PUBLIC || p.getVisibility() == Visibility.CONNECTIONS) {
                    visible.add(p);
                }
            }
            if (!visible.isEmpty()) sources.add(visible);
        }

        List<Post> merged = kWayMergeDesc(sources);
        List<Post> ranked = strategy.rank(merged);
        return ranked.size() > limit ? ranked.subList(0, limit) : ranked;
    }

    private List<Post> kWayMergeDesc(List<List<Post>> sources) {
        PriorityQueue<int[]> pq = new PriorityQueue<>(
            (a, b) -> sources.get(b[0]).get(b[1]).getCreatedAt()
                             .compareTo(sources.get(a[0]).get(a[1]).getCreatedAt()));
        for (int i = 0; i < sources.size(); i++) pq.add(new int[]{i, 0});
        List<Post> out = new ArrayList<>();
        while (!pq.isEmpty()) {
            int[] top = pq.poll();
            out.add(sources.get(top[0]).get(top[1]));
            if (top[1] + 1 < sources.get(top[0]).size()) {
                pq.add(new int[]{top[0], top[1] + 1});
            }
        }
        return out;
    }
}

public class SocialNetworkConcurrencyTest {
    public static void main(String[] args) throws InterruptedException {
        SocialNetwork net = new SocialNetwork();
        net.registerUser("alice");
        net.registerUser("bob");
        net.registerUser("carol");

        // Test 1: A->B and B->A race resolves to exactly 1 connection
        ExecutorService pool = Executors.newFixedThreadPool(4);
        CountDownLatch gate = new CountDownLatch(1);
        List<Connection> wins = Collections.synchronizedList(new ArrayList<>());
        List<Exception> losses = Collections.synchronizedList(new ArrayList<>());

        Runnable r1 = () -> { try { gate.await(); wins.add(net.sendConnectionRequest("alice", "bob")); } catch (Exception e) { losses.add(e); } };
        Runnable r2 = () -> { try { gate.await(); wins.add(net.sendConnectionRequest("bob", "alice")); } catch (Exception e) { losses.add(e); } };
        Future<?> f1 = pool.submit(r1);
        Future<?> f2 = pool.submit(r2);
        gate.countDown();
        try { f1.get(); f2.get(); } catch (ExecutionException e) { throw new AssertionError(e); }

        if (wins.size() != 1 || losses.size() != 1 || net.connectionsById.size() != 1) {
            throw new AssertionError("Duplicate connection race failed");
        }

        // Test 2: Concurrent accepts on the single connection -> exactly 1 succeeds
        Connection c = wins.get(0);
        String recipient = c.getRecipientId();
        AtomicInteger ok = new AtomicInteger(0);
        AtomicInteger err = new AtomicInteger(0);
        CountDownLatch gate2 = new CountDownLatch(1);
        List<Future<?>> fs = new ArrayList<>();
        for (int i = 0; i < 16; i++) {
            fs.add(pool.submit(() -> {
                try { gate2.await(); net.acceptConnectionRequest(c.getConnectionId(), recipient); ok.incrementAndGet(); }
                catch (IllegalStateException e) { err.incrementAndGet(); }
                catch (InterruptedException ignored) {}
            }));
        }
        gate2.countDown();
        for (Future<?> f : fs) { try { f.get(); } catch (ExecutionException e) { throw new AssertionError(e); } }
        pool.shutdown();

        if (ok.get() != 1 || err.get() != 15) {
            throw new AssertionError("Concurrent accept failed");
        }

        // Test 3: Feed visibility + ordering
        net.createPost("bob", "First", null, Visibility.CONNECTIONS);
        net.createPost("bob", "Second", null, Visibility.CONNECTIONS);
        FeedGenerator fg = new FeedGenerator(net, new ChronologicalRanking());
        if (fg.generateFeed("alice", 10).size() != 2 || !fg.generateFeed("carol", 10).isEmpty()) {
            throw new AssertionError("Feed visibility/merge mismatch");
        }
        System.out.println("PASS: SocialNetworkConcurrencyTest");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double friend-request race | Two `PENDING` rows for `A->B` and `B->A` | Separate directional keys without canonical pair lock | Key and lock by sorted `canonicalPairKey(a, b)` (or DB `UNIQUE(least(u1,u2), greatest(u1,u2))`) |
| Deadlock on accept/connect | Two threads hang when locking `User A` & `User B` | Locking requester-then-recipient in opposite orders | Always acquire one canonical pair lock (`a < b ? a#b : b#a`) |
| Celebrity write amplification | Posting stalls for 10+ seconds or OOMs queues | Naive fan-out-on-write pushes to 1M+ followers | Hybrid threshold: push for normal users, pull-merge for celebrities |
| `ConcurrentModificationException` on feed | Feed read crashes while author posts concurrently | Iterating live `author.posts` list unsynchronized | Snapshot `author.posts` under user post lock (or copy-on-write / Redis sorted set) |
| Stale connection reject spam | Rejected user spams 1,000 friend requests/hour | Allowing re-requests after `REJECTED` with no cap | Layer per-requester sliding-window rate limiter ahead of `sendConnectionRequest` |

**What breaks first in practice:** **celebrity fan-out write storms** (if pure push) or **high-degree read latency** (if pure pull), plus **double-request races** when `canonicalPairKey` uniqueness is missing in the database schema.

## 6. Interview Angles

**[Easy] Why model `Connection` as a state machine (`PENDING/ACCEPTED/REJECTED`) instead of a boolean, and what is the k-way merge complexity?**
A boolean cannot represent pending requests, distinguish rejected from never-requested, or enforce illegal state transitions (accepting an already-rejected request). K-way merging `N` sorted connection post lists of `totalPosts` total items takes `O(totalPosts * log N)` using a max-heap—allowing early termination once the top `limit` posts are emitted.
**Cross-questions to expect:** How do you support un-friending cleanly? Why store `User.connections` as a `Set`?
**Trap:** Concatenating all posts and sorting `O(totalPosts log totalPosts)` when only the top 20 items are needed.

**[Medium] Prove how `canonicalPairKey` prevents both duplicate requests and deadlocks, and compare Chronological vs Engagement ranking.**
Sorting `(min(a, b) + "#" + max(a, b))` guarantees both `send(A, B)` and `send(B, A)` contend on the exact same lock and map slot, eliminating circular wait (`A` holding `A` waiting for `B` while `B` holds `B` waiting for `A`). The second thread reads the first's `PENDING` record and rejects cleanly. Swapping `ChronologicalRanking` for `EngagementRanking` (likes + 2x comments, decayed by a 24h half-life) requires zero edits to `FeedGenerator` (Strategy + Open/Closed).
**Cross-questions to expect:** How do you keep `Connection` and `User.connections` consistent if `unfriend()` runs concurrently with `accept()`?
**Trap:** Locking `User A` then `User B` in caller argument order (`requester` then `recipient`), creating an instant AB-BA deadlock.

**[Hard] Staff: Defend your hybrid fan-out threshold with a cost model, handle a user crossing the threshold mid-day, and design ranking rollout + rollback across 500M users.**
Pick threshold `T` (e.g., `1,000–5,000` connections) where amortized push write cost (`T * fanout_write_cost`) equals the expected read-merge cost (`active_readers * pull_merge_cost`). When a user crosses `T` mid-day, **do not purge** already-pushed entries from followers' inboxes (expensive `O(T)` deletes for zero UX gain); simply flip an `is_celebrity` flag so *subsequent* posts skip push and readers pull-merge from that author's timeline, deduplicating by `post_id` as old inbox items age out naturally. Roll out new ML ranking models across 500M users via canary traffic slices (1% -> 5% -> 25%) gated on **real-time guardrail metrics** (client crash rate, feed-empty rate, session dwell/hide-post rate, P99 feed latency)—wiring an automatic sub-minute feature-flag kill switch back to the baseline chronological/safe model if hide-rates spike or empty feeds appear.
**Cross-questions to expect:** How do you deduplicate posts during the transition window when a user switches from push to pull?
**Trap:** Triggering an `O(followers)` inbox purge job the instant someone hits follower #1,001, creating a self-inflicted spike right during peak traffic.

## 7. Takeaways & Connections

- Enforce mutual connection uniqueness and deadlock freedom with a single **canonical pair key** (`min(a,b)#max(a,b)`).
- Use **k-way heap merge** for pull feeds and **hybrid fan-out** (`Observer` pushing below celebrity threshold, pull-merging above) at scale.
- Decouple feed scoring via `FeedRankingStrategy` and take locked per-author snapshots when reading under concurrent writes.
- Related patterns: [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Pub-Sub](../03-domain-specific/23-design-pub-sub.md), [Design Notification System](../02-frequent-problems/16-design-notification-system.md).
- HLD counterpart: [Twitter News Feed](../../../05-hld-problems/02-medium/twitter-news-feed.md) covers the same push/pull fan-out at multi-machine scale, and [Instagram](../../../05-hld-problems/02-medium/instagram.md) adds media and ranking.
