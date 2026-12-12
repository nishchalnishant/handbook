---
module: "System Design / Low-Level Design"
topic: "Design Version Control System"
subtopic: "Content-addressed SHA-256 Blob/Tree/Commit object store, immutable Commit DAG, LCA 3-way merge, fast-forward vs rebase, and mark-and-sweep GC"
prerequisites: ["../../03-design-patterns/02-structural/composite-pattern.md", "../../03-design-patterns/03-behavioral/command-pattern.md", "../../03-design-patterns/03-behavioral/memento-pattern.md"]
difficulty: "advanced"
tags: ["06-lld", "lld", "version-control", "git", "dag", "content-addressable", "java"]
status: "unread"
---

# Design Version Control System

```mermaid
classDiagram
    class Repository {
        -objectStore: ObjectStore
        -branches: Map~String, String~
        -head: String
        -isDetached: boolean
        -stagingArea: Map~String, String~
        +init() void
        +stage(path, content) void
        +commit(message, author) String
        +checkout(ref) void
        +diff(hash1, hash2) DiffResult
        +merge(sourceBranch) String
        +garbageCollect() int
    }
    class ObjectStore {
        -blobs: Map~String, Blob~
        -trees: Map~String, Tree~
        -commits: Map~String, Commit~
        +put(obj) String
        +getCommit(hash) Commit
    }
    class Commit {
        -hash: String
        -parentHashes: List~String~
        -treeHash: String
        -message: String
    }
    class Tree {
        -files: Map~String, String~
        -hash: String
    }
    class Blob {
        -content: String
        -hash: String
    }
    Repository *-- ObjectStore
    ObjectStore o-- Commit
    ObjectStore o-- Tree
    ObjectStore o-- Blob
    Commit --> Tree : snapshots
    Commit --> Commit : parent DAG
    Tree o-- Blob : path to hash
```

## 1. The Problem & Intuition

Earlier composite and memento lessons showed how to snapshot state cheaply; a version control system is that idea applied to a whole directory tree, with history. Design a Git-like local version control system supporting repository initialization, staging, content-addressed commits, branches and detached `HEAD`, commit diffs, fast-forward and 3-way merges via Least Common Ancestor (LCA), and unreachable-object garbage collection.

**Clarifying Q&A and scope:**

- *Object model?* Content-addressed `Blob` (file bytes), `Tree` (sorted `path -> blobHash`), and `Commit` (parent hashes + tree hash + metadata) hashed with SHA-256.
- *Staging & diff?* Explicit staging area (`stage()`), file-level `diff(c1, c2)` (`added`, `removed`, `modified`), plus `checkout(branchOrHash)`.
- *Merge & cleanup?* Implement fast-forward and 3-way merge LCA check plus mark-and-sweep `garbageCollect()`.

**Why naive designs break.** Storing full copies of every file on every commit wastes `O(commits x repo_size)` space even when 99% of files are untouched. Hashing an unsorted `HashMap` to create a `Tree` hash produces different hashes for identical directories depending on map iteration order. And committing *only* the staging area without inheriting unchanged entries from the previous commit's `Tree` silently deletes every untouched file in the repository.

## 2. First-Principles Mechanics

### Core entities and content-addressed DAG

| Entity | Classification | Responsibility |
|---|---|---|
| `Repository` | Facade / Command Handler | Manages `stagingArea`, `workingDir`, `branches`, `HEAD`, and `ObjectStore` |
| `ObjectStore` | Content-Addressed Store | Stores immutable `Blob`, `Tree`, and `Commit` objects keyed by SHA-256 hex digest |
| `Blob` | Immutable Leaf | File content addressed by `sha256(content)`—automatic deduplication and integrity |
| `Tree` | Immutable Composite | Sorted `TreeMap<path, blobHash>` snapshot hashed deterministically |
| `Commit` | DAG Node | Links `parentHashes` (`0` for root, `1` normal, `2` merge) to `treeHash` |
| `DiffResult` | Value Object | Lists `added`, `removed`, and `modified` paths by comparing two `Tree` maps |

