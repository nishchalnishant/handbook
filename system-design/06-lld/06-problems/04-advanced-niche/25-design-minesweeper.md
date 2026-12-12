---
module: "System Design / Low-Level Design"
topic: "Design Minesweeper"
subtopic: "Iterative BFS flood fill, lazy first-click safety, O(1) win counter, cell state machine, and constraint-based hints"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/01-creational/factory-pattern.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "minesweeper", "flood-fill", "bfs", "java", "state-machine"]
status: "unread"
---

# Design Minesweeper

```mermaid
classDiagram
    class Game {
        -board: Board
        -state: GameState
        -firstMove: boolean
        +reveal(row, col) GameState
        +toggleFlag(row, col) boolean
        +getState() GameState
    }
    class Board {
        -rows: int
        -cols: int
        -numMines: int
        -grid: Cell[][]
        -unrevealedNonMineCount: int
        +reveal(row, col) RevealResult
        +toggleFlag(row, col) boolean
        +isAllRevealed() boolean
        +getHint() Optional~int[]~
    }
    class Cell {
        -mine: boolean
        -adjacentMines: int
        -state: CellState
        +isHidden() boolean
        +isRevealed() boolean
        +isFlagged() boolean
    }
    class MinePlacementStrategy {
        <<interface>>
        +placeMines(grid, numMines, exclude) void
    }
    Game "1" *-- "1" Board
    Board "1" *-- "1..*" Cell
    Board --> MinePlacementStrategy
    MinePlacementStrategy <|.. LazyRandomMinePlacer
```

## 1. The Problem & Intuition

This lesson builds on the [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md) for mine placement and the [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md) for cell and game states. Asked at Amazon, Google, and Meta. Design the core Minesweeper engine for a configurable `rows x cols` board with `numMines` mines, supporting cell reveals, BFS flood-fill expansion of blank regions, cell flagging, guaranteed first-click safety, and O(1) win detection.

**Clarifying Q&A and scope:**

- *Board dimensions?* Configurable `(rows, cols, numMines)` with backend game logic only (no UI rendering, multiplayer, or timers).
- *Flood fill algorithm?* Iterative BFS preferred over recursive DFS (explain call-stack tradeoff).
- *First-click safety?* Guarantee the player never hits a mine on the very first reveal.
- *Flagging?* Players can toggle flags on hidden cells; flagged cells cannot be accidentally revealed until unflagged.

**Why naive designs break.** Using recursive DFS for flood fill throws a `StackOverflowError` on large sparse grids (e.g., a 100x100 board with 1 mine triggers ~10,000 recursive frames). Placing mines upfront without first-click protection lets a player lose on move 1. Scanning every cell on the board after every click to check if all non-mine cells are revealed wastes `O(rows x cols)` per move instead of `O(1)`.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility |
|---|---|---|
| `Game` | Orchestrator | Owns `Board`, tracks `GameState` (`IN_PROGRESS`, `WON`, `LOST`) and `firstMove` lazy setup |
| `Board` | Aggregate | Owns `Cell[][]`, computes adjacent counts, runs iterative BFS flood fill, maintains `unrevealedNonMineCount` |
| `Cell` | Entity | Tracks `mine`, `adjacentMines` (`0..8`), and `CellState` (`HIDDEN`, `REVEALED`, `FLAGGED`) |
| `MinePlacementStrategy` | Strategy Interface | Places `numMines` excluding the first-clicked cell (and optionally its 8 neighbors) |
| `RevealResult` | Enum | `MINE`, `NUMBER`, `BLANK`, `IGNORED` |

### Iterative BFS vs recursive DFS, lazy placement, and O(1) win check

1. **Iterative BFS flood fill:** When revealing a `0`-adjacent-mine cell, push `(row, col)` into an `ArrayDeque` and mark it `REVEALED` **at enqueue time** (not when polled!) so shared diagonal neighbors are never enqueued multiple times. Stop expanding whenever a neighbor is out of bounds, already `REVEALED`, `FLAGGED`, `isMine()`, or has `adjacentMines > 0` (reveal numbered boundary cells without enqueuing their neighbors).
2. **Lazy first-click placement:** Defer placing mines until the first `reveal(row, col)` call, passing `{firstCell}` (or `{firstCell} U neighbors`) to `MinePlacementStrategy`, then compute adjacent mine counts in one `O(rows x cols x 8)` pass. This eliminates mine-relocation re-computation bugs.
3. **O(1) win counter:** Initialize `unrevealedNonMineCount = rows * cols - numMines`, decrementing exactly once each time a non-mine cell transitions from `HIDDEN` to `REVEALED`. Win triggers immediately when `unrevealedNonMineCount == 0`.
4. **Patterns applied and rejected:** `Strategy` (`MinePlacementStrategy`) isolates board-generation rules; `CellState` enum models cell lifecycle cleanly without needing separate polymorphic `State` subclasses for 3 trivial flags.

