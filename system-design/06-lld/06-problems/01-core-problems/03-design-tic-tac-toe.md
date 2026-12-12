---
module: "System Design / Low-Level Design"
topic: "Design Tic-Tac-Toe"
subtopic: "O(1) row/col/diagonal counter win detection, NxN & Connect-K Strategy, Memento move-stack undo, and Minimax AI"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/memento-pattern.md", "../../02-solid-principles/02-open-closed.md"]
difficulty: "easy"
tags: ["06-lld", "lld", "tic-tac-toe", "strategy", "memento", "o1-win-check", "minimax"]
status: "unread"
---

# Design Tic-Tac-Toe

```mermaid
classDiagram
    class Game {
        -board: Board
        -players: list~Player~
        -current_idx: int
        -state: GameState
        -win_checker: WinChecker
        +make_move(player, row, col) GameState
        +undo_move() GameState
    }
    class Board {
        -size: int
        -grid: list
        -row_counts: dict
        -col_counts: dict
        -diag_count: dict
        -anti_diag_count: dict
        -move_stack: list
        +place(mark, row, col) None
        +undo() tuple
        +is_full() bool
    }
    class Player {
        -name: str
        -mark: Mark
    }
    class WinChecker {
        <<interface>>
        +is_winner(board, mark, row, col) bool
    }
    Game "1" *-- "1" Board
    Game "1" *-- "2" Player
    Game --> WinChecker
    WinChecker <|.. NxNLineWinChecker
    WinChecker <|.. ConnectKWinChecker
```

## 1. The Problem & Intuition

The Strategy lesson separates what varies from what stays fixed; here the variable part is win detection, and the naive O(N^2) rescan after every move is what we replace.

Asked at Amazon, Apple, and Airbnb. Design a two-player Tic-Tac-Toe engine on an `N x N` board where players alternate placing `X` and `O` marks, invalid moves are rejected without mutating state, and wins or draws are detected efficiently after every turn.

**Clarifying Q&A and scope:**

- *Board size?* Configurable `N x N` (default `3 x 3`), `K == N` to win, with Connect-K (`K != N`) and undo as clean extensibility points.
- *Players?* Two players (`X` goes first); AI opponent (`MinimaxPlayer`) and undo via move history are clean extensions.
- *Invalid moves?* Out-of-bounds, occupied cell, wrong turn, or move after game end must raise an error without altering state.

**Why naive designs break.** Scanning the entire board—or even scanning the full row, column, and two diagonals—takes O(N) or O(N^2) per move, which hurts when `N` grows large or inside an AI search tree. Returning a boolean `is_over` loses the distinction between `X_WINS`, `O_WINS`, and `DRAW`. Checking `is_full()` *before* checking `is_winner()` turns a winning 9th move into a false `DRAW`.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility |
|---|---|---|
| `Game` | Orchestrator | Owns `Board`, `[player_x, player_o]`, turn index, `GameState`, and `WinChecker` |
| `Board` | Entity | Stores `N x N` grid, `move_count`, `move_stack`, and per-mark line counters |
| `Player` | Value / Entity | Holds `name` and `Mark` (`X` or `O`); optional subclass `MinimaxPlayer` |
| `WinChecker` | Interface | Evaluates whether placing `(mark, row, col)` won the game |
| `GameState` | Enum | `IN_PROGRESS`, `X_WINS`, `O_WINS`, `DRAW` |

### O(1) counter invariant vs Connect-K

For standard `N x N` (`K == N`), a line is won only when all `N` cells belong to one mark—opposing marks can never coexist on a winning line. Maintaining four per-mark counters (`row_counts[mark][r]`, `col_counts[mark][c]`, `diag_count[mark]` when `r == c`, `anti_diag_count[mark]` when `r + c == size - 1`) lets `place()` update at most 4 integers and `NxNLineWinChecker.is_winner()` check 4 integers in **strict O(1) time**.

When `K < N` (Connect-K, e.g., 5-in-a-row on a 15x15 Gomoku board), total counts per line break because alternating marks like `X O X X` reach count 3 without being consecutive. Injecting `ConnectKWinChecker` swaps in an O(K) directional run-length scan around `(row, col)` without modifying `Game` or `Board`.

### GoF patterns applied and rejected

- **Strategy (`WinChecker`):** Decouples `Game` from win rules (`NxNLineWinChecker` vs `ConnectKWinChecker`).
- **Memento / Command stack (`move_stack` on `Board`):** Pushes `(mark, row, col)` on each `place()`, letting `undo()` decrement the exact same counters and clear the cell in O(1).
- **Rejected (`State` class hierarchy):** Unlike a Vending Machine where every action behaves completely differently per state, Tic-Tac-Toe only needs `state == GameState.IN_PROGRESS` guarding `make_move()`. Using a `GameState` enum avoids four nearly empty state classes.