### Why CAS + Commit DAG works

The structure is a Merkle DAG: every object's key is the hash of its content, and a `Tree` or `Commit` embeds the hashes of its children, so one commit hash transitively authenticates the entire history and snapshot beneath it. Changing a single byte in an old blob changes its hash, its tree's hash, and every descendant commit's hash. That is why history rewriting always produces new hashes, and why two repositories can compare a single 32-byte tip to know whether they agree.

1. **Deduplication, integrity, and immutability:** Two files with identical text hash to the exact same `Blob` key and share one entry in `ObjectStore`. On disk (like `.git/objects/ab/cdef...`), the first two hex digits shard directories to keep filesystem directories fast.
2. **Branch = O(1) pointer:** A branch is literally `branches.put(name, commitHash)`. Switching or creating branches takes O(1) metadata work, while `HEAD` tracks either a branch name or a detached commit hash.
3. **LCA + 3-way merge + GC:** Collecting ancestor sets via BFS finds the Least Common Ancestor (LCA). If `target` is an ancestor of `source`, **fast-forward** moves the branch pointer in O(1). Otherwise, **3-way merge** compares `(lcaTree, targetTree, sourceTree)`: changes in only one side auto-apply; differing changes to the same path raise a conflict. Rewriting history (`rebase` / `reset`) leaves old commits unreferenced—a mark-and-sweep `garbageCollect()` traverses from **all** branch tips (`Commit -> Tree -> Blobs`) and sweeps unreachable objects.

## 3. Worked Numerical / Trace Example

1. `repo.init()` -> `branches = {"main": null}`, `HEAD = "main"`.
2. `stage("README.md", "# Hi")` -> `commit("init")` creates `Blob(b1)`, `Tree(t1={"README.md": b1})`, `Commit(c1, parent=null)`. `branches["main"] = c1`.
3. `stage("main.py", "print(1)")` -> `commit("add main")` inherits `"README.md": b1` from `c1`'s tree (`t2={"README.md": b1, "main.py": b2}`), creates `Commit(c2, parent=c1)`. Notice `b1` is **reused without copying**.
4. `createBranch("feature")` -> `branches["feature"] = c2`. `checkout("feature")` -> `HEAD = "feature"`.
5. `stage("main.py", "print(2)")` -> `commit("edit")` creates `Blob(b3)`, `Tree(t3={"README.md": b1, "main.py": b3})`, `Commit(c3, parent=c2)`.
6. `diff(c2, c3)` compares `t2` vs `t3`: `added = []`, `removed = []`, `modified = ["main.py"]`.
7. `checkout("main")` then `merge("feature")`: `c2` is an ancestor of `c3`, so `main` fast-forwards `c2 -> c3` with zero merge commit needed!

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;

final class Hashing {
    private Hashing() {}

    public static String sha256(String content) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256")
                .digest(content.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : hash) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException(e);
        }
    }
}

final class Blob {
    private final String content;
    private final String hash;

    private Blob(String content, String hash) {
        this.content = content;
        this.hash = hash;
    }

    public static Blob fromContent(String content) {
        return new Blob(content, Hashing.sha256("blob|" + content));
    }

    public String getContent() { return content; }
    public String getHash() { return hash; }
}

final class Tree {
    private final Map<String, String> files; // sorted path -> blobHash
    private final String hash;

    private Tree(Map<String, String> files, String hash) {
        this.files = Collections.unmodifiableMap(files);
        this.hash = hash;
    }

    public static Tree fromFiles(Map<String, String> input) {
        TreeMap<String, String> sorted = new TreeMap<>(input); // deterministic serialization
        StringBuilder sb = new StringBuilder("tree|");
        for (Map.Entry<String, String> e : sorted.entrySet()) {
            sb.append(e.getKey()).append(':').append(e.getValue()).append(';');
        }
        return new Tree(sorted, Hashing.sha256(sb.toString()));
    }

    public Map<String, String> getFiles() { return files; }
    public String getHash() { return hash; }
}