## 3. Worked Numerical / Trace Example

`3 x 3` board with `1` mine placed at `(0, 0)` after safe first click at `(2, 2)`:

```text
Adjacent counts:
  (0,0)=MINE  (0,1)=1     (0,2)=0
  (1,0)=1     (1,1)=1     (1,2)=0
  (2,0)=0     (2,1)=0     (2,2)=0
```

| Step | Action / BFS Poll | Cell State & Neighbors Enqueued | `unrevealedNonMineCount` | Result |
|---|---|---|---|---|
| Init | Click `(2, 2)` | Lazy placer avoids `(2, 2)` -> mine at `(0, 0)` | `8` | Starts BFS at `(2, 2)` |
| 1 | Poll `(2, 2)` (`adj=0`) | Reveal; enqueue `(1,1)`, `(1,2)`, `(2,1)` | `7` | Numbered `(1,1)` stops later |
| 2 | Poll `(1, 1)` (`adj=1`) | Reveal number `1`; do **not** enqueue neighbors | `6` | Boundary cell |
| 3 | Poll `(1, 2)` (`adj=0`) | Reveal; enqueue `(0,1)`, `(0,2)` | `5` | Continues upward |
| 4 | Poll `(2, 1)` (`adj=0`) | Reveal; enqueue `(1,0)`, `(2,0)` | `4` | Continues leftward |
| 5 | Poll `(0,1)`, `(0,2)`, `(1,0)`, `(2,0)` | `(0,2)` & `(2,0)` have `adj=0`; `(0,1)` & `(1,0)` stop at `adj=1`; `(0,0)` skipped (`mine`) | `0` | **`unrevealedNonMineCount == 0` -> `GameState.WON`** |

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import java.util.Set;

enum CellState { HIDDEN, REVEALED, FLAGGED }
enum GameState { IN_PROGRESS, WON, LOST }
enum RevealResult { MINE, NUMBER, BLANK, IGNORED }

class Cell {
    private boolean mine;
    private int adjacentMines;
    private CellState state = CellState.HIDDEN;

    public boolean isMine() { return mine; }
    public void setMine(boolean mine) { this.mine = mine; }
    public int getAdjacentMines() { return adjacentMines; }
    public void setAdjacentMines(int adjacentMines) { this.adjacentMines = adjacentMines; }
    public CellState getState() { return state; }
    public void setState(CellState state) { this.state = state; }
    public boolean isHidden() { return state == CellState.HIDDEN; }
    public boolean isRevealed() { return state == CellState.REVEALED; }
    public boolean isFlagged() { return state == CellState.FLAGGED; }
}

interface MinePlacementStrategy {
    void placeMines(Cell[][] grid, int rows, int cols, int numMines, Set<Long> excluded);
}

class LazyRandomMinePlacer implements MinePlacementStrategy {
    private final Random random;

    public LazyRandomMinePlacer(Random random) {
        this.random = random;
    }

    @Override
    public void placeMines(Cell[][] grid, int rows, int cols, int numMines, Set<Long> excluded) {
        List<int[]> candidates = new ArrayList<>();
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                long key = (long) r * cols + c;
                if (!excluded.contains(key)) {
                    candidates.add(new int[]{r, c});
                }
            }
        }
        if (candidates.size() < numMines) {
            throw new IllegalArgumentException("Too many mines for excluded safe zone");
        }
        Collections.shuffle(candidates, random);
        for (int i = 0; i < numMines; i++) {
            int[] pos = candidates.get(i);
            grid[pos[0]][pos[1]].setMine(true);
        }
    }
}

class Board {
    private static final int[][] DIRS = {
        {-1, -1}, {-1, 0}, {-1, 1}, {0, -1}, {0, 1}, {1, -1}, {1, 0}, {1, 1}
    };

    private final int rows;
    private final int cols;
    private final int numMines;
    private final Cell[][] grid;
    private final MinePlacementStrategy placer;
    private int unrevealedNonMineCount;

