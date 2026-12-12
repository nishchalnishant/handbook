---
module: "System Design / Low-Level Design"
topic: "Design Tetris"
subtopic: "Precomputed 4-rotation offset tables, non-mutating collision detection, SRS wall kicks, 7-bag queue, line clearing, and gravity scoring"
prerequisites: ["../../03-design-patterns/01-creational/factory-pattern.md", "../../03-design-patterns/03-behavioral/command-pattern.md", "../../03-design-patterns/03-behavioral/state-pattern.md"]
difficulty: "advanced"
tags: ["06-lld", "lld", "tetris", "game", "factory", "command", "java", "srs"]
status: "unread"
---

# Design Tetris

```mermaid
classDiagram
    class TetrisGame {
        -board: Board
        -queue: SevenBagQueue
        -scoreTracker: ScoreTracker
        -state: TetrisState
        -currentPiece: Tetromino
        +start() void
        +tick() void
        +move(dx) void
        +rotateCw(useSrs) void
        +hardDrop() void
    }
    class Board {
        -rows: int
        -cols: int
        -grid: String[][]
        +isValidPosition(piece, dx, dy) boolean
        +isValidCells(cells) boolean
        +lockPiece(piece) void
        +clearLines() int
    }
    class Tetromino {
        -pieceType: PieceType
        -rotations: int[][][]
        -rotationIndex: int
        -x: int
        -y: int
        +cells() List
        +cellsAt(rot, dx, dy) List
        +nextCwIndex() int
        +nextCcwIndex() int
    }
    class SevenBagQueue {
        -factory: TetrominoFactory
        -bag: List
        -queue: Deque
        +next() Tetromino
        +preview() List
    }
    class ScoreTracker {
        -score: int
        -linesCleared: int
        -level: int
        +addLines(lines) int
    }
    TetrisGame *-- Board
    TetrisGame *-- SevenBagQueue
    TetrisGame *-- ScoreTracker
    TetrisGame o-- Tetromino
    SevenBagQueue --> TetrominoFactory
    TetrominoFactory ..> Tetromino : creates
```

## 1. The Problem & Intuition

This lesson builds on the [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md) for piece creation and the [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md) for the game lifecycle. Asked at Amazon and Intuit. Design a Tetris engine supporting all 7 standard tetrominoes (`I, O, T, S, Z, L, J`), 90-degree rotation (plus Super Rotation System wall kicks), non-mutating collision checks, hard/soft drops, line clearing, level-scaled gravity intervals, and a fair next-piece preview queue.

**Clarifying Q&A and scope:**

- *Pieces & rotation?* All 7 standard pieces; start with clean 90-degree rotation around `(x, y)` and show SRS wall-kick offsets as the extension.
- *Scoring & gravity?* Standard multipliers (`1/2/3/4 -> 100/300/500/800 x level`), `+1`/`+2` per row for soft/hard drop, level up every 10 lines speeding up `dropInterval()`.
- *Preview & controls?* 7-bag randomizer preview queue (`previewSize = 3`), hard drop, soft drop, left/right move, rotate CW/CCW, and spawn-blocked game-over check.

**Why naive designs break.** Moving or rotating a piece in place *before* checking bounds/collisions risks leaving the piece wedged in a wall if an error occurs mid-revert. Computing 90-degree rotations at runtime with floating-point `sin`/`cos` matrices drifts off integer grid coordinates. Using a pure `random.nextInt(7)` lets unlucky players suffer 20-piece droughts without an `I`-piece, whereas a 7-bag guarantees every piece appears at least once per 7 draws. And doing `(rotationIndex - 1) % 4` in Java yields `-1` instead of `3`!

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility |
|---|---|---|
| `Game` | Orchestrator | Owns `Board`, `SevenBagQueue`, `ScoreTracker`, `GameState`, and active `Tetromino` |
| `Board` | Grid Aggregate | Stores `20 x 10` locked cells, runs hypothetical `isValidPosition(piece, dx, dy)`, locks pieces, clears full lines |
| `Tetromino` | Entity | Tracks `PieceType`, 4 precomputed `(row, col)` offset tables, `rotationIndex`, and `(x, y)` anchor |
| `TetrominoFactory` & `SevenBagQueue` | Factory & Fair Queue | Instantiates pieces and shuffles 7-piece bags so no type starves longer than 12 pieces |
| `ScoreTracker` | Domain Service | Computes `100/300/500/800 * level`, drop bonuses, and gravity tick speed `max(0.05, 1.0 - (level - 1) * 0.1)` |