## 3. Worked Numerical / Trace Example

Trace a `3 x 3` game (`size = 3`) where `X` wins across the top row (`(0,0) -> (1,0) -> (0,1) -> (2,2) -> (0,2)`):

| Move | Player & Cell | Updated Counters | `move_count` | Check & `GameState` |
|---|---|---|---|---|
| 1 | `X` at `(0, 0)` | `row[X][0]=1`, `col[X][0]=1`, `diag[X]=1` | `1` | Max `1 < 3` -> `IN_PROGRESS`, next `O` |
| 2 | `O` at `(1, 0)` | `row[O][1]=1`, `col[O][0]=1` | `2` | Max `1 < 3` -> `IN_PROGRESS`, next `X` |
| 3 | `X` at `(0, 1)` | `row[X][0]=2`, `col[X][1]=1` | `3` | Max `2 < 3` -> `IN_PROGRESS`, next `O` |
| 4 | `O` at `(2, 2)` | `row[O][2]=1`, `col[O][2]=1`, `diag[O]=1` | `4` | Max `1 < 3` -> `IN_PROGRESS`, next `X` |
| 5 | `X` at `(0, 2)` | `row[X][0]=3`, `col[X][2]=1`, `anti_diag[X]=1` | `5` | `row[X][0] == 3` -> `X_WINS` (O(1) stop!) |

