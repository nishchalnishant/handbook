---
module: "System Design / Low-Level Design"
topic: "Design a Nested Comment System"
subtopic: "Composite comment trees, per-level Strategy sorting, soft-delete tombstones, and SQL adjacency list vs materialized path"
prerequisites: ["../../03-design-patterns/02-structural/composite-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md"]
difficulty: "intermediate"
tags: ["lld", "comment-system", "composite", "strategy", "tree", "materialized-path"]
status: "unread"
---

# Design a Nested Comment System

```mermaid
classDiagram
    class CommentService {
        -Dict~str, CommentTree~ trees
        +addComment(postId, userId, text, parentId) Comment
        +getSortedTree(postId, SortStrategy) List~Comment~
        +likeComment(postId, commentId, userId)
        +deleteComment(postId, commentId)
    }
    class CommentTree {
        -String postId
        -Map~String, Comment~ commentMap
        -List~Comment~ roots
        +insert(Comment c)
        +find(String commentId) Comment
    }
    class Comment {
        -String commentId
        -String parentId
        -String text
        -Set~String~ likedBy
        -List~Comment~ children
        -boolean isDeleted
        +toggleLike(String userId)
        +softDelete()
    }
    class SortStrategy {
        <<interface>>
        +sort(List~Comment~ comments) List~Comment~
    }
    CommentService *-- CommentTree : "per post"
    CommentTree *-- Comment : "indexes O(1)"
    Comment o-- Comment : "children (Composite)"
    CommentService ..> SortStrategy : "applies per sibling level"
```

## 1. The Problem & Intuition

The [Composite pattern](../../03-design-patterns/02-structural/composite-pattern.md) lets a node and a collection of nodes be treated uniformly, and a reply tree is exactly that: every comment can hold more comments. The design question is less about the tree itself than about what to do when users delete, like and sort inside it.

**Prompt:** Design a nested comment system (Reddit / YouTube / Hacker News) where users add top-level comments, reply to arbitrary depth, toggle unique likes, soft-delete comments without wiping reply threads, and fetch threads sorted by time or popularity.

**Clarifying dialogue:**

- *Max nesting depth?* No hard limit (typically <= 10 levels in practice).
- *Supported sort orders?* Time ascending, time descending, and likes descending.
- *Deleting a parent comment?* Soft delete: keep replies intact and render the parent as `"[deleted]"`.
- *Likes?* Unique per user; calling like again toggles it off.
- *Persistence & pagination?* Model the clean in-memory OOP design and discuss relational tree storage + cursor pagination in deep dives.

**Scope:** **In scope:** add/reply comments, unique toggleable likes, soft deletion, sibling-level Strategy sorting, and tree reconstruction. **Out of scope:** authentication, ML spam filtering, push notifications.

