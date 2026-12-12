---
module: "System Design / Low-Level Design"
topic: "Design Unlock Pattern"
subtopic: "3x3 skip-map geometry, DFS backtracking count, symmetry pruning, and secure pattern storage"
prerequisites: ["../../02-solid-principles/01-single-responsibility.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "unlock-pattern", "dfs", "backtracking", "constraint-validation", "java"]
status: "unread"
---

# Design Unlock Pattern

```mermaid
classDiagram
    class UnlockPatternGrid {
        -Map~Integer, int[]~ pos
        -Map~Integer, Integer~ skip
        +UnlockPatternGrid()
        +getSkip(int a, int b) Integer
    }
    class PatternValidator {
        -UnlockPatternGrid grid
        +isValid(List~Integer~ pattern) boolean
    }
    class PatternCounter {
        -UnlockPatternGrid grid
        +countPatterns(int minLen, int maxLen) int
        +countPatternsOptimized(int minLen, int maxLen) int
        -dfs(int current, boolean[] visited, int remaining) int
    }
    class PatternAuthService {
        -PatternValidator validator
        -byte[] salt
        -byte[] storedHash
        +register(List~Integer~ pattern)
        +verify(List~Integer~ input) boolean
    }
    PatternValidator --> UnlockPatternGrid : "queries skips"
    PatternCounter --> UnlockPatternGrid : "queries skips"
    PatternAuthService --> PatternValidator : "validates before hashing"
```

## 1. The Problem & Intuition

An Android-style lock screen uses a $3 \times 3$ grid of dots numbered `1` to `9`. Users swipe a sequence of `4` to `9` distinct dots. Moving directly from `1` to `3` passes straight over dot `2`, which is illegal **unless `2` was already visited earlier in the pattern** (for example, `2 -> 1 -> 3 -> 9` is valid, whereas `1 -> 3 -> 9 -> 7` is invalid).

Hardcoding those jump rules inside `if/else` checks tangles geometry with traversal and breaks if the grid changes. Separating the **grid skip geometry** (`UnlockPatternGrid`) from **sequence validation** (`PatternValidator`) and **combinatorial counting** (`PatternCounter`) turns a graph-constraint problem into clean, single-responsibility OOP modules.

### Clarifying Scope

- **Grid:** Standard $3 \times 3$ dots (`1..9`); discuss generalizing to $n \times n$ as a follow-up.
- **Rules:** Minimum length `4`, maximum `9`; no dot may be revisited; order matters (`1->2->3->6 != 6->3->2->1`); crossing an intermediate dot requires that midpoint dot to be in `visited`.
- **Operations:** Validate a given pattern and count all valid patterns in length range `[m, n]`.
- **Out of scope:** Touch-screen gesture smoothing and OS UI rendering.

## 2. First-Principles Mechanics

Three core classes separate geometry, single-path validation, and exhaustive search:

| Entity | Responsibility |
|---|---|
| `UnlockPatternGrid` | Maps dots `1..9` to `(row, col)` and precomputes the `skip[(a, b)] = c` lookup table |
| `PatternValidator` | Validates length (`4..9`), range (`1..9`), uniqueness, and skip constraints in $O(L)$ |
| `PatternCounter` | Runs DFS backtracking over unvisited dots and uses $D_4$ symmetry to cut search by 3x |

### Midpoint Skip Geometry

Lay out the $3 \times 3$ grid with 0-indexed coordinates:

- Row 0: `1(0,0)  2(0,1)  3(0,2)`
- Row 1: `4(1,0)  5(1,1)  6(1,2)`
- Row 2: `7(2,0)  8(2,1)  9(2,2)`

A segment from dot $A=(r_A, c_A)$ to $B=(r_B, c_B)$ passes through an integer grid point $C$ on a $3 \times 3$ grid **if and only if** $(r_A + r_B)$ and $(c_A + c_B)$ are both even, placing $C$ at the exact midpoint $((r_A + r_B)/2, (c_A + c_B)/2)$ with $C \notin \{A, B\}$. Knight moves like `1 -> 6` (`(0,0) -> (1,2)`) have row sum `1`, which is odd, so no grid point lies between them and the move is always legal. Precomputing all $9 \times 8 = 72$ ordered pairs takes negligible startup time and turns runtime skip checks into $O(1)$ map/array lookups. (For an $n \times n$ grid with $n \ge 4$, a jump can cross *multiple* dots, checked via $\gcd(|r_B - r_A|, |c_B - c_A|) > 1$.)

### Symmetry Pruning ($D_4$) & Complexity

The $3 \times 3$ grid has 8 symmetries (4 rotations $\times$ 2 reflections), partitioning the 9 starting dots into just **3 equivalence classes**:

1. **4 Corners (`1, 3, 7, 9`):** identical pattern counts -> compute from `1` and multiply by `4`.
2. **4 Edge midpoints (`2, 4, 6, 8`):** identical counts -> compute from `2` and multiply by `4`.
3. **1 Center (`5`):** unique -> compute from `5` and multiply by `1`.

Worst-case time without pruning is $O(9!)$, reduced by symmetry to $3 \times O(8!)$ ($3 \times 40{,}320$ upper bound, and far fewer after skip pruning). Backtracking DFS outperforms BFS here because DFS tracks one mutable `visited` array along the active call stack in $O(9)$ space instead of materializing $389{,}112$ partial path sets in a BFS queue.

## 3. Worked Numerical / Trace Example

Precomputed skip pairs for $3 \times 3$ (symmetric in both directions):
- Horizontal/Vertical: `(1,3)->2`, `(4,6)->5`, `(7,9)->8`, `(1,7)->4`, `(2,8)->5`, `(3,9)->6`
- Diagonals: `(1,9)->5`, `(3,7)->5` (total: **16 directed skip edges** out of 72).

Validation trace on three candidate sequences:

| Pattern | Step | Skip lookup `skip(prev, cur)` | `visited` before move | Decision |
|---|---|---|---|---|
| `[1, 2, 3, 6]` | `1 -> 2` | `null` | `{1}` | OK (`visited={1,2}`) |
| `[1, 2, 3, 6]` | `2 -> 3` | `null` | `{1, 2}` | OK (`visited={1,2,3}`) |
| `[1, 2, 3, 6]` | `3 -> 6` | `null` | `{1, 2, 3}` | **VALID** |
| `[1, 3, 9, 7]` | `1 -> 3` | `2` | `{1}` (`2` not visited!) | **INVALID** at step 1 |
| `[2, 1, 3, 9]` | `2 -> 1 -> 3 -> 9` | `1->3` needs `2` (`2` in `{2,1}`); `3->9` is `null` | `{2, 1, 3}` | **VALID** |

**Exact pattern counts by length ($3 \times 3$ grid):**
- Length 4: `1,624`, Length 5: `7,152`, Length 6: `26,016`, Length 7: `72,912`, Length 8: `140,704`, Length 9: `140,704`.
- **Total valid patterns (length 4–9):** `389,112` ($\log_2(389{,}112) \approx 18.57\text{ bits}$ of uniform entropy), compared to a 6-digit numeric PIN ($10^6$ combinations $\approx 19.93\text{ bits}$) and a 4-digit PIN ($10^4 \approx 13.29\text{ bits}$).

## 4. Minimal Code / Schema / Execution Pattern

Compilable Java solution with `UnlockPatternGrid`, `PatternValidator`, `PatternCounter` (both full and symmetry-optimized), salted `PBKDF2WithHmacSHA256` authentication wrapper, and a `Main` check verifying the exact `389,112` total:

```java
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.security.spec.InvalidKeySpecException;
import java.util.*;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

class UnlockPatternGrid {
    private final int[][] skip = new int[10][10]; // 0 means no intermediate dot

    public UnlockPatternGrid() {
        int[][] pos = new int[10][2];
        for (int dot = 1; dot <= 9; dot++) {
            pos[dot][0] = (dot - 1) / 3;
            pos[dot][1] = (dot - 1) % 3;
        }
        for (int a = 1; a <= 9; a++) {
            for (int b = 1; b <= 9; b++) {
                if (a == b) continue;
                int sumR = pos[a][0] + pos[b][0];
                int sumC = pos[a][1] + pos[b][1];
                if (sumR % 2 == 0 && sumC % 2 == 0) {
                    int midR = sumR / 2;
                    int midC = sumC / 2;
                    skip[a][b] = midR * 3 + midC + 1;
                }
            }
        }
    }

    public int getSkip(int a, int b) {
        return skip[a][b];
    }
}

class PatternValidator {
    private final UnlockPatternGrid grid;

    public PatternValidator(UnlockPatternGrid grid) {
        this.grid = grid;
    }

    public boolean isValid(List<Integer> pattern) {
        if (pattern == null || pattern.size() < 4 || pattern.size() > 9) {
            return false;
        }
        boolean[] visited = new boolean[10];
        for (int i = 0; i < pattern.size(); i++) {
            int dot = pattern.get(i);
            if (dot < 1 || dot > 9 || visited[dot]) {
                return false;
            }
            if (i > 0) {
                int requiredMid = grid.getSkip(pattern.get(i - 1), dot);
                if (requiredMid != 0 && !visited[requiredMid]) {
                    return false;
                }
            }
            visited[dot] = true;
        }
        return true;
    }
}

class PatternCounter {
    private final UnlockPatternGrid grid;

    public PatternCounter(UnlockPatternGrid grid) {
        this.grid = grid;
    }

    public int countPatterns(int minLen, int maxLen) {
        int total = 0;
        boolean[] visited = new boolean[10];
        for (int targetLen = minLen; targetLen <= maxLen; targetLen++) {
            for (int start = 1; start <= 9; start++) {
                visited[start] = true;
                total += dfs(start, visited, targetLen - 1);
                visited[start] = false;
            }
        }
        return total;
    }

    public int countPatternsOptimized(int minLen, int maxLen) {
        int total = 0;
        boolean[] visited = new boolean[10];
        for (int targetLen = minLen; targetLen <= maxLen; targetLen++) {
            visited[1] = true;
            total += 4 * dfs(1, visited, targetLen - 1); // corners: 1,3,7,9
            visited[1] = false;

            visited[2] = true;
            total += 4 * dfs(2, visited, targetLen - 1); // edges: 2,4,6,8
            visited[2] = false;

            visited[5] = true;
            total += dfs(5, visited, targetLen - 1);     // center: 5
            visited[5] = false;
        }
        return total;
    }

    private int dfs(int current, boolean[] visited, int remaining) {
        if (remaining == 0) {
            return 1;
        }
        int count = 0;
        for (int next = 1; next <= 9; next++) {
            if (visited[next]) continue;
            int requiredMid = grid.getSkip(current, next);
            if (requiredMid != 0 && !visited[requiredMid]) {
                continue;
            }
            visited[next] = true;
            count += dfs(next, visited, remaining - 1);
            visited[next] = false;
        }
        return count;
    }
}

class PatternAuthService {
    private static final int ITERATIONS = 310_000;
    private final PatternValidator validator;
    private byte[] salt;
    private byte[] storedHash;

    public PatternAuthService(PatternValidator validator) {
        this.validator = validator;
    }

    public void register(List<Integer> pattern) {
        if (!validator.isValid(pattern)) {
            throw new IllegalArgumentException("Invalid unlock pattern");
        }
        this.salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        this.storedHash = pbkdf2(pattern.toString().toCharArray(), salt);
    }

    public boolean verify(List<Integer> input) {
        if (!validator.isValid(input) || storedHash == null) {
            return false;
        }
        byte[] candidate = pbkdf2(input.toString().toCharArray(), salt);
        return MessageDigest.isEqual(storedHash, candidate);
    }

    private byte[] pbkdf2(char[] chars, byte[] saltBytes) {
        try {
            PBEKeySpec spec = new PBEKeySpec(chars, saltBytes, ITERATIONS, 256);
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                                   .generateSecret(spec).getEncoded();
        } catch (NoSuchAlgorithmException | InvalidKeySpecException e) {
            throw new IllegalStateException(e);
        }
    }
}

public class Main {
    public static void main(String[] args) {
        UnlockPatternGrid grid = new UnlockPatternGrid();
        PatternValidator validator = new PatternValidator(grid);
        PatternCounter counter = new PatternCounter(grid);

        System.out.println("[1,2,3,6] valid: " + validator.isValid(List.of(1, 2, 3, 6))); // true
        System.out.println("[1,3,9,7] valid: " + validator.isValid(List.of(1, 3, 9, 7))); // false
        System.out.println("[2,1,3,9] valid: " + validator.isValid(List.of(2, 1, 3, 9))); // true
        System.out.println("Total 4..9 patterns: " + counter.countPatternsOptimized(4, 9)); // 389112
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Missing backtrack unmark** | Counts come out way too low | Forgot `visited[next] = false` after DFS return | Always restore `visited` symmetrically on unwind |
| **Midpoint rule fails on $n \times n$** | `1 -> 4` allowed on $4 \times 4$ grid despite crossing `2, 3` | Only checked `(a+b) % 2 == 0` instead of $\gcd(\Delta r, \Delta c) > 1$ | Walk step vector $(\Delta r/g, \Delta c/g)$ for $g = \gcd(|\Delta r|, |\Delta c|)$ |
| **Duplicate dots accepted** | `[1, 2, 1, 3]` passes validator | Checked length and skips without `visited[dot]` check | Reject if `visited[dot]` is already true |
| **Fast unsalted SHA-256 storage** | Offline brute-force cracks all 389k patterns in <10 ms | Fast hash on tiny 18.6-bit search space | Use salted slow KDF (`Argon2id` or `PBKDF2WithHmacSHA256` at 310k+ iterations) |
| **Symmetry double counting** | Reported total is 8x too large when asked for distinct shapes | Rotations and reflections of one shape counted separately | Count one corner, one edge and the center (D4 symmetry) and weight by 4, 4, 1 |
| **Timing side channel on verify** | Subtle comparison timing leaks prefix matches | Using `Arrays.equals` or `String.equals` instead of constant-time | Compare digests with `MessageDigest.isEqual` |

**What breaks first in practice:** security assumptions, not the DFS. A raw `389,112`-pattern space—further skewed because users overwhelmingly start in top-left `1` and draw short straight paths—can be cracked offline in milliseconds unless protected by hardware-backed rate limiting and a slow KDF.

## 6. Interview Angles

**[Easy] How do you detect whether moving from dot A to dot B skips through an intermediate dot C?**
Check whether `(rowA + rowB)` and `(colA + colB)` are both even; if so, their midpoint `((rowA + rowB)/2, (colA + colB)/2)` is an integer grid cell containing dot `C`. Precompute `skip[a][b] = c` once at startup so validation and DFS check `skip[cur][next] == 0 || visited[skip[cur][next]]` in $O(1)$.
**Cross-questions to expect:** Does `1 -> 6` skip anything? What about `1 -> 5 -> 9`?
**Trap:** Assuming `skip` only blocks horizontal/vertical jumps and forgetting the diagonals (`1->9`, `3->7`) or vice-versa.

**[Medium] Why use DFS backtracking instead of BFS to count valid patterns, and how does symmetry speed it up?**
Counting paths of length $k$ requires tracking the exact set of dots already visited along the current path. DFS maintains one `boolean[10]` array in $O(1)$ per step, whereas BFS would allocate a distinct visited-set copy for each of hundreds of thousands of queued prefixes. Because the $3 \times 3$ grid has 8 dihedral symmetries, running DFS from only `1` ($\times 4$ corners), `2` ($\times 4$ edge midpoints), and `5` ($\times 1$ center) cuts starting branches from 9 to 3.
**Cross-questions to expect:** What is the worst-case time complexity? How would `getSkip` generalize to a $4 \times 4$ or $n \times n$ grid?
**Trap:** Claiming midpoint arithmetic alone generalizes to $4 \times 4$, where `1 -> 4` crosses *two* dots (`2` and `3`) whose midpoint is fractional—you need `gcd(|dr|, |dc|) > 1`.

**[Hard] Banking app security review: defend a 4–9 dot pattern vs a 6-digit PIN with real numbers, design lockout/KDF storage, and mitigate smudge attacks.**
A uniform 4–9 dot pattern has `389,112` valid sequences ($\approx 18.57\text{ bits}$), already weaker than a random 6-digit PIN ($1{,}000{,}000 \approx 19.93\text{ bits}$)—and real human bias collapses practical pattern guessing into far fewer tries (published studies of Android pattern lock found strong bias toward starting in a corner, usually top-left). For **online attacks**, enforce strict exponential lockout (5 free tries -> 30s -> 5m -> wipe/re-auth via MFA) keyed per device/account. For **offline database leaks**, a 389k space cannot survive fast hashing; pair a per-user 16-byte random salt with **Argon2id** (e.g., 64 MB memory, 3 iterations, parallelism 1—plus ideally server-side HSM peppering or Android StrongBox/Keystore hardware-bound key derivation) so GPU cracking cannot sweep 389k candidates cheaply. Mitigate **smudge attacks** by hiding the drawn line trace ("invisible pattern"), shuffling/jiggling dot offsets slightly, or requiring biometric/6+ digit PIN fallback for banking.
**Cross-questions to expect:** Why does memory-hard Argon2id beat SHA-256 on GPU rigs? Can any KDF alone protect an 18.6-bit secret if an attacker steals the DB without a hardware element?
**Trap:** Claiming `PBKDF2`/`Argon2` makes a `389,112`-entry space "uncrackable" offline—at 100 ms per guess, 389k guesses still take only ~10.8 hours on a single CPU core without hardware binding or a server-held secret pepper!

## 7. Takeaways & Connections

- Separate **grid geometry** (`UnlockPatternGrid` precomputed skip table) from **path validation** (`PatternValidator`) and **backtracking search** (`PatternCounter`).
- Exploit **$D_4$ symmetry** (`4 * corner + 4 * edge + center`) to cut DFS work 3x; total valid 4–9 dot patterns = `389,112`.
- Security reality: 18.6 bits of pattern entropy requires hardware rate-limiting/KDF+pepper, not naive fast SHA-256.
- Patterns & SOLID: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md).
- Practice next: [Design Minesweeper](25-design-minesweeper.md), [Design Tic-Tac-Toe](../01-core-problems/03-design-tic-tac-toe.md).
- Frameworks: [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md), [OOP Four Pillars](../../01-oop-fundamentals/four-pillars.md).