### Non-mutating collision check, rotation math, and line compaction

1. **Hypothetical `isValidPosition(piece, dx, dy)`:** Evaluates `y + offsetRow + dy` and `x + offsetCol + dx` against `[0, rows) x [0, cols)` and `grid[r][c] == null` **without mutating `(x, y)`**. For rotation, test `newRot` plus SRS wall-kick `(dx, dy)` offsets first before committing.
2. **Precomputed 4-state lookup tables vs matrix math:** Only 7 pieces x 4 states exist, so O(1) offset arrays avoid floating-point rounding bugs and make CCW rotation `(rotationIndex + 3) % 4` branch-free and non-negative in Java.
3. **Line compaction (`clearLines`):** Collect full rows in one pass (`O(rows x cols)`), copy surviving rows downward into `newGrid` starting at row `fullCount`, and fill the top `fullCount` rows with empty arrays—handling multiple non-adjacent cleared rows cleanly in a single sweep.
4. **Patterns:** `Factory` (`TetrominoFactory`), a lightweight `State` guard (`IDLE / RUNNING / GAME_OVER` checked at the top of every input method), and the `useSrs` flag as the seam where a rotation `Strategy` would plug in. Wrapping `move`, `rotateCw`, and `hardDrop` as `Command` objects is the extension that enables replays and the lockstep design in the Hard question; the code below calls the methods directly to stay compact.

## 3. Worked Numerical / Trace Example

Trace an `I`-piece on a `20 x 10` board with bottom row `19` already filled except column `7`:

| Step | Action | Anchor `(x, y)` & `rot` | Cells / Board Impact | Score & State |
|---|---|---|---|---|
| 1 | `game.start()` | `(3, 0)`, `rot=0` | Horizontal `I`: `(0,3)..(0,6)` valid | `RUNNING`, `score=0` |
| 2 | `move(1)` x 2 | `(5, 0)`, `rot=0` | Cells shift to `(0,5)..(0,8)` | `score=0` |
| 3 | `rotateCw()` | `(5, 0)`, `rot=1` | Vertical `I` offsets `col+2`: `(0,7)..(3,7)` valid | `score=0` |
| 4 | `hardDrop()` | `(5, 16)`, `rot=1` | Drops `16` rows until `(20,7)` blocked; locks `(16,7)..(19,7)` | `+32` drop bonus |
| 5 | `clearLines()` | — | Row `19` now full (`10/10`) -> cleared; rows `0..18` shift down `1` | `+100` (`lines=1`, `level=1`) |
| 6 | `spawnPiece()` | `(3, 0)`, `rot=0` | Pops next piece from `SevenBagQueue`; `isValidPosition` true | `RUNNING` |

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Deque;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

enum TetrisState { IDLE, RUNNING, GAME_OVER }
enum PieceType { I, O, T, S, Z, L, J }

class Shapes {
    static final Map<PieceType, int[][][]> SHAPES = new EnumMap<>(PieceType.class);
    static final Map<PieceType, String> COLORS = new EnumMap<>(PieceType.class);

