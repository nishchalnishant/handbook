---
module: "System Design / Low-Level Design"
topic: "Design Stack Overflow"
subtopic: "Atomic (voterId, targetId) vote deduplication, single-writer ReputationManager, exclusive answer acceptance, and Strategy ranking"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "medium"
tags: ["lld", "stack-overflow", "qa-platform", "strategy", "observer", "reputation", "concurrency"]
status: "unread"
---

# Design Stack Overflow

```mermaid
classDiagram
    class QAService {
        -Map~String, Question~ questions
        -Map~String, Answer~ answers
        -Map~String, Vote~ votes
        -ReputationManager reputationManager
        -RankingStrategy rankingStrategy
        +postQuestion(owner, title, body, tags) Question
        +postAnswer(author, questionId, body) Answer
        +castVote(voter, targetId, type, value)
        +acceptAnswer(owner, questionId, answerId)
    }
    class Question {
        -String questionId
        -User owner
        -Set~Tag~ tags
        -List~Answer~ answers
        -String acceptedAnswerId
        -int voteCount
    }
    class Answer {
        -String answerId
        -String questionId
        -User author
        -boolean accepted
        -int voteCount
    }
    class Vote {
        -String voterId
        -String targetId
        -TargetType targetType
        -VoteValue value
    }
    class ReputationManager {
        +onVoteCast(author, oldVal, newVal)
        +onAnswerAccepted(author)
        +onAnswerUnaccepted(author)
    }
    class RankingStrategy {
        <<interface>>
        +rank(List~Question~ questions) List~Question~
    }
    QAService *-- Question : "manages"
    Question *-- Answer : "owns"
    QAService *-- Vote : "dedupes (voterId, targetId)"
    QAService --> ReputationManager : "updates reputation"
    QAService --> RankingStrategy : "ranks via"
```

## 1. The Problem & Intuition

Strategy and Observer decouple behavior that varies (ranking, notification) from the core service; this problem adds the harder question of how to keep a vote log, a tally and a reputation score consistent when many threads touch the same post.

**Prompt:** Design a Q&A platform like Stack Overflow where users post tagged questions, submit answers and comments, vote on questions and answers, accept a best answer, search by tag/keyword, and compute reputation under concurrent load.

**Clarifying dialogue:**

- *Comments?* Supported on both questions and answers as lightweight text; no voting on comments.
- *Voting rules?* One vote per `(user, post)`—changeable (`UPVOTE <-> DOWNVOTE`), never duplicated, and self-voting is forbidden.
- *Reputation rules?* Author receives `+10` on upvote (`Question` or `Answer`), `-2` on downvote, and `+15` on accepted answer; voter reputation is unchanged here.
- *Answer acceptance?* Only the question's author can accept; at most one accepted answer per question (accepting a new one un-accepts the old and revokes `+15`).
- *Tags, search, and privilege gates?* 1–5 lowercase tag labels per question, swappable `SearchIndex` (keyword + tag filter), and mention reputation privilege gating (`PrivilegeChecker`).

**Scope:** **In scope:** posting Q/A/comments, atomic vote creation & flipping, centralized `ReputationManager`, exclusive answer acceptance, tag + keyword search, pluggable `RankingStrategy` (`Newest`, `Top`, `Hot`), Observer notifications, and thread-safe voting. **Out of scope:** Elasticsearch cluster ops, edit diff history, tag wikis/moderation.

**Why the naive design breaks.** Storing votes only as an integer `voteCount` on `Question`/`Answer` makes it impossible to enforce "one vote per user" or compute exact deltas when a user flips an upvote to a downvote. Checking `votes.contains(key)` outside a lock and then inserting lets concurrent threads double-vote and double-credit reputation. Scattering `user.addReputation(+10)` across multiple methods causes reputation drift whenever vote-flipping or answer-unacceptance is missed.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `User` | Identity (`userId`, `displayName`) and synchronized `reputation` (written solely by `ReputationManager`) |
| `Question` | Owns `tags` (1–5), `answers`, `comments`, `voteCount`, `acceptedAnswerId`, and per-question acceptance lock |
| `Answer` | Owns `body`, `author`, `comments`, `voteCount`, and `accepted` flag |
| `Comment` | Lightweight text + author + timestamp on a `Question` or `Answer` |
| `Vote` | First-class entity keyed by `(voterId, targetId)` storing current `VoteValue` (`UPVOTE`/`DOWNVOTE`) |
| `ReputationManager` | Single choke point translating vote-cast, accept, and un-accept events into reputation deltas |
| `RankingStrategy` | Strategy interface (`NewestStrategy`, `TopStrategy`, `HotStrategy`) |
| `QuestionObserver` | Observer hook notified when `postAnswer` appends a new answer |
| `QAService` | Facade orchestrating posting, voting, acceptance, tag/keyword `SearchIndex`, and guards (`RateLimitedVotingGuard`, `PrivilegeChecker`) |

