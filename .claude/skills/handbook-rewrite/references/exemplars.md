# Exemplars & Anti-Patterns (Before vs. After)

Use these concrete comparisons from this repository to calibrate tone, flow, and structure.

---

## Anti-Pattern 1: Stitched Multi-Pass Summaries (`dsa/`, `devops/`)

**Legacy anti-pattern (never leave this in a rewritten file):**
```markdown
## Core Idea
- Trees solve hierarchy...
### One-Page Map
[45-line ASCII box repeating traversals, BST, LCA...]
---
## 1. Concept Overview
Hierarchical structure...
#### 1. Improved Notes: Advanced Traversals
```
**Why it fails:** The reader hits the same idea three times before seeing a single concrete trace or intuition bridge, and `"Improved Notes"` exposes an unedited AI append seam.

**Target gold-standard opening (modeled on `ai-engineering/`):**
```markdown
---
module: "02 — Data Structures"
topic: "Trees & Binary Search Trees"
subtopic: "DFS Contracts, BST Invariants, LCA, and Tree DP"
prerequisites: ["01-recursion.md"]
difficulty: "intermediate"
tags: ["trees", "bst", "dfs", "lca", "tree-dp"]
status: "unread"
---
# Trees & Binary Search Trees

```mermaid
flowchart TD
    IN["Tree Problem"] --> Q1{"Sorted Order Lookup?"}
    Q1 -->|Yes| BST["BST Invariant (left < root < right)"]
    Q1 -->|No| Q2{"Level-by-Level Distance?"}
    Q2 -->|Yes| BFS["BFS Queue O(W) Space"]
    Q2 -->|No| DFS["Post-Order Return Contract (Tree DP / LCA)"]
```

## 1. The Problem & Intuition

Sorted arrays give you $O(\log n)$ binary search, yet every insertion shifts $O(n)$ elements. Linked lists give you $O(1)$ pointer splicing, yet lose random access and drop search back to $O(n)$. **Binary Search Trees resolve this tension by keeping sorted order inside pointers**: at every node, everything in the left subtree is strictly smaller and everything in the right subtree is strictly larger—letting you discard half the remaining nodes per comparison while updating links locally...
```

---

## Anti-Pattern 2: Callouts Before Frontmatter & Hand-Waved Sizing (`system-design/`)

**Legacy anti-pattern (breaks YAML/GitBook parsers):**
```markdown
> [!NOTE]
> **5-Minute Summary** ...

---
module: 02-building-blocks
---
# Load Balancers
```
**Fix:** Always start line 1 with `---` YAML frontmatter. Fold any 5-minute summary takeaways cleanly into `# Title` + Mermaid + `## 1. The Problem & Intuition` + `## 7. Takeaways & Connections`, and back every scaling claim with arithmetic in `## 3. Worked Capacity Calculation`.

---

## Anti-Pattern 3: GitBook Export Artifacts & Dead Links (`trading/`)

**Legacy anti-pattern:**
```markdown
* **Analysts** find undervalued stocks.&#x20;
...
## Are Markets Efficient?

*(empty heading)*
...
See [Complete Summary](Summary/Master_Summary.md)  <!-- dead path! -->
```
**Fix:** Strip all HTML entities (`&#x20;`, `&nbsp;`), populate or merge empty headings into coherent prose, verify every relative path (`technical-analysis/summary.md`, `options-trading/summary.md`), and turn passive bullets into worked P&L/risk examples (`Risk $100 per trade / $2.00 stop distance = 50 shares`).

---

## Anti-Pattern 4: Unquoted Mermaid Special Characters (Syntax Bomb)

- **Wrong:** `A[Prefill Phase (Compute Bound)] -->|High TTFT (p99 > 500ms)| B[Add Tensor Parallelism (TP=4)]`
- **Right:** `A["Prefill Phase (Compute Bound)"] -->|"High TTFT (p99 > 500ms)"| B["Add Tensor Parallelism (TP=4)"]`

*(If a node or edge label contains spaces, parentheses `()`, slashes `/`, braces `{}`, angle brackets `<>`, or colons `:`, ALWAYS wrap the label text in double quotes.)*