final class Commit {
    private final String hash;
    private final List<String> parentHashes;
    private final String treeHash;
    private final String message;
    private final String author;

    private Commit(String hash, List<String> parentHashes, String treeHash, String message, String author) {
        this.hash = hash;
        this.parentHashes = Collections.unmodifiableList(new ArrayList<>(parentHashes));
        this.treeHash = treeHash;
        this.message = message;
        this.author = author;
    }

    public static Commit create(List<String> parents, String treeHash, String message, String author, long seq) {
        String raw = String.format("commit|%s|%s|%s|%s|%d", String.join(",", parents), treeHash, message, author, seq);
        return new Commit(Hashing.sha256(raw), parents, treeHash, message, author);
    }

    public String getHash() { return hash; }
    public List<String> getParentHashes() { return parentHashes; }
    public String getTreeHash() { return treeHash; }
    public String getMessage() { return message; }
}

class ObjectStore {
    private final Map<String, Object> objects = new HashMap<>();

    public String put(Blob b) { objects.putIfAbsent(b.getHash(), b); return b.getHash(); }
    public String put(Tree t) { objects.putIfAbsent(t.getHash(), t); return t.getHash(); }
    public String put(Commit c) { objects.putIfAbsent(c.getHash(), c); return c.getHash(); }

    public Blob getBlob(String h) { return (Blob) objects.get(h); }
    public Tree getTree(String h) { return (Tree) objects.get(h); }
    public Commit getCommit(String h) { return (Commit) objects.get(h); }
    public boolean hasCommit(String h) { return objects.get(h) instanceof Commit; }
    public Set<String> allHashes() { return new HashSet<>(objects.keySet()); }
    public void remove(String h) { objects.remove(h); }
}

final class DiffResult {
    private final List<String> added;
    private final List<String> removed;
    private final List<String> modified;

    public DiffResult(List<String> added, List<String> removed, List<String> modified) {
        this.added = added;
        this.removed = removed;
        this.modified = modified;
    }

    public List<String> getAdded() { return added; }
    public List<String> getRemoved() { return removed; }
    public List<String> getModified() { return modified; }
}

class Repository {
    private final ObjectStore store = new ObjectStore();
    private final Map<String, String> branches = new HashMap<>();
    private final Map<String, String> stagingArea = new LinkedHashMap<>();
    private Map<String, String> workingDir = new LinkedHashMap<>();
    private String head = "main";
    private boolean detached = false;
    private long commitSeq = 0;

    public void init() {
        branches.put("main", null);
        head = "main";
        detached = false;
    }

    public void stage(String path, String content) {
        stagingArea.put(path, content);
        workingDir.put(path, content);
    }

    public String currentCommitHash() {
        return detached ? head : branches.get(head);
    }

    public String commit(String message, String author) {
        if (stagingArea.isEmpty()) throw new IllegalStateException("Nothing staged to commit");
        Map<String, String> treeFiles = new HashMap<>();
        String parentHash = currentCommitHash();
        if (parentHash != null) {
            Tree prev = store.getTree(store.getCommit(parentHash).getTreeHash());
            treeFiles.putAll(prev.getFiles());
        }
        for (Map.Entry<String, String> e : stagingArea.entrySet()) {
            String bh = store.put(Blob.fromContent(e.getValue()));
            treeFiles.put(e.getKey(), bh);
        }
        String th = store.put(Tree.fromFiles(treeFiles));
        List<String> parents = parentHash == null ? Collections.emptyList() : List.of(parentHash);
        Commit c = Commit.create(parents, th, message, author, ++commitSeq);
        store.put(c);
        if (detached) head = c.getHash();
        else branches.put(head, c.getHash());
        stagingArea.clear();
        return c.getHash();
    }

    public void createBranch(String name) {
        String cur = currentCommitHash();
        if (cur == null) throw new IllegalStateException("Cannot branch before first commit");
        branches.put(name, cur);
    }