    static {
        SHAPES.put(PieceType.I, new int[][][]{
            {{0, 0}, {0, 1}, {0, 2}, {0, 3}},
            {{0, 2}, {1, 2}, {2, 2}, {3, 2}},
            {{2, 0}, {2, 1}, {2, 2}, {2, 3}},
            {{0, 1}, {1, 1}, {2, 1}, {3, 1}}
        });
        SHAPES.put(PieceType.O, new int[][][]{
            {{0, 0}, {0, 1}, {1, 0}, {1, 1}},
            {{0, 0}, {0, 1}, {1, 0}, {1, 1}},
            {{0, 0}, {0, 1}, {1, 0}, {1, 1}},
            {{0, 0}, {0, 1}, {1, 0}, {1, 1}}
        });
        SHAPES.put(PieceType.T, new int[][][]{
            {{0, 1}, {1, 0}, {1, 1}, {1, 2}},
            {{0, 1}, {1, 1}, {1, 2}, {2, 1}},
            {{1, 0}, {1, 1}, {1, 2}, {2, 1}},
            {{0, 1}, {1, 0}, {1, 1}, {2, 1}}
        });
        SHAPES.put(PieceType.S, new int[][][]{
            {{0, 1}, {0, 2}, {1, 0}, {1, 1}},
            {{0, 1}, {1, 1}, {1, 2}, {2, 2}},
            {{1, 1}, {1, 2}, {2, 0}, {2, 1}},
            {{0, 0}, {1, 0}, {1, 1}, {2, 1}}
        });
        SHAPES.put(PieceType.Z, new int[][][]{
            {{0, 0}, {0, 1}, {1, 1}, {1, 2}},
            {{0, 2}, {1, 1}, {1, 2}, {2, 1}},
            {{1, 0}, {1, 1}, {2, 1}, {2, 2}},
            {{0, 1}, {1, 0}, {1, 1}, {2, 0}}
        });
        SHAPES.put(PieceType.L, new int[][][]{
            {{0, 2}, {1, 0}, {1, 1}, {1, 2}},
            {{0, 1}, {1, 1}, {2, 1}, {2, 2}},
            {{1, 0}, {1, 1}, {1, 2}, {2, 0}},
            {{0, 0}, {0, 1}, {1, 1}, {2, 1}}
        });
        SHAPES.put(PieceType.J, new int[][][]{
            {{0, 0}, {1, 0}, {1, 1}, {1, 2}},
            {{0, 1}, {0, 2}, {1, 1}, {2, 1}},
            {{1, 0}, {1, 1}, {1, 2}, {2, 2}},
            {{0, 1}, {1, 1}, {2, 0}, {2, 1}}
        });
        COLORS.put(PieceType.I, "cyan");
        COLORS.put(PieceType.O, "yellow");
        COLORS.put(PieceType.T, "purple");
        COLORS.put(PieceType.S, "green");
        COLORS.put(PieceType.Z, "red");
        COLORS.put(PieceType.L, "orange");
        COLORS.put(PieceType.J, "blue");
    }
}

class SrsKicks {
    static final Map<List<Integer>, int[][]> JLSTZ_KICKS = new HashMap<>();
    static {
        JLSTZ_KICKS.put(List.of(0, 1), new int[][]{{0, 0}, {-1, 0}, {-1, 1}, {0, -2}, {-1, -2}});
        JLSTZ_KICKS.put(List.of(1, 0), new int[][]{{0, 0}, {1, 0}, {1, -1}, {0, 2}, {1, 2}});
        JLSTZ_KICKS.put(List.of(1, 2), new int[][]{{0, 0}, {1, 0}, {1, -1}, {0, 2}, {1, 2}});
        JLSTZ_KICKS.put(List.of(2, 1), new int[][]{{0, 0}, {-1, 0}, {-1, 1}, {0, -2}, {-1, -2}});
        JLSTZ_KICKS.put(List.of(2, 3), new int[][]{{0, 0}, {1, 0}, {1, 1}, {0, -2}, {1, -2}});
        JLSTZ_KICKS.put(List.of(3, 2), new int[][]{{0, 0}, {-1, 0}, {-1, -1}, {0, 2}, {-1, 2}});
        JLSTZ_KICKS.put(List.of(3, 0), new int[][]{{0, 0}, {-1, 0}, {-1, -1}, {0, 2}, {-1, 2}});
        JLSTZ_KICKS.put(List.of(0, 3), new int[][]{{0, 0}, {1, 0}, {1, 1}, {0, -2}, {1, -2}});
    }
}

class Tetromino {
    private final PieceType pieceType;
    private final int[][][] rotations;
    private int rotationIndex = 0;
    private int x = 3;
    private int y = 0;

    public Tetromino(PieceType pieceType) {
        this.pieceType = pieceType;
        this.rotations = Shapes.SHAPES.get(pieceType);
    }

    public List<int[]> cellsAt(int rotIdx, int dx, int dy) {
        int[][] shape = rotations[rotIdx];
        List<int[]> res = new ArrayList<>(4);
        for (int[] off : shape) {
            res.add(new int[]{y + off[0] + dy, x + off[1] + dx});
        }
        return res;
    }