    public Board(int rows, int cols, int numMines, MinePlacementStrategy placer) {
        if (rows <= 0 || cols <= 0 || numMines < 0 || numMines >= rows * cols) {
            throw new IllegalArgumentException("Invalid board configuration");
        }
        this.rows = rows;
        this.cols = cols;
        this.numMines = numMines;
        this.placer = placer;
        this.grid = new Cell[rows][cols];
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                grid[r][c] = new Cell();
            }
        }
        this.unrevealedNonMineCount = rows * cols - numMines;
    }

    public void initializeMines(int safeRow, int safeCol) {
        Set<Long> exclude = new HashSet<>();
        exclude.add((long) safeRow * cols + safeCol);
        placer.placeMines(grid, rows, cols, numMines, exclude);
        computeAdjacentCounts();
    }

    private void computeAdjacentCounts() {
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                if (grid[r][c].isMine()) continue;
                int count = 0;
                for (int[] d : DIRS) {
                    int nr = r + d[0], nc = c + d[1];
                    if (inBounds(nr, nc) && grid[nr][nc].isMine()) count++;
                }
                grid[r][c].setAdjacentMines(count);
            }
        }
    }

    public boolean inBounds(int r, int c) {
        return r >= 0 && r < rows && c >= 0 && c < cols;
    }

    public Cell getCell(int r, int c) {
        if (!inBounds(r, c)) {
            throw new IndexOutOfBoundsException("Out of bounds: (" + r + "," + c + ")");
        }
        return grid[r][c];
    }

    public boolean toggleFlag(int r, int c) {
        Cell cell = getCell(r, c);
        if (cell.isRevealed()) return false;
        cell.setState(cell.isFlagged() ? CellState.HIDDEN : CellState.FLAGGED);
        return true;
    }

    public RevealResult reveal(int row, int col) {
        Cell cell = getCell(row, col);
        if (cell.isRevealed() || cell.isFlagged()) return RevealResult.IGNORED;
        if (cell.isMine()) {
            cell.setState(CellState.REVEALED);
            return RevealResult.MINE;
        }
        if (cell.getAdjacentMines() > 0) {
            markRevealed(cell);
            return RevealResult.NUMBER;
        }
        floodFillBfs(row, col);
        return RevealResult.BLANK;
    }

    private void markRevealed(Cell cell) {
        if (!cell.isRevealed()) {
            cell.setState(CellState.REVEALED);
            unrevealedNonMineCount--;
        }
    }

    private void floodFillBfs(int startRow, int startCol) {
        Deque<int[]> queue = new ArrayDeque<>();
        markRevealed(grid[startRow][startCol]);
        queue.add(new int[]{startRow, startCol});

        while (!queue.isEmpty()) {
            int[] cur = queue.poll();
            for (int[] d : DIRS) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (!inBounds(nr, nc)) continue;
                Cell next = grid[nr][nc];
                if (!next.isHidden() || next.isMine()) continue;
                markRevealed(next);
                if (next.getAdjacentMines() == 0) {
                    queue.add(new int[]{nr, nc});
                }
            }
        }
    }

    public void revealAllMines() {
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                if (grid[r][c].isMine()) grid[r][c].setState(CellState.REVEALED);
            }
        }
    }

    public boolean isAllRevealed() {
        return unrevealedNonMineCount == 0;
    }

    public Optional<int[]> getHint() {
        for (int r = 0; r < rows; r++) {
            for (int c = 0; c < cols; c++) {
                Cell cell = grid[r][c];
                if (!cell.isRevealed() || cell.getAdjacentMines() == 0) continue;
                List<int[]> hidden = new ArrayList<>();
                int flagged = 0;
                for (int[] d : DIRS) {
                    int nr = r + d[0], nc = c + d[1];
                    if (!inBounds(nr, nc)) continue;
                    if (grid[nr][nc].isHidden()) hidden.add(new int[]{nr, nc});
                    else if (grid[nr][nc].isFlagged()) flagged++;
                }
                if (flagged == cell.getAdjacentMines() && !hidden.isEmpty()) {
                    return Optional.of(hidden.get(0));
                }
            }
        }
        return Optional.empty();
    }
}

class MinesweeperGame {
    private final Board board;
    private GameState state = GameState.IN_PROGRESS;
    private boolean firstMove = true;

    public MinesweeperGame(int rows, int cols, int numMines, MinePlacementStrategy placer) {
        this.board = new Board(rows, cols, numMines, placer);
    }

    public synchronized GameState reveal(int row, int col) {
        if (state != GameState.IN_PROGRESS) return state;
        Cell cell = board.getCell(row, col);
        if (cell.isRevealed() || cell.isFlagged()) return state;
        if (firstMove) {
            firstMove = false;
            board.initializeMines(row, col);
        }
        RevealResult res = board.reveal(row, col);
        if (res == RevealResult.MINE) {
            state = GameState.LOST;
            board.revealAllMines();
        } else if (board.isAllRevealed()) {
            state = GameState.WON;
        }
        return state;
    }

    public synchronized boolean toggleFlag(int row, int col) {
        return state == GameState.IN_PROGRESS && board.toggleFlag(row, col);
    }

    public Board getBoard() { return board; }
    public GameState getState() { return state; }
}