    public void checkout(String ref) {
        String targetHash;
        if (branches.containsKey(ref)) {
            head = ref;
            detached = false;
            targetHash = branches.get(ref);
        } else if (store.hasCommit(ref)) {
            head = ref;
            detached = true;
            targetHash = ref;
        } else {
            throw new IllegalArgumentException("Unknown ref: " + ref);
        }
        if (targetHash != null) {
            Tree t = store.getTree(store.getCommit(targetHash).getTreeHash());
            workingDir = new LinkedHashMap<>();
            for (Map.Entry<String, String> e : t.getFiles().entrySet()) {
                workingDir.put(e.getKey(), store.getBlob(e.getValue()).getContent());
            }
        }
    }

    public DiffResult diff(String hash1, String hash2) {
        Map<String, String> f1 = store.getTree(store.getCommit(hash1).getTreeHash()).getFiles();
        Map<String, String> f2 = store.getTree(store.getCommit(hash2).getTreeHash()).getFiles();
        List<String> added = new ArrayList<>(), removed = new ArrayList<>(), modified = new ArrayList<>();
        for (String p : f2.keySet()) if (!f1.containsKey(p)) added.add(p);
        for (String p : f1.keySet()) {
            if (!f2.containsKey(p)) removed.add(p);
            else if (!Objects.equals(f1.get(p), f2.get(p))) modified.add(p);
        }
        return new DiffResult(added, removed, modified);
    }

    public Set<String> getAncestors(String startHash) {
        Set<String> visited = new HashSet<>();
        Deque<String> queue = new ArrayDeque<>();
        if (startHash != null) queue.add(startHash);
        while (!queue.isEmpty()) {
            String h = queue.poll();
            if (!visited.add(h)) continue;
            Commit c = store.getCommit(h);
            if (c != null) queue.addAll(c.getParentHashes());
        }
        return visited;
    }

    public String findCommonAncestor(String h1, String h2) {
        Set<String> a1 = getAncestors(h1);
        Deque<String> q = new ArrayDeque<>();
        Set<String> seen = new HashSet<>();
        if (h2 != null) q.add(h2);
        while (!q.isEmpty()) {
            String h = q.poll();
            if (!seen.add(h)) continue;
            if (a1.contains(h)) return h;
            Commit c = store.getCommit(h);
            if (c != null) q.addAll(c.getParentHashes());
        }
        return null;
    }

    public String merge(String sourceBranch) {
        if (detached) throw new IllegalStateException("Cannot merge onto detached HEAD");
        String srcHash = branches.get(sourceBranch);
        String tgtHash = currentCommitHash();
        if (srcHash == null) throw new IllegalArgumentException("Unknown branch: " + sourceBranch);
        if (getAncestors(srcHash).contains(tgtHash)) {
            branches.put(head, srcHash);
            checkout(head);
            return "fast-forward";
        }
        String lca = findCommonAncestor(srcHash, tgtHash);
        Map<String, String> base = lca == null ? Collections.emptyMap()
            : store.getTree(store.getCommit(lca).getTreeHash()).getFiles();
        Map<String, String> ours = store.getTree(store.getCommit(tgtHash).getTreeHash()).getFiles();
        Map<String, String> theirs = store.getTree(store.getCommit(srcHash).getTreeHash()).getFiles();
        Set<String> allPaths = new HashSet<>();
        allPaths.addAll(base.keySet());
        allPaths.addAll(ours.keySet());
        allPaths.addAll(theirs.keySet());

        Map<String, String> merged = new HashMap<>();
        for (String p : allPaths) {
            String b = base.get(p), o = ours.get(p), t = theirs.get(p);
            if (Objects.equals(o, t)) { if (o != null) merged.put(p, o); }
            else if (Objects.equals(o, b)) { if (t != null) merged.put(p, t); }
            else if (Objects.equals(t, b)) { if (o != null) merged.put(p, o); }
            else throw new IllegalStateException("Merge conflict on: " + p);
        }
        String th = store.put(Tree.fromFiles(merged));
        Commit mc = Commit.create(List.of(tgtHash, srcHash), th, "Merge " + sourceBranch, "system", ++commitSeq);
        store.put(mc);
        branches.put(head, mc.getHash());
        checkout(head);
        return mc.getHash();
    }