    public List<int[]> cells() { return cellsAt(rotationIndex, 0, 0); }
    public int nextCwIndex() { return (rotationIndex + 1) % 4; }
    public int nextCcwIndex() { return (rotationIndex + 3) % 4; } // non-negative in Java
    public void setRotationIndex(int idx) { this.rotationIndex = idx; }
    public void move(int dx, int dy) { x += dx; y += dy; }
    public PieceType getPieceType() { return pieceType; }
    public int getRotationIndex() { return rotationIndex; }
    public int getX() { return x; }
    public int getY() { return y; }
}

class TetrominoFactory {
    public Tetromino create(PieceType type) { return new Tetromino(type); }
}

class SevenBagQueue {
    private final TetrominoFactory factory;
    private final int previewSize;
    private final List<PieceType> bag = new ArrayList<>();
    private final Deque<Tetromino> queue = new ArrayDeque<>();
    private final Random random;

    public SevenBagQueue(TetrominoFactory factory, int previewSize, Random random) {
        this.factory = factory;
        this.previewSize = previewSize;
        this.random = random;
        refill();
    }

    private void refill() {
        while (queue.size() < previewSize + 1) {
            if (bag.isEmpty()) {
                bag.addAll(Arrays.asList(PieceType.values()));
                Collections.shuffle(bag, random);
            }
            queue.addLast(factory.create(bag.remove(bag.size() - 1)));
        }
    }

    public Tetromino next() {
        Tetromino t = queue.removeFirst();
        refill();
        return t;
    }

    public List<Tetromino> preview() {
        List<Tetromino> list = new ArrayList<>(queue);
        return list.subList(0, Math.min(previewSize, list.size()));
    }
}

class Board {
    private final int rows;
    private final int cols;
    private String[][] grid;

    public Board(int rows, int cols) {
        this.rows = rows;
        this.cols = cols;
        this.grid = new String[rows][cols];
    }

    public boolean isValidCells(List<int[]> cells) {
        for (int[] c : cells) {
            int r = c[0], col = c[1];
            if (r < 0 || r >= rows || col < 0 || col >= cols || grid[r][col] != null) {
                return false;
            }
        }
        return true;
    }

    public boolean isValidPosition(Tetromino piece, int dx, int dy) {
        return isValidCells(piece.cellsAt(piece.getRotationIndex(), dx, dy));
    }

    public void lockPiece(Tetromino piece) {
        String color = Shapes.COLORS.get(piece.getPieceType());
        for (int[] c : piece.cells()) {
            grid[c[0]][c[1]] = color;
        }
    }

    public void fillCellForTest(int r, int c, String color) { grid[r][c] = color; }
    public String getCell(int r, int c) { return grid[r][c]; }

    public int clearLines() {
        Set<Integer> fullRows = new HashSet<>();
        for (int r = 0; r < rows; r++) {
            boolean full = true;
            for (int c = 0; c < cols; c++) {
                if (grid[r][c] == null) { full = false; break; }
            }
            if (full) fullRows.add(r);
        }
        if (fullRows.isEmpty()) return 0;

        String[][] next = new String[rows][cols];
        int writeRow = fullRows.size();
        for (int r = 0; r < rows; r++) {
            if (!fullRows.contains(r)) next[writeRow++] = grid[r];
        }
        for (int r = 0; r < fullRows.size(); r++) {
            next[r] = new String[cols];
        }
        grid = next;
        return fullRows.size();
    }
}

class ScoreTracker {
    private static final Map<Integer, Integer> POINTS = Map.of(1, 100, 2, 300, 3, 500, 4, 800);
    private int score = 0;
    private int linesCleared = 0;
    private int level = 1;

    public int addLines(int lines) {
        if (lines == 0) return 0;
        int pts = POINTS.getOrDefault(lines, 0) * level;
        score += pts;
        linesCleared += lines;
        level = linesCleared / 10 + 1;
        return pts;
    }

    public void addScore(int delta) { score += delta; }
    public double dropIntervalSeconds() { return Math.max(0.05, 1.0 - (level - 1) * 0.1); }
    public int getScore() { return score; }
    public int getLinesCleared() { return linesCleared; }
    public int getLevel() { return level; }
}