public class MinesweeperDemo {
    public static void main(String[] args) {
        // Deterministic mine at (0,0) matching the 3x3 trace
        MinePlacementStrategy fixed = (grid, r, c, n, excl) -> grid[0][0].setMine(true);
        MinesweeperGame game = new MinesweeperGame(3, 3, 1, fixed);

        assert game.reveal(2, 2) == GameState.WON : "Expected flood fill to win 3x3 board";
        assert game.getBoard().getCell(0, 0).isHidden() : "Mine cell must remain hidden on win";

        // First-click safety with random placer even on dense board
        MinesweeperGame dense = new MinesweeperGame(3, 3, 8, new LazyRandomMinePlacer(new Random(42)));
        assert dense.reveal(1, 1) == GameState.WON : "8-mine 3x3 board must win on safe first click";
        System.out.println("MinesweeperDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stack overflow on blank board | `StackOverflowError` on 200x200 grid | Recursive DFS flood fill exceeds JVM thread stack | Use iterative BFS (`ArrayDeque`) |
| Duplicate BFS queue blowup | Queue grows exponentially on open regions | Marking cell `REVEALED` on `poll()` instead of on `add()` | Mark `REVEALED` immediately before pushing onto queue |
| First-click instant loss | Player loses on move 1 | Mines placed before knowing first click | Defer mine placement via `LazyRandomMinePlacer` excluding `(row, col)` |
| Flagged cell triggers win | Game ends with `WON` while mines remain | Win check counts `FLAGGED` cells as cleared | Decrement `unrevealedNonMineCount` solely on transition to `REVEALED` |
| Flood fill clears flagged safe cell | Player's flag gets overwritten silently | BFS checks `!isRevealed()` instead of `isHidden()` | Skip `FLAGGED` cells during BFS (`if (!next.isHidden()) continue`) |

**What breaks first in practice:** **marking visited/revealed too late in BFS** (causing duplicate enqueues in open areas) and **recursive DFS stack overflow** on large custom boards.

## 6. Interview Angles

**[Easy] Explain BFS flood fill termination rules and O(1) win detection.**
When revealing a `0`-count cell, BFS marks it `REVEALED` and enqueues 8-way `HIDDEN` non-mine neighbors. Numbered neighbors (`adjacentMines > 0`) are marked `REVEALED` but do **not** enqueue their own neighbors, acting as the flood boundary. Tracking `unrevealedNonMineCount = totalCells - numMines` and decrementing on each reveal detects wins in `O(1)` time without scanning the board.
**Cross-questions to expect:** Do flagged cells count toward winning? Why mark cells `REVEALED` before pushing to the BFS queue?
**Trap:** Using recursive DFS without mentioning stack depth limits, or forgetting to skip `FLAGGED` cells.

**[Medium] How do you guarantee first-click safety and implement deterministic hints?**
Use lazy mine placement: construct empty cells initially, and on the first `reveal(r, c)`, place `numMines` excluding `(r, c)` (or its 3x3 neighborhood) before computing `adjacentMines`. For hints, scan revealed numbered cells and run constraint propagation: if `flaggedCount == cell.adjacentMines`, every remaining `HIDDEN` neighbor is guaranteed safe to reveal.
**Cross-questions to expect:** Compare lazy placement vs post-click mine relocation. How do you test random mine placement deterministically?
**Trap:** Relocating a single mine after click 1 without recomputing `adjacentMines` for both old and new neighborhoods.

**[Hard] Ship this as a 50-player co-op multiplayer service that resists client cheating.**
Hold the authoritative `Board` server-side behind a single serialized event loop (or `synchronized` per match room) so concurrent `reveal` / `flag` commands apply in strict arrival order and emit board deltas (`CellRevealedDelta`) over WebSockets; clients never hold mine coordinates, eliminating packet inspection cheating. Timing leaks are a minor concern here, since a reveal reply already tells the client whether the cell was a mine; the real cheat vectors are leaked mine coordinates and automated solvers, so rate-limit commands per player and validate every move server-side.
**Cross-questions to expect:** How do two players revealing overlapping blank regions resolve conflicts? Why avoid optimistic client-side mine prediction?
**Trap:** Sending the full `Cell[][]` with `isMine` flags to the browser and hiding them only in UI rendering.

## 7. Takeaways & Connections

- **Iterative BFS (`ArrayDeque`) + mark-on-enqueue** prevents both `StackOverflowError` and duplicate-node queue explosions.
- **Lazy first-click mine placement** guarantees safety on move 1 cleanly without stale neighbor-count cleanup.
- **O(1) `unrevealedNonMineCount`** replaces repeated `O(rows x cols)` board sweeps.
- Run the demo with `java -ea`, otherwise the `assert` lines are skipped silently. There is no HLD counterpart lesson for this problem.

Related: [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Design Snake and Ladder](../02-frequent-problems/08-design-snake-and-ladder.md), [Design Unlock Pattern](33-design-unlock-pattern.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