**Why the naive design breaks.** Storing comments in a flat list and scanning for `c.parent_id == target` on every reply degrades to `O(N)` per insert and makes nested rendering clumsy. Hard-deleting a parent comment (`DELETE CASCADE`) wipes out entire active reply subtrees underneath it. And sorting a flattened BFS list globally breaks parent-child visual grouping—sorting must happen recursively *among siblings at each depth*.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Comment` | Composite node holding `comment_id`, `post_id`, `user_id`, `parent_id`, `text`, `liked_by: set[str]`, `children: list[Comment]`, `is_deleted` |
| `CommentTree` | Per-post index (`comment_map: dict[str, Comment]` for `O(1)` lookup + `roots: list[Comment]`) |
| `CommentService` | Application entry point managing `trees` per `post_id`, input validation, and Strategy sorting |
| `SortStrategy` | Swappable ordering (`ByTimeAscending`, `ByTimeDescending`, `ByLikes`) applied per sibling level |

Notice why `Comment` keeps **both** `parent_id` and `children`: `children` drives fast in-memory recursive tree traversal, while `parent_id` is what persists cleanly to a database row so the tree can be reconstructed on reload.

### Patterns applied and rejected

- **Composite (`Comment`):** Every comment holds child `Comment` replies, allowing recursive sibling sorting, serialization, and flagging uniformly at any depth.
- **Strategy (`SortStrategy`):** Decouples `ByTimeAscending`, `ByTimeDescending`, and `ByLikes` (and future Reddit "Controversial/Wilson score") from `CommentTree`.
- **Moderation flags (code extension):** `flag_comment` records one flag per reporter and sets `auto_hidden` once `FLAG_THRESHOLD` (5) distinct users report. Keying flags by reporter id stops one user from hiding a comment alone.
- **Observer (borderline, skipped):** Add only when replies trigger async push notifications, mention emails, or moderation queues.

### Relational tree storage comparison

| Approach | Representation | Read Full Thread | Re-parenting / Writes | Best Fit |
|---|---|---|---|---|
| **Adjacency List** | `parent_id` FK | `WITH RECURSIVE` CTE | `O(1)` simple `INSERT` | Standard comments (rarely moved) |
| **Materialized Path** | `path = "c1/c4/c9"` | Single `WHERE path LIKE 'c1/%'` | Must update all descendant paths | Fast subtree reads, rare moves |
| **Nested Sets** | `(lft, rgt)` integers | Single `BETWEEN lft AND rgt` | Updates ~50% of table on insert | Read-only static taxonomies (bad for comments) |

## 3. Worked Numerical / Trace Example

Trace on `post1`: Alice comments `c1`, Bob replies `c2`, Carol likes then unlikes `c2`, Alice soft-deletes `c1`:

| Step | Call | Tree / State Change | Result |
|---|---|---|---|
| 1 | `add_comment("post1", "alice", "Great post!")` | `roots = [c1]`, `comment_map["c1"]` | `c1` created |
| 2 | `add_comment("post1", "bob", "Agreed!", parent_id="c1")` | `c1.children = [c2]`, `comment_map["c2"]` | `c2` nested under `c1` |
| 3 | `like_comment("post1", "c2", "carol")` | `c2.liked_by = {"carol"}` | `like_count == 1` |
| 4 | `like_comment("post1", "c2", "carol")` | `c2.liked_by = set()` | Toggled off (`0`) |
| 5 | `delete_comment("post1", "c1")` | `c1.is_deleted = True`, `c1.text = "[deleted]"` | `c2` remains visible under `[deleted]` |

Recursive sibling sorting across `N` comments in a thread costs `O(N log N)` total (`sum(k_i log k_i) <= N log N` where `k_i` is each parent's child count).

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Protocol, Set


@dataclass
class Comment:
    comment_id: str
    post_id: str
    user_id: str
    text: str
    parent_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    children: List[Comment] = field(default_factory=list)
    liked_by: Set[str] = field(default_factory=set)
    flags: Dict[str, str] = field(default_factory=dict)
    is_deleted: bool = False
    auto_hidden: bool = False

    def toggle_like(self, user_id: str) -> None:
        if user_id in self.liked_by:
            self.liked_by.remove(user_id)
        else:
            self.liked_by.add(user_id)

    def like_count(self) -> int:
        return len(self.liked_by)

    def soft_delete(self) -> None:
        self.is_deleted = True
        self.text = "[deleted]"


class SortStrategy(Protocol):
    def sort(self, comments: List[Comment]) -> List[Comment]: ...


class ByTimeAscending:
    def sort(self, comments: List[Comment]) -> List[Comment]:
        return sorted(comments, key=lambda c: c.created_at)


class ByTimeDescending:
    def sort(self, comments: List[Comment]) -> List[Comment]:
        return sorted(comments, key=lambda c: c.created_at, reverse=True)


class ByLikes:
    def sort(self, comments: List[Comment]) -> List[Comment]:
        return sorted(comments, key=lambda c: c.like_count(), reverse=True)


class CommentTree:
    def __init__(self, post_id: str) -> None:
        self.post_id = post_id
        self.comment_map: Dict[str, Comment] = {}
        self.roots: List[Comment] = []

    def insert(self, comment: Comment) -> None:
        self.comment_map[comment.comment_id] = comment
        if comment.parent_id is None:
            self.roots.append(comment)
        else:
            parent = self.find(comment.parent_id)
            parent.children.append(comment)

    def find(self, comment_id: str) -> Comment:
        if comment_id not in self.comment_map:
            raise KeyError(f"Comment {comment_id} not found")
        return self.comment_map[comment_id]


class CommentService:
    FLAG_THRESHOLD = 5

    def __init__(self) -> None:
        self._trees: Dict[str, CommentTree] = {}

    def _get_tree(self, post_id: str) -> CommentTree:
        if post_id not in self._trees:
            self._trees[post_id] = CommentTree(post_id)
        return self._trees[post_id]

    def add_comment(self, post_id: str, user_id: str, text: str, parent_id: Optional[str] = None) -> Comment:
        if not text or not text.strip():
            raise ValueError("Comment text cannot be empty")
        tree = self._get_tree(post_id)
        if parent_id is not None and parent_id not in tree.comment_map:
            raise KeyError(f"Parent comment {parent_id} not found")
        comment = Comment(
            comment_id=str(uuid.uuid4()),
            post_id=post_id,
            user_id=user_id,
            text=text.strip(),
            parent_id=parent_id,
        )
        tree.insert(comment)
        return comment

    def like_comment(self, post_id: str, comment_id: str, user_id: str) -> None:
        self._get_tree(post_id).find(comment_id).toggle_like(user_id)

    def delete_comment(self, post_id: str, comment_id: str) -> None:
        self._get_tree(post_id).find(comment_id).soft_delete()

    def flag_comment(self, post_id: str, comment_id: str, reporter_id: str, reason: str) -> None:
        comment = self._get_tree(post_id).find(comment_id)
        if reporter_id == comment.user_id:
            raise ValueError("Cannot flag your own comment")
        comment.flags[reporter_id] = reason
        if len(comment.flags) >= self.FLAG_THRESHOLD:
            comment.auto_hidden = True

    def _sort_recursive(self, nodes: List[Comment], strategy: SortStrategy) -> List[Comment]:
        ordered = strategy.sort(nodes)
        for node in ordered:
            node.children = self._sort_recursive(node.children, strategy)
        return ordered

    def get_sorted_tree(self, post_id: str, strategy: SortStrategy, page: int = 0, size: int = 50) -> List[Comment]:
        tree = self._get_tree(post_id)
        sorted_roots = self._sort_recursive(tree.roots, strategy)
        start = page * size
        return sorted_roots[start : start + size]
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Orphaned reply subtrees | Active replies disappear when parent deleted | Hard `DELETE CASCADE` on parent comment | Soft delete (`is_deleted=True`, text `"[deleted]"`) or tombstone row |
| Broken tree sort | Replies appear disconnected from parents | Sorting a flat BFS list globally instead of per sibling list | Sort recursively on `roots` and each `node.children` (`O(N log N)`) |
| Duplicate / racing likes | `like_count` drifts or double-counts on retries | Non-atomic check-then-add in memory across nodes | SQL `INSERT INTO likes ... ON CONFLICT DO NOTHING` or Redis `SADD`/`SREM` |
| Deep thread `RecursionError` | Server crashes serializing 2,000-deep comment chain | Recursive DFS on unbounded user-generated depth | Enforce UI/API max depth or render iteratively with explicit stack + "Continue thread" |
| Unvalidated parent | Reply attached to a comment on a different post, or to a missing id | Looking up `parent_id` globally instead of in the post's own tree | Resolve the parent inside `trees[post_id]` only (the code raises `KeyError`) |
| Full-thread OOM fetch | Popular post with 100K comments stalls DB/API | Loading entire tree instead of cursor-paginating roots & children | Paginate roots + lazy-load deep children via `(parent_id, cursor)` |

**What breaks first in practice:** **unbounded thread retrieval** on viral posts (loading 50,000 comments synchronously into RAM) and **recursive CTE latency** once a single `comments` table passes tens of millions of rows without partitioning by `post_id`.

## 6. Interview Angles

**[Easy] Why keep both `parent_id` and `children` on `Comment`, and why soft-delete instead of hard-delete?**
`children` makes in-memory recursive tree traversal and sibling sorting `O(1)` per hop, while `parent_id` is the foreign key persisted to storage so trees can be rebuilt after a restart. Soft deletion replaces the text with `"[deleted]"` while keeping the node and its `children` intact so useful reply discussions are not destroyed.
**Cross-questions to expect:** How do you enforce one like per user in a distributed DB? Can a user reply to a soft-deleted comment?
**Trap:** Returning a flat BFS list without sorting per sibling level or omitting `parent_id`/`depth` metadata for client tree reconstruction.

**[Medium] Compare Adjacency List, Materialized Path, and Nested Sets in SQL, and explain cursor pagination.**
Adjacency list (`parent_id`) has `O(1)` inserts and fetches subtrees via `WITH RECURSIVE` CTEs—best when comments are rarely reparented. Materialized path (`path = "c1/c4/c9"`) fetches an entire subtree in one `LIKE 'c1/%'` query without recursion, at the cost of rewriting descendant paths if a node ever moves. Nested Sets (`lft/rgt`) hurt write throughput badly because every insert rewrites half the table. Paginate using `(parent_id, cursor)` to fetch top-level roots first and lazy-load `"Load more replies"` per branch.
**Cross-questions to expect:** How do you pin a moderator comment at the top regardless of sort strategy?
**Trap:** Picking Nested Sets for a write-heavy comment system.

**[Hard] At 10M+ comments across posts, a recursive CTE slows down. Design sharding, cross-shard moderation subtree delete, and zero-downtime migration.**
Shard `comments` by **`post_id`** (not `comment_id`!) so every thread lives co-located on a single shard—keeping `WITH RECURSIVE` or materialized-path queries strictly single-shard and avoiding cross-shard joins altogether. Cache hot posts' top-200 comment trees in Redis. If a moderator still deletes a subtree (or bans a user across posts), mark the parent tombstoned synchronously on its shard and fan out async moderation tombstones via Kafka (`comment-moderation`) to clean child notifications/counts; track per-post `comment_count` via an approximate buffered counter (eventual consistency is invisible on `"12.4K comments"`). Migrate from a single DB table with zero downtime via **dual-write + backfill + shadow-read verification** on `post_id`-sharded storage before flipping read traffic.
**Cross-questions to expect:** When does sharding by `post_id` still create a hot shard (a viral celebrity post)? How do you mitigate it (read-replica + Redis tree cache + buffered count updates)?
**Trap:** Sharding comments by `comment_id`, forcing scatter-gather across every shard just to load one post's thread.

## 7. Takeaways & Connections

- Model threads with **Composite** (`Comment` owning `children`) backed by a per-post `comment_map` for `O(1)` lookups.
- Always **sort per sibling level** (`Strategy`) and **soft-delete** parents so reply context survives.
- Shard distributed comment stores by **`post_id`** (co-locating each thread) and paginate roots + `"load more"` cursors.
- Related patterns: [Composite Pattern](../../03-design-patterns/02-structural/composite-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md).
- SOLID & method: [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Sharding and caching a comment store at scale builds on [Data Partitioning](../../../02-building-blocks/03-data-partitioning/README.md) and the [Caching Layer](../../../02-building-blocks/02-performance/01-caching-layer.md).
- Practice next: [Design Pub/Sub](../03-domain-specific/23-design-pub-sub.md), [Design Inventory Management](../03-domain-specific/24-design-inventory-management.md).