class TetrisGame {
    private final Board board = new Board(20, 10);
    private final SevenBagQueue queue;
    private final ScoreTracker scoreTracker = new ScoreTracker();
    private TetrisState state = TetrisState.IDLE;
    private Tetromino currentPiece;

    public TetrisGame(Random rng) {
        this.queue = new SevenBagQueue(new TetrominoFactory(), 3, rng);
    }

    public void start() {
        state = TetrisState.RUNNING;
        spawnPiece();
    }

    public void spawnPieceForTest(Tetromino piece) {
        state = TetrisState.RUNNING;
        if (!board.isValidPosition(piece, 0, 0)) {
            state = TetrisState.GAME_OVER;
            return;
        }
        this.currentPiece = piece;
    }

    public boolean spawnPiece() {
        Tetromino next = queue.next();
        if (!board.isValidPosition(next, 0, 0)) {
            state = TetrisState.GAME_OVER;
            currentPiece = null;
            return false;
        }
        currentPiece = next;
        return true;
    }

    public void move(int dx) {
        if (state == TetrisState.RUNNING && currentPiece != null && board.isValidPosition(currentPiece, dx, 0)) {
            currentPiece.move(dx, 0);
        }
    }

    public void rotateCw(boolean useSrs) {
        if (state != TetrisState.RUNNING || currentPiece == null) return;
        int oldRot = currentPiece.getRotationIndex();
        int newRot = currentPiece.nextCwIndex();
        int[][] kicks = (useSrs && currentPiece.getPieceType() != PieceType.I && currentPiece.getPieceType() != PieceType.O)
            ? SrsKicks.JLSTZ_KICKS.getOrDefault(List.of(oldRot, newRot), new int[][]{{0, 0}})
            : new int[][]{{0, 0}};
        for (int[] k : kicks) {
            if (board.isValidCells(currentPiece.cellsAt(newRot, k[0], k[1]))) {
                currentPiece.setRotationIndex(newRot);
                currentPiece.move(k[0], k[1]);
                return;
            }
        }
    }

    public void tick() {
        if (state != TetrisState.RUNNING || currentPiece == null) return;
        if (board.isValidPosition(currentPiece, 0, 1)) {
            currentPiece.move(0, 1);
        } else {
            lockAndSpawn();
        }
    }

    public void hardDrop() {
        if (state != TetrisState.RUNNING || currentPiece == null) return;
        int dropped = 0;
        while (board.isValidPosition(currentPiece, 0, 1)) {
            currentPiece.move(0, 1);
            dropped++;
        }
        scoreTracker.addScore(dropped * 2);
        lockAndSpawn();
    }

    private void lockAndSpawn() {
        board.lockPiece(currentPiece);
        int cleared = board.clearLines();
        scoreTracker.addLines(cleared);
        spawnPiece();
    }

    public Board getBoard() { return board; }
    public ScoreTracker getScoreTracker() { return scoreTracker; }
    public TetrisState getState() { return state; }
    public Tetromino getCurrentPiece() { return currentPiece; }
}