    public int garbageCollect() {
        Set<String> reachable = new HashSet<>();
        for (String tip : branches.values()) {
            if (tip != null) reachable.addAll(getAncestors(tip));
        }
        if (detached && store.hasCommit(head)) reachable.addAll(getAncestors(head));
        for (String ch : new ArrayList<>(reachable)) {
            Commit c = store.getCommit(ch);
            if (c != null) {
                reachable.add(c.getTreeHash());
                Tree t = store.getTree(c.getTreeHash());
                if (t != null) reachable.addAll(t.getFiles().values());
            }
        }
        int deleted = 0;
        for (String h : store.allHashes()) {
            if (!reachable.contains(h)) { store.remove(h); deleted++; }
        }
        return deleted;
    }

    public Map<String, String> getWorkingDir() { return Collections.unmodifiableMap(workingDir); }
    public ObjectStore getStore() { return store; }
}

public class VcsDemo {
    public static void main(String[] args) {
        // 1. CAS deduplication
        assert Blob.fromContent("same").getHash().equals(Blob.fromContent("same").getHash());

        Repository repo = new Repository();
        repo.init();
        repo.stage("README.md", "# Hello");
        String c1 = repo.commit("init", "alice");
        repo.stage("main.py", "print(1)");
        String c2 = repo.commit("add main", "alice");

        repo.createBranch("feature");
        repo.checkout("feature");
        repo.stage("main.py", "print(2)");
        String c3 = repo.commit("update main", "alice");

        DiffResult d = repo.diff(c2, c3);
        assert d.getAdded().isEmpty() && d.getRemoved().isEmpty() && d.getModified().equals(List.of("main.py"));

        // 2. Fast-forward merge back on main + non-conflicting 3-way merge
        repo.checkout("main");
        assert repo.merge("feature").equals("fast-forward");
        assert repo.getWorkingDir().get("main.py").equals("print(2)");

        repo.createBranch("side");
        repo.stage("a.txt", "alpha");
        repo.commit("add a", "alice");
        repo.checkout("side");
        repo.stage("b.txt", "beta");
        repo.commit("add b", "bob");
        repo.checkout("main");
        String mc = repo.merge("side");
        assert repo.getStore().getCommit(mc).getParentHashes().size() == 2;
        assert repo.getWorkingDir().containsKey("a.txt") && repo.getWorkingDir().containsKey("b.txt");
        assert repo.garbageCollect() == 0;
        assert c1 != null;
        System.out.println("VcsDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Non-deterministic `Tree` hash | Identical directories produce different hashes | Iterating unsorted `HashMap` before SHA-256 | Sort entries in a `TreeMap` prior to hashing |
| Partial commit wipes repo | Unmodified files vanish in commit `C2` | Building `Tree` solely from `stagingArea` | Inherit `prevTree.getFiles()` first, then overlay staged paths |
| Broken GC deletes live blobs | Checkout fails after `garbageCollect()` | Only traversing `HEAD` instead of all branches/tags | Mark from every branch tip + detached `HEAD` (`Commit -> Tree -> Blob`) |
| Merge conflict silently picks one | Parallel edits overwrite silently | Skipping 3-way LCA comparison | Compare `(base, ours, theirs)` per path and abort on divergent edits |
| Ambiguous commit serialization | Two different commits hash identically, or a message containing `\|` shifts fields | Fields joined with a delimiter that can appear inside a field | Length-prefix each field (Git writes `commit <len>\0...`) and include a timestamp or sequence number |
| Criss-cross merges | Wrong merge base picked when two branches merged into each other earlier | `findCommonAncestor` returns the first common ancestor found by BFS, not the lowest one | Compute all merge bases and pick the one that is not an ancestor of another (Git's recursive/ort strategy merges multiple bases) |
| Concurrent writers corrupt refs | Two processes move `main` and one commit is lost | Branch pointer updated with a plain write | Update refs with compare-and-swap on the old hash under a lock file (`main.lock`), as Git does |
| Rebase breaks shared branches | Teammates get divergent histories | Rebase rewrites commit hashes in place | Rebase only unpushed local branches; merge shared branches |

**What breaks first in practice:** **forgetting to carry forward unchanged tree entries** on commit and **non-deterministic map hashing** breaking blob/tree deduplication.

## 6. Interview Angles

**[Easy] Why does Git use content-addressed storage (`Blob`, `Tree`, `Commit`), and how is a branch represented?**
Every object is stored under the cryptographic hash of its contents, giving automatic deduplication (unchanged files share one `Blob` across commits), tamper/corruption detection, and immutability. A branch is simply a named pointer (`String -> commitHash`), so creating or moving a branch is an O(1) dictionary write.
**Cross-questions to expect:** What happens when you commit in detached `HEAD` state? How does `diff(c1, c2)` avoid reading file bytes for unchanged files?
**Trap:** Storing full copies of every file inside every `Commit` instead of sharing `Blob` and `Tree` hashes.

**[Medium] Walk through fast-forward vs 3-way merge using LCA, and how garbage collection cleans up orphaned commits.**
Use BFS over the parent DAG (`Commit.getParentHashes()`) to find the Least Common Ancestor (LCA). If the current branch tip is an ancestor of the source branch, fast-forward moves the pointer in O(1); otherwise, 3-way merge checks `(base, ours, theirs)` per file—taking whichever side changed from `base`, or raising a conflict if both diverged. Rebase and `reset` orphan unreachable commits; mark-and-sweep GC walks all branch tips (`Commit -> Tree -> Blob`) and deletes unmarked objects.
**Cross-questions to expect:** Why does a merge commit have two parents? How do `.git/objects/ab/cdef...` directories scale on disk?
**Trap:** Running GC from `HEAD` alone, which deletes commits and blobs belonging to other active branches.

**[Hard] Scale an 8 GB / 2M-commit monorepo where `clone` takes 40 minutes, and handle a secret leaked 200 commits ago.**
Replace full upfront clones with **shallow clones** (`--depth=1`, dropping history traversal) and **partial/blobless clones** (`--filter=blob:none`, fetching commit DAG + trees immediately and lazy-fetching blobs on checkout—trading offline `git log -p` / `blame` availability for sub-minute clones). To scrub a secret committed 200 commits back, run a history rewrite (`git filter-repo`) across all refs, force-push protected branches, and require all 50 developers to re-clone (or `rebase --onto`) rather than merging stale local commits that re-introduce the secret—**and rotate/revoke the secret immediately**, because anyone who already fetched or forked those old hashes still holds a local copy.
**Cross-questions to expect:** Compare shallow vs blobless partial clones for CI bots vs developers. Why isn't rewriting Git history enough to neutralize a leaked API key?
**Trap:** Assuming `filter-repo` + force-push erases the secret from developer workstations or CI caches without credential rotation.

## 7. Takeaways & Connections

- **Content-addressed `Blob` + sorted `Tree` + parent `Commit` DAG** deliver deduplication, O(1) branch pointers, and O(changed paths) diffs.
- **LCA + 3-way merge** resolves independent branch edits cleanly while surfacing true parallel conflicts.
- **Mark-and-sweep GC** must trace all branches and tags (`Commit -> Tree -> Blobs`) before sweeping unreachable hashes.
- Real Git hashes with SHA-1 (migrating to SHA-256), stores objects zlib-compressed, and packs similar blobs as deltas in packfiles; this lesson keeps full objects for clarity.
- HLD counterpart: [Design GitHub-style Code Repository](../../../05-hld-problems/03-hard/github-code-repo.md), which scales this object model to replicated storage and pull requests.

Related: [Composite Pattern](../../03-design-patterns/02-structural/composite-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Memento Pattern](../../03-design-patterns/03-behavioral/memento-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Design S3 Object Storage](26-design-s3-object-storage.md), [Design Text Editor](31-design-text-editor.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