If `undo_move()` is called right after Move 5, `Board.undo()` pops `(X, 0, 2)`, clears `grid[0][2]`, decrements `row[X][0]` to `2`, `col[X][2]` to `0`, `anti_diag[X]` to `0`, `move_count` to `4`, and `Game` restores `state = IN_PROGRESS` and `current_idx = 0` (`X`'s turn).

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Mark(Enum):
    X = "X"
    O = "O"


class GameState(Enum):
    IN_PROGRESS = "IN_PROGRESS"
    X_WINS = "X_WINS"
    O_WINS = "O_WINS"
    DRAW = "DRAW"


class GameOverError(RuntimeError):
    pass


@dataclass(frozen=True)
class Player:
    name: str
    mark: Mark


class Board:
    def __init__(self, size: int = 3) -> None:
        if size <= 0:
            raise ValueError("Board size must be positive")
        self.size = size
        self.grid: list[list[Optional[Mark]]] = [[None] * size for _ in range(size)]
        self.row_counts: dict[Mark, list[int]] = {m: [0] * size for m in Mark}
        self.col_counts: dict[Mark, list[int]] = {m: [0] * size for m in Mark}
        self.diag_count: dict[Mark, int] = {m: 0 for m in Mark}
        self.anti_diag_count: dict[Mark, int] = {m: 0 for m in Mark}
        self.move_count = 0
        self.move_stack: list[tuple[Mark, int, int]] = []

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.size and 0 <= col < self.size

    def is_cell_empty(self, row: int, col: int) -> bool:
        return self.grid[row][col] is None

    def place(self, mark: Mark, row: int, col: int) -> None:
        if not self.in_bounds(row, col):
            raise IndexError(f"Position ({row}, {col}) out of bounds")
        if not self.is_cell_empty(row, col):
            raise ValueError(f"Cell ({row}, {col}) already occupied")
        self.grid[row][col] = mark
        self.row_counts[mark][row] += 1
        self.col_counts[mark][col] += 1
        if row == col:
            self.diag_count[mark] += 1
        if row + col == self.size - 1:
            self.anti_diag_count[mark] += 1
        self.move_count += 1
        self.move_stack.append((mark, row, col))

    def undo(self) -> tuple[Mark, int, int]:
        if not self.move_stack:
            raise RuntimeError("No moves to undo")
        mark, row, col = self.move_stack.pop()
        self.grid[row][col] = None
        self.row_counts[mark][row] -= 1
        self.col_counts[mark][col] -= 1
        if row == col:
            self.diag_count[mark] -= 1
        if row + col == self.size - 1:
            self.anti_diag_count[mark] -= 1
        self.move_count -= 1
        return mark, row, col

    def is_full(self) -> bool:
        return self.move_count == self.size * self.size


class WinChecker(ABC):
    @abstractmethod
    def is_winner(self, board: Board, mark: Mark, row: int, col: int) -> bool:
        raise NotImplementedError


class NxNLineWinChecker(WinChecker):
    """O(1) win detection for standard N-in-a-row on an NxN board."""

    def is_winner(self, board: Board, mark: Mark, row: int, col: int) -> bool:
        n = board.size
        return (
            board.row_counts[mark][row] == n
            or board.col_counts[mark][col] == n
            or board.diag_count[mark] == n
            or board.anti_diag_count[mark] == n
        )


class ConnectKWinChecker(WinChecker):
    """O(K) consecutive-run check for generalized K-in-a-row games."""

    def __init__(self, k: int) -> None:
        self.k = k

    def is_winner(self, board: Board, mark: Mark, row: int, col: int) -> bool:
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            count = 1
            for sign in (1, -1):
                r, c = row + sign * dr, col + sign * dc
                while board.in_bounds(r, c) and board.grid[r][c] == mark:
                    count += 1
                    r += sign * dr
                    c += sign * dc
            if count >= self.k:
                return True
        return False


class Game:
    def __init__(
        self,
        player_x: Player,
        player_o: Player,
        size: int = 3,
        win_checker: Optional[WinChecker] = None,
    ) -> None:
        if player_x.mark != Mark.X or player_o.mark != Mark.O:
            raise ValueError("Players must hold marks X and O respectively")
        self.board = Board(size)
        self.players = [player_x, player_o]
        self.current_idx = 0
        self.state = GameState.IN_PROGRESS
        self.win_checker = win_checker or NxNLineWinChecker()

    def make_move(self, player: Player, row: int, col: int) -> GameState:
        if self.state != GameState.IN_PROGRESS:
            raise GameOverError("Game is already over")
        if player != self.players[self.current_idx]:
            raise ValueError(f"It is not {player.name}'s turn")

        self.board.place(player.mark, row, col)
        if self.win_checker.is_winner(self.board, player.mark, row, col):
            self.state = GameState.X_WINS if player.mark == Mark.X else GameState.O_WINS
            return self.state
        if self.board.is_full():
            self.state = GameState.DRAW
            return self.state
        self.current_idx = 1 - self.current_idx
        return self.state

    def undo_move(self) -> GameState:
        mark, _, _ = self.board.undo()
        self.state = GameState.IN_PROGRESS
        self.current_idx = 0 if mark == Mark.X else 1
        return self.state


if __name__ == "__main__":
    px, po = Player("Alice", Mark.X), Player("Bob", Mark.O)
    g = Game(px, po, size=3)
    assert g.make_move(px, 0, 0) == GameState.IN_PROGRESS
    assert g.make_move(po, 1, 0) == GameState.IN_PROGRESS
    assert g.make_move(px, 0, 1) == GameState.IN_PROGRESS
    assert g.make_move(po, 2, 2) == GameState.IN_PROGRESS
    assert g.make_move(px, 0, 2) == GameState.X_WINS

    # Undo winning move and continue to a draw or anti-diagonal check
    assert g.undo_move() == GameState.IN_PROGRESS
    assert g.make_move(px, 2, 0) == GameState.IN_PROGRESS

    # Connect-K (3-in-a-row on 5x5)
    gk = Game(px, po, size=5, win_checker=ConnectKWinChecker(k=3))
    gk.make_move(px, 2, 1)
    gk.make_move(po, 0, 0)
    gk.make_move(px, 2, 2)
    gk.make_move(po, 0, 1)
    assert gk.make_move(px, 2, 3) == GameState.X_WINS
```

Minimax with alpha-beta pruning reuses `Board.place()` / `Board.undo()` and the O(1) `WinChecker`, so the search never copies the board:

```python
def minimax(board: Board, checker: WinChecker, to_move: Mark, me: Mark,
            depth: int = 0, alpha: int = -100, beta: int = 100) -> tuple[int, Optional[tuple[int, int]]]:
    """Return (score, best_move) from the point of view of `me`; faster wins score higher."""
    other = Mark.O if to_move == Mark.X else Mark.X
    best_move: Optional[tuple[int, int]] = None
    maximizing = to_move == me
    best = -100 if maximizing else 100
    for r in range(board.size):
        for c in range(board.size):
            if not board.is_cell_empty(r, c):
                continue
            board.place(to_move, r, c)
            if checker.is_winner(board, to_move, r, c):
                score = 10 - depth if maximizing else depth - 10
            elif board.is_full():
                score = 0
            else:
                score, _ = minimax(board, checker, other, me, depth + 1, alpha, beta)
            board.undo()
            if (maximizing and score > best) or (not maximizing and score < best):
                best, best_move = score, (r, c)
            if maximizing:
                alpha = max(alpha, best)
            else:
                beta = min(beta, best)
            if alpha >= beta:
                return best, best_move
    return best, best_move


# X holds (0,0),(0,1); O holds (1,0),(1,1); X to move must take (0,2) to win now.
b = Board(3)
for m, r, c in [(Mark.X, 0, 0), (Mark.O, 1, 0), (Mark.X, 0, 1), (Mark.O, 1, 1)]:
    b.place(m, r, c)
assert minimax(b, NxNLineWinChecker(), Mark.X, Mark.X) == (10, (0, 2))
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| False `DRAW` on winning 9th move | Last cell completes a row, returns `DRAW` | `is_full()` checked before `is_winner()` | Always evaluate `win_checker.is_winner()` *before* `board.is_full()` |
| Anti-diagonal never triggers | `(0,2), (1,1), (2,0)` fails to win | Checked `row == col` only, forgot `row + col == size - 1` | Track `anti_diag_count` using `row + col == size - 1` |
| Connect-K false positives | `X O X X` on 4x4 registers win for `K=3` | Line counters count total marks, not consecutive runs | Swap `WinChecker` strategy to `ConnectKWinChecker` |
| Undo counter desync | Counters stay inflated after reverting a move | Popped grid cell without decrementing line/diagonal counters | Pair `place()` and `undo()` symmetrically on `Board` |
| Out-of-turn / duplicate play | Same player moves twice on network retry | No turn validation or move sequence ID | Validate `player == players[current_idx]` (plus `move_seq` idempotency online) |

**What breaks first in practice:** **win-before-draw ordering** and **anti-diagonal index math** in interviews; in online multiplayer production services, **duplicate retried moves** on flaky mobile networks (fixed via monotonic `move_number` idempotency per match).

## 6. Interview Angles

**[Easy] Explain how O(1) win detection works on an `N x N` board and why `GameState` uses 4 enum values.**
Maintain per-mark arrays for row and column counts plus two diagonal counters (`row == col` and `row + col == N - 1`). After placing `(mark, row, col)`, increment the relevant counters and check if any equals `N` in O(1) time. Use a 4-state enum (`IN_PROGRESS`, `X_WINS`, `O_WINS`, `DRAW`) because a boolean cannot represent draws, and check win before `is_full()`.
**Cross-questions to expect:** What happens if a player clicks an already-occupied cell? How do you support `undo` cleanly?
**Trap:** Scanning the entire `N x N` grid on every move (O(N^2)), or checking `is_full()` before `is_winner()`.

**[Medium] Generalize to Connect-K (`K != N`) and sketch an AI opponent without editing `Game`.**
Because Connect-K allows gaps (`X O X X`), line-sum counters break; inject a `ConnectKWinChecker` implementing `WinChecker` that scans up to `K` contiguous cells along the 4 axes from `(row, col)` in O(K) time. Add a `MinimaxPlayer` using `board.place()` / `board.undo()` with alpha-beta pruning (depth-weighted score `10 - depth` so faster wins rank higher).
**Cross-questions to expect:** What is the complexity of Minimax with vs without alpha-beta pruning? How do you keep `Game` closed to modification?
**Trap:** Reusing `row_counts[mark][row] >= K` for Connect-K, which falsely awards wins for non-adjacent marks.

**[Hard] Turn this into a backend service for 100,000 concurrent online matches with disconnects and retried moves.**
Keep authoritative match state server-side (sharded in Redis or sticky stateful nodes backed by an append-only move log in PostgreSQL/DynamoDB), never trusting client-only validation. Give every move request a `(match_id, move_index)` idempotency key so a client retrying after a dropped WebSocket ACK replays the exact same state transition instead of throwing "not your turn." Handle disconnects via server-authoritative turn timers (forfeit or auto-move on expiry) and state-snapshot sync on reconnect.
**Cross-questions to expect:** Should move validation run only on the client, only on the server, or both? How do you prevent clock-skew disputes on turn timers?
**Trap:** Letting clients submit arbitrary board grids instead of `(move_index, row, col)` intents validated server-side.

## 7. Takeaways & Connections

- **O(1) win detection** tracks running totals along `row`, `col`, `diag`, and `anti_diag` (`row + col == size - 1`) instead of scanning the board.
- **Always check `is_winner()` before `is_full()`** so a winning final cell never becomes a draw.
- **Strategy (`WinChecker`) + move stack (`undo`)** cleanly accommodate `Connect-K` and `Minimax` without rewriting `Game`.

Related: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Memento Pattern](../../03-design-patterns/03-behavioral/memento-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [Design Chess](../02-frequent-problems/07-design-chess.md), [Design Snake and Ladder](../02-frequent-problems/08-design-snake-and-ladder.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