public class TetrisDemo {
    public static void main(String[] args) {
        TetrisGame game = new TetrisGame(new Random(7));
        // Pre-fill row 19 except column 7 so vertical I-piece clears it
        for (int c = 0; c < 10; c++) {
            if (c != 7) game.getBoard().fillCellForTest(19, c, "gray");
        }
        game.spawnPieceForTest(new Tetromino(PieceType.I));
        game.move(1);
        game.move(1);
        game.rotateCw(false);
        game.hardDrop();

        assert game.getScoreTracker().getLinesCleared() == 1;
        assert game.getScoreTracker().getScore() == 132 : "Expected 16*2 + 100 = 132";
        assert game.getBoard().getCell(19, 7) != null && game.getBoard().getCell(19, 0) == null;

        // 7-bag guarantees all 7 distinct types in first 7 draws
        SevenBagQueue bag = new SevenBagQueue(new TetrominoFactory(), 3, new Random(1));
        Set<PieceType> seen = new HashSet<>();
        for (int i = 0; i < 7; i++) seen.add(bag.next().getPieceType());
        assert seen.size() == 7;
        System.out.println("TetrisDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Dirty state after failed rotation | Piece stays rotated inside wall after exception | Mutated `rotationIndex` before testing collision | Test `cellsAt(newRot, dx, dy)` hypothetically before mutating |
| Java negative modulo crash | `ArrayIndexOutOfBoundsException: -1` on CCW rotate | `(rotationIndex - 1) % 4` returns `-1` in Java | Use `(rotationIndex + 3) % 4` |
| Floating-point rotation drift | Cells drift 1 column off after repeated rotations | Applying runtime trig matrix `(cos 90, sin 90)` | Store exact precomputed 4-state integer offset tables |
| 25-piece I-piece drought | Unfair RNG ruins game | Independent `nextInt(7)` per spawn | Use a shuffled `SevenBagQueue` |
| SRS kicks go the wrong way | Wall kick pushes the piece down instead of up | Published SRS tables use y-up; this grid is y-down | Negate `dy` when applying the table to `(row, col)` coordinates, and add the separate `I`-piece table |
| Input after game over | `hardDrop` or `move` runs on a dead board | Missing state guard | Every input method returns early unless `state == RUNNING` (already done above) |
| Skipped line clears | Clearing two lines leaves one full row behind | Mutating/shifting `grid` mid-loop while scanning top-down | Collect all `fullRows` first, then compact into `newGrid` |

**What breaks first in practice:** **mutate-before-validate rotation bugs** (wedging pieces into walls) and **naive `nextInt(7)` RNG droughts**.

## 6. Interview Angles

**[Easy] How are tetrominoes represented cleanly, and why avoid runtime 2D rotation matrices?**
Store each piece's 4 rotation orientations as precomputed `(rowOffset, colOffset)` arrays relative to an anchor `(x, y)`. Lookup is O(1) with zero floating-point drift, and CCW rotation uses `(rotationIndex + 3) % 4` so Java never produces `-1`.
**Cross-questions to expect:** How do you render a ghost piece shadow? How do you detect Game Over?
**Trap:** Mutating piece `(x, y)` or `rotationIndex` *before* verifying `isValidCells()`.

**[Medium] Explain Super Rotation System (SRS) wall kicks, 7-bag fairness, and non-adjacent line compaction.**
Basic rotation reverts immediately on collision; SRS tries an ordered list of `(dx, dy)` kick offsets for `(oldRot, newRot)` (e.g., shifting a wall-hugged `T`-piece 1 column inward) and commits the first valid position. A `SevenBagQueue` shuffles all 7 piece types into a bag before dealing, bounding max drought to 12 pieces. When compacting cleared rows, collect all full row indices first and copy surviving rows downward in one `O(rows x cols)` pass.
**Cross-questions to expect:** Why does `ScoreTracker` award 100/300/500/800 non-linearly? How would you animate a 8-frame line-clear flash without blocking inputs?
**Trap:** Checking `isValidPosition` only at `(0, 0)` when claiming SRS support, or shifting rows inside the detection loop.

**[Hard] Design a competitive multiplayer ranked Tetris mode with deterministic lockstep and anti-cheat within a 16 ms frame budget.**
Share a cryptographically seeded PRNG (`matchSeed`) so both clients derive identical `SevenBagQueue` sequences locally with zero server round-trip per spawn, keeping 60 FPS (`16 ms`) rendering completely smooth. Clients stream compact input-frame logs `(tick, action)` to the server; the server runs the lightweight deterministic `Board` + `ScoreTracker` simulation in parallel to validate line clears, garbage attacks, and timing rates (rejecting impossible input speeds or tampered board states) and broadcasts signed opponent board snapshots/garbage events.
**Cross-questions to expect:** How do you detect desync between client and server? What happens on packet loss in lockstep vs server-reconciled input streams?
**Trap:** Letting clients send raw `linesCleared` or `score` claims to the server without replaying their input log.

## 7. Takeaways & Connections

- **Non-mutating `cellsAt(rot, dx, dy)`** lets collision checks and SRS wall kicks test hypothetical moves safely.
- **Precomputed 4-state offset tables + `(idx + 3) % 4`** eliminate matrix rounding errors and Java negative modulo bugs.
- **7-bag randomization + single-pass row compaction** give fair piece distribution and bug-free multi-line clears.
- Run the demo with `java -ea`, otherwise the `assert` lines are skipped silently.

Related: [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Design Minesweeper](25-design-minesweeper.md), [Design Chess](../02-frequent-problems/07-design-chess.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