### Atomic vote-and-reputation invariant

`castVote` enforces three rules inside a per-target (`targetId`) lock after an early lock-free self-vote rejection:

1. **New vote:** insert `Vote(voterId, targetId, newValue)`, apply `+1`/`-1` to post tally, call `reputationManager.onVoteCast(author, null, newValue)`.
2. **Same vote repeated:** return immediately as an idempotent no-op.
3. **Flipped vote (`old != new`):** apply `reversal = -delta(old) + delta(new)` (`-2` for `UP -> DOWN`, `+2` for `DOWN -> UP`), call `reputationManager.onVoteCast(author, old, new)` (reversing old `+10`/`-2` and applying new in one atomic step), and update `existing.value`.

### Patterns applied and rejected

- **Strategy (`RankingStrategy`, `SearchIndex`):** Swaps `Newest`, `Top`, and time-decayed `Hot` ranking or swaps in-memory `InMemoryKeywordIndex` for Lucene/Elasticsearch without modifying `QAService`.
- **Observer (`QuestionObserver`):** Decouples `postAnswer` from email/push/watcher notifications.
- **Per-target lock (vs global lock):** Serializes concurrent votes targeting the *same* `Question`/`Answer` without blocking unrelated posts.
- **Factory (rejected):** `Question`, `Answer`, and `Vote` have straightforward single representations; direct construction avoids bloat.

## 3. Worked Numerical / Trace Example

Scenario: Alice posts `Q1`; Bob answers `A1`; Carol upvotes `A1`, Dave downvotes `A1`, Carol flips her vote to downvote, and Alice accepts `A1`.

| Step | Action | `A1.voteCount` | `votes` Map | Bob's Reputation |
|---|---|---|---|---|
| 1 | `postQuestion(alice, "Why NPE?", ..., {"java","npe"})` | — | `{}` | `0` |
| 2 | `postAnswer(bob, Q1, "Because...")` | `0` | `{}` | `0` (Alice notified) |
| 3 | `castVote(carol, A1, UPVOTE)` | `0 -> +1` | `(carol,A1): UP` | `0 + 10 = +10` |
| 4 | `castVote(dave, A1, DOWNVOTE)` | `+1 -> 0` | `+(dave,A1): DOWN` | `10 - 2 = +8` |
| 5 | `castVote(carol, A1, DOWNVOTE)` (flip) | `0 -> -2` (`delta=-2`) | `(carol,A1): DOWN` | `8 - 10 - 2 = -4` |
| 6 | `acceptAnswer(alice, Q1, A1)` | `-2` | unchanged | `-4 + 15 = +11` |

Notice how Carol's flip computes `net = -(+1) + (-1) = -2` on `A1` and `-10 + (-2) = -12` on Bob's reputation in one atomic critical section—leaving Bob at `+11` (`2 * (-2) + 15`), matching the exact steady-state if Carol and Dave had both downvoted from the start.

## 4. Minimal Code / Schema / Execution Pattern

Self-contained Java implementation including `QAService`, `RankingStrategy`, `SearchIndex`, `PrivilegeChecker`, `RateLimitedVotingGuard`, and the multi-threaded concurrency test harness:

```java
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.stream.Collectors;

enum VoteValue { UPVOTE, DOWNVOTE }
enum TargetType { QUESTION, ANSWER }

enum Privilege {
    VOTE_DOWN(125), CREATE_TAG(1500), EDIT_OTHERS_POSTS(2000), CAST_CLOSE_VOTES(3000);
    final int threshold;
    Privilege(int threshold) { this.threshold = threshold; }
}

class User {
    private final String userId;
    private final String displayName;
    private int reputation = 0;

    public User(String userId, String displayName) {
        this.userId = userId;
        this.displayName = displayName;
    }

    public synchronized void addReputation(int delta) { reputation += delta; }
    public synchronized int getReputation() { return reputation; }
    public String getUserId() { return userId; }
    public String getDisplayName() { return displayName; }
}

class Tag {
    private final String name;
    public Tag(String name) { this.name = name.toLowerCase(); }
    public String getName() { return name; }
    @Override public boolean equals(Object o) { return (o instanceof Tag t) && name.equals(t.name); }
    @Override public int hashCode() { return name.hashCode(); }
}

class Comment {
    private final String commentId;
    private final User author;
    private final String body;
    private final LocalDateTime createdAt;

    public Comment(String commentId, User author, String body, LocalDateTime createdAt) {
        this.commentId = commentId;
        this.author = author;
        this.body = body;
        this.createdAt = createdAt;
    }
    public String getCommentId() { return commentId; }
    public User getAuthor() { return author; }
    public String getBody() { return body; }
    public LocalDateTime getCreatedAt() { return createdAt; }
}

class Vote {
    private final String voterId;
    private final String targetId;
    private final TargetType targetType;
    private VoteValue value;

    public Vote(String voterId, String targetId, TargetType targetType, VoteValue value) {
        this.voterId = voterId;
        this.targetId = targetId;
        this.targetType = targetType;
        this.value = value;
    }

    public String getVoterId() { return voterId; }
    public String getTargetId() { return targetId; }
    public TargetType getTargetType() { return targetType; }
    public VoteValue getValue() { return value; }
    public void setValue(VoteValue value) { this.value = value; }
}

class Answer {
    private final String answerId;
    private final String questionId;
    private final User author;
    private final String body;
    private final LocalDateTime createdAt;
    private final List<Comment> comments = Collections.synchronizedList(new ArrayList<>());
    private int voteCount = 0;
    private boolean accepted = false;

    public Answer(String answerId, String questionId, User author, String body, LocalDateTime createdAt) {
        this.answerId = answerId;
        this.questionId = questionId;
        this.author = author;
        this.body = body;
        this.createdAt = createdAt;
    }

    public synchronized void applyVoteDelta(int delta) { voteCount += delta; }
    public synchronized int getVoteCount() { return voteCount; }
    public void addComment(Comment c) { comments.add(c); }
    public String getAnswerId() { return answerId; }
    public String getQuestionId() { return questionId; }
    public User getAuthor() { return author; }
    public String getBody() { return body; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public void markAccepted() { accepted = true; }
    public void markUnaccepted() { accepted = false; }
    public boolean isAccepted() { return accepted; }
}

class Question {
    private final String questionId;
    private final String title;
    private final String body;
    private final Set<Tag> tags;
    private final User owner;
    private final LocalDateTime createdAt;
    private final List<Answer> answers = new ArrayList<>();
    private final List<Comment> comments = Collections.synchronizedList(new ArrayList<>());
    private final Object lock = new Object();
    private int voteCount = 0;
    private String acceptedAnswerId;

    public Question(String questionId, String title, String body, Set<Tag> tags, User owner, LocalDateTime createdAt) {
        this.questionId = questionId;
        this.title = title;
        this.body = body;
        this.tags = tags;
        this.owner = owner;
        this.createdAt = createdAt;
    }

    public void addAnswer(Answer a) { synchronized (lock) { answers.add(a); } }
    public void addComment(Comment c) { comments.add(c); }
    public synchronized void applyVoteDelta(int delta) { voteCount += delta; }
    public synchronized int getVoteCount() { return voteCount; }
    public Object getLock() { return lock; }
    public String getQuestionId() { return questionId; }
    public String getTitle() { return title; }
    public String getBody() { return body; }
    public Set<Tag> getTags() { return tags; }
    public User getOwner() { return owner; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public List<Answer> getAnswers() { synchronized (lock) { return new ArrayList<>(answers); } }
    public String getAcceptedAnswerId() { return acceptedAnswerId; }
    public void setAcceptedAnswer(String answerId) { this.acceptedAnswerId = answerId; }
}

class ReputationManager {
    static final int UPVOTE_BONUS = 10;
    static final int DOWNVOTE_PENALTY = -2;
    static final int ACCEPTED_BONUS = 15;

    public void onVoteCast(User author, VoteValue oldValue, VoteValue newValue) {
        if (oldValue != null) {
            author.addReputation(oldValue == VoteValue.UPVOTE ? -UPVOTE_BONUS : -DOWNVOTE_PENALTY);
        }
        author.addReputation(newValue == VoteValue.UPVOTE ? UPVOTE_BONUS : DOWNVOTE_PENALTY);
    }

    public void onAnswerAccepted(User author) { author.addReputation(ACCEPTED_BONUS); }
    public void onAnswerUnaccepted(User author) { author.addReputation(-ACCEPTED_BONUS); }
}

interface RankingStrategy {
    List<Question> rank(List<Question> questions);
}

class NewestStrategy implements RankingStrategy {
    @Override
    public List<Question> rank(List<Question> questions) {
        return questions.stream()
            .sorted(Comparator.comparing(Question::getCreatedAt).reversed())
            .collect(Collectors.toList());
    }
}

class TopStrategy implements RankingStrategy {
    @Override
    public List<Question> rank(List<Question> questions) {
        return questions.stream()
            .sorted(Comparator.comparingInt(Question::getVoteCount).reversed())
            .collect(Collectors.toList());
    }
}

class HotStrategy implements RankingStrategy {
    @Override
    public List<Question> rank(List<Question> questions) {
        return questions.stream()
            .sorted(Comparator.comparingDouble(this::hotScore).reversed())
            .collect(Collectors.toList());
    }

    private double hotScore(Question q) {
        double ageHours = Math.max(0.0, Duration.between(q.getCreatedAt(), LocalDateTime.now()).toMinutes() / 60.0);
        int answerBoost = q.getAnswers().size() * 2;
        return (q.getVoteCount() + answerBoost) / Math.pow(ageHours + 2.0, 1.5);
    }
}

interface QuestionObserver {
    void onNewAnswer(Question question, Answer answer);
}

interface SearchIndex {
    void index(Question question);
    List<String> search(String keyword);
}

class InMemoryKeywordIndex implements SearchIndex {
    private final Map<String, Set<String>> invertedIndex = new ConcurrentHashMap<>();

    @Override
    public void index(Question question) {
        for (String token : tokenize(question.getTitle() + " " + question.getBody())) {
            invertedIndex.computeIfAbsent(token, k -> ConcurrentHashMap.newKeySet())
                         .add(question.getQuestionId());
        }
    }

    @Override
    public List<String> search(String keyword) {
        Set<String> matches = new HashSet<>();
        for (String token : tokenize(keyword)) {
            matches.addAll(invertedIndex.getOrDefault(token, Set.of()));
        }
        return new ArrayList<>(matches);
    }

    private List<String> tokenize(String text) {
        return Arrays.stream(text.toLowerCase().split("\\W+"))
            .filter(s -> !s.isBlank())
            .collect(Collectors.toList());
    }
}

class PrivilegeChecker {
    public boolean has(User user, Privilege privilege) {
        return user.getReputation() >= privilege.threshold;
    }

    public void require(User user, Privilege privilege) {
        if (!has(user, privilege)) {
            throw new IllegalStateException(
                user.getDisplayName() + " needs " + privilege.threshold + " rep for " + privilege);
        }
    }
}

class RateLimitedVotingGuard {
    private final Map<String, Deque<Instant>> recentVotes = new ConcurrentHashMap<>();
    private static final int MAX_VOTES_PER_MINUTE = 200;

    public void checkAndRecord(String userId) {
        Deque<Instant> timestamps = recentVotes.computeIfAbsent(userId, k -> new ArrayDeque<>());
        synchronized (timestamps) {
            Instant cutoff = Instant.now().minusSeconds(60);
            while (!timestamps.isEmpty() && timestamps.peekFirst().isBefore(cutoff)) {
                timestamps.pollFirst();
            }
            if (timestamps.size() >= MAX_VOTES_PER_MINUTE) {
                throw new IllegalStateException("Voting rate limit exceeded");
            }
            timestamps.addLast(Instant.now());
        }
    }
}

class QAService {
    private final Map<String, Question> questions = new ConcurrentHashMap<>();
    private final Map<String, Answer> answers = new ConcurrentHashMap<>();
    private final Map<String, Vote> votes = new ConcurrentHashMap<>();
    private final Map<String, Object> targetLocks = new ConcurrentHashMap<>();
    private final Map<String, Set<String>> tagIndex = new ConcurrentHashMap<>();
    private final ReputationManager reputationManager = new ReputationManager();
    private final List<QuestionObserver> observers = new CopyOnWriteArrayList<>();
    private final SearchIndex searchIndex;
    private volatile RankingStrategy rankingStrategy;

    public QAService(RankingStrategy rankingStrategy, SearchIndex searchIndex) {
        this.rankingStrategy = rankingStrategy;
        this.searchIndex = searchIndex;
    }

    public void addObserver(QuestionObserver observer) { observers.add(observer); }
    public void setRankingStrategy(RankingStrategy strategy) { this.rankingStrategy = strategy; }

    public Question postQuestion(User owner, String title, String body, Set<String> tagNames) {
        if (tagNames == null || tagNames.isEmpty() || tagNames.size() > 5) {
            throw new IllegalArgumentException("A question must have between 1 and 5 tags");
        }
        if (title == null || title.isBlank() || body == null || body.isBlank()) {
            throw new IllegalArgumentException("Title and body are required");
        }
        Set<Tag> tags = tagNames.stream().map(Tag::new).collect(Collectors.toSet());
        Question q = new Question(UUID.randomUUID().toString(), title, body, tags, owner, LocalDateTime.now());
        questions.put(q.getQuestionId(), q);
        for (Tag t : tags) {
            tagIndex.computeIfAbsent(t.getName(), k -> ConcurrentHashMap.newKeySet()).add(q.getQuestionId());
        }
        searchIndex.index(q);
        return q;
    }

    public Answer postAnswer(User author, String questionId, String body) {
        Question q = questions.get(questionId);
        if (q == null) throw new NoSuchElementException("No such question: " + questionId);
        if (body == null || body.isBlank()) throw new IllegalArgumentException("Answer body is required");

        Answer a = new Answer(UUID.randomUUID().toString(), questionId, author, body, LocalDateTime.now());
        answers.put(a.getAnswerId(), a);
        q.addAnswer(a);
        for (QuestionObserver obs : observers) {
            obs.onNewAnswer(q, a);
        }
        return a;
    }

    public void castVote(User voter, String targetId, TargetType targetType, VoteValue newValue) {
        User author = resolveAuthor(targetId, targetType);
        if (author.getUserId().equals(voter.getUserId())) {
            throw new IllegalStateException("Users cannot vote on their own posts");
        }

        String voteKey = voter.getUserId() + ":" + targetId;
        Object lock = targetLocks.computeIfAbsent(targetId, k -> new Object());
        synchronized (lock) {
            Vote existing = votes.get(voteKey);
            if (existing == null) {
                votes.put(voteKey, new Vote(voter.getUserId(), targetId, targetType, newValue));
                applyTallyDelta(targetId, targetType, deltaFor(newValue));
                reputationManager.onVoteCast(author, null, newValue);
                return;
            }
            if (existing.getValue() == newValue) {
                return;
            }
            int reversal = -deltaFor(existing.getValue()) + deltaFor(newValue);
            applyTallyDelta(targetId, targetType, reversal);
            reputationManager.onVoteCast(author, existing.getValue(), newValue);
            existing.setValue(newValue);
        }
    }

    public void acceptAnswer(User questionOwner, String questionId, String answerId) {
        Question q = questions.get(questionId);
        if (q == null) throw new NoSuchElementException("No such question: " + questionId);
        if (!q.getOwner().getUserId().equals(questionOwner.getUserId())) {
            throw new IllegalStateException("Only the question owner can accept an answer");
        }
        Answer a = answers.get(answerId);
        if (a == null || !a.getQuestionId().equals(questionId)) {
            throw new IllegalArgumentException("Answer does not belong to this question");
        }

        synchronized (q.getLock()) {
            String prevId = q.getAcceptedAnswerId();
            if (Objects.equals(prevId, answerId)) return;
            if (prevId != null) {
                Answer prev = answers.get(prevId);
                prev.markUnaccepted();
                reputationManager.onAnswerUnaccepted(prev.getAuthor());
            }
            a.markAccepted();
            q.setAcceptedAnswer(answerId);
            reputationManager.onAnswerAccepted(a.getAuthor());
        }
    }

    public List<Question> listQuestionsRanked() {
        return rankingStrategy.rank(new ArrayList<>(questions.values()));
    }

    public int voteRecordCount() { return votes.size(); }

    private int deltaFor(VoteValue v) { return v == VoteValue.UPVOTE ? 1 : -1; }

    private void applyTallyDelta(String id, TargetType type, int delta) {
        if (type == TargetType.QUESTION) questions.get(id).applyVoteDelta(delta);
        else answers.get(id).applyVoteDelta(delta);
    }

    private User resolveAuthor(String id, TargetType type) {
        if (type == TargetType.QUESTION) {
            Question q = questions.get(id);
            if (q == null) throw new NoSuchElementException("No such question: " + id);
            return q.getOwner();
        }
        Answer a = answers.get(id);
        if (a == null) throw new NoSuchElementException("No such answer: " + id);
        return a.getAuthor();
    }
}

public class StackOverflowConcurrencyTest {
    public static void main(String[] args) throws InterruptedException {
        QAService qa = new QAService(new TopStrategy(), new InMemoryKeywordIndex());
        User alice = new User("alice", "Alice");
        User bob = new User("bob", "Bob");
        Question q = qa.postQuestion(alice, "Why NPE?", "Getting NullPointerException", Set.of("java", "npe"));
        Answer a = qa.postAnswer(bob, q.getQuestionId(), "Check null before deref");

        // 50 concurrent upvotes from distinct voters + 20 duplicate votes from same voter
        List<Thread> threads = new ArrayList<>();
        for (int i = 0; i < 50; i++) {
            User voter = new User("v-" + i, "Voter" + i);
            threads.add(new Thread(() -> qa.castVote(voter, a.getAnswerId(), TargetType.ANSWER, VoteValue.UPVOTE)));
        }
        User repeatVoter = new User("repeat", "Repeat");
        for (int i = 0; i < 20; i++) {
            threads.add(new Thread(() -> qa.castVote(repeatVoter, a.getAnswerId(), TargetType.ANSWER, VoteValue.UPVOTE)));
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();

        if (a.getVoteCount() != 51 || qa.voteRecordCount() != 51 || bob.getReputation() != 510) {
            throw new AssertionError("Concurrent vote integrity failed");
        }
        // Flip repeatVoter from UPVOTE -> DOWNVOTE and accept answer
        qa.castVote(repeatVoter, a.getAnswerId(), TargetType.ANSWER, VoteValue.DOWNVOTE);
        qa.acceptAnswer(alice, q.getQuestionId(), a.getAnswerId());
        if (a.getVoteCount() != 49 || bob.getReputation() != 513) { // 510 - 10 - 2 + 15 = 513
            throw new AssertionError("Flip/accept failed: tally=" + a.getVoteCount() + " rep=" + bob.getReputation());
        }
        System.out.println("PASS: StackOverflowConcurrencyTest");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Double-vote race condition | Same user increments `voteCount` twice | Unsynchronized check-then-insert on `(voterId, targetId)` | Serialize per `targetId` in memory; `UNIQUE(voter_id, target_id)` in SQL |
| Vote-flip reputation drift | Flipping Up -> Down leaves `+8` instead of `-2` | Subtracting only `-2` without reversing prior `+10` | Pass `(oldValue, newValue)` to `ReputationManager.onVoteCast` atomically |
| Multiple accepted answers | Question shows two green checkmarks | `acceptAnswer` does not un-accept previous answer under lock | Guard `acceptedAnswerId` transition inside `synchronized (question.getLock())` |
| Reputation scatter bug | Adding new vote rules misses an update path | `+= 10` spread across `QAService`, `Answer`, `Question` | Make `ReputationManager` the sole writer of `User.reputation` |
| Brigading / vote rings | Coordinated bots game `HotStrategy` | Core `castVote` has no rate or graph anomaly guards | Place `RateLimitedVotingGuard` + anomaly pipeline ahead of `castVote` |

**What breaks first in practice:** **reputation consistency under concurrent vote flips and un-acceptances** (when vote state and user reputation mutate in separate transactions or non-atomic blocks) and **brigading/spam rings** abusing instantaneous reputation-driven privileges.

## 6. Interview Angles

**[Easy] Why is `Vote` a first-class entity instead of an integer counter, and why forbid self-votes?**
A bare integer counter cannot prevent a user from voting twice or flipping their vote from `UPVOTE` to `DOWNVOTE` with exact delta reversal. Tracking `(voterId, targetId) -> VoteValue` makes deduplication and flips exact. Rejecting self-votes before acquiring any lock prevents trivial reputation farming cheaply.
**Cross-questions to expect:** Why lock per `targetId` instead of one global vote lock? How do you test concurrent votes?
**Trap:** Storing only `Set<String> upvoters` and forgetting that reversing a vote requires knowing the previous direction.

**[Medium] Walk through atomic vote-flipping, exclusive answer acceptance, and Observer/Strategy usage.**
Inside `synchronized(targetLock)`, look up `voter:target`; if identical, return no-op; if flipped, apply `reversal = -delta(old) + delta(new)` (`+/-2`) and invoke `ReputationManager.onVoteCast(author, old, new)` atomically. Inside `synchronized(question.getLock())`, `acceptAnswer` un-accepts any prior `acceptedAnswerId` (revoking `+15`) before marking the new answer accepted (`+15`). `RankingStrategy` swaps `Newest`/`Top`/`Hot` without touching `QAService`, and `QuestionObserver` fires on new answers without coupling `postAnswer` to email/push channels.
**Cross-questions to expect:** Why isolate `ReputationManager` as the sole writer? How does `PrivilegeChecker` gate downvoting?
**Trap:** Updating `voteCount` atomically with `AtomicInteger` while updating `votes` map and `reputation` outside the lock—allowing torn state between tally, vote log, and reputation.

**[Hard] Staff: Decouple trust/reputation as a retrainable pipeline without feedback loops, and migrate in-memory search to a search cluster with zero downtime.**
Keep synchronous voting storing immutable `VoteEvent` records (`(voterId, targetId, oldVal, newVal, ts)`), while moving trust-scoring and anti-brigading weight computation into an async stream/ledger pipeline (materializing effective `reputation` and privilege flags safely without changing `castVote`). Break the trust feedback loop (high reputation -> close-vote moderation -> shapes others' reputation) using **held-out shadow evaluation, time-decayed moderation weights, and human audit sampling** rather than letting automated model scores self-reinforce blindly. To migrate `SearchIndex` from in-memory to Elasticsearch with zero downtime: (1) dual-write new questions to both `InMemoryKeywordIndex` and ES via an outbox/Kafka consumer, (2) backfill historical questions into ES, (3) shadow-read and diff results behind the `SearchIndex` interface, and (4) flip traffic via feature flag.
**Cross-questions to expect:** Why does an `Outbox` table matter for keeping `questions` DB and Elasticsearch consistent?
**Trap:** Calling Elasticsearch synchronously inside `postQuestion()` and failing question creation whenever the search cluster hiccups.

## 7. Takeaways & Connections

- Make `Vote` a first-class `(voterId, targetId)` record and guard check-mutate-reputation inside a per-target lock.
- Route all reputation mutations through `ReputationManager` so initial votes, flips, accepts, and un-accepts never drift.
- Isolate ranking (`RankingStrategy`), search (`SearchIndex`), notifications (`QuestionObserver`), and anti-abuse guards (`VotingGuard`) behind clean interfaces.
- Related patterns: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Notification System](../02-frequent-problems/16-design-notification-system.md), [Design Pub-Sub](../03-domain-specific/23-design-pub-sub.md).
- HLD counterparts: [Search System](../../../05-hld-problems/03-hard/search-system.md) for replacing the in-memory `SearchIndex`, and [Typeahead Search](../../../05-hld-problems/02-medium/typeahead-search.md) for tag suggestions.
