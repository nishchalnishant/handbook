---
module: "System Design / Low-Level Design"
topic: "Design Chess"
subtopic: "Piece polymorphism, attack-squares vs legal-moves recursion boundary, sparse Board cloning, and checkmate/stalemate detection"
prerequisites: ["../../03-design-patterns/01-creational/factory-pattern.md", "../../02-solid-principles/02-open-closed.md", "../../02-solid-principles/03-liskov-substitution.md"]
difficulty: "hard"
tags: ["lld", "chess", "polymorphism", "state-machine", "abstract-class", "check-detection"]
status: "unread"
---

# Design Chess

```mermaid
classDiagram
    class Game {
        -Board board
        -Color currentColor
        -GameState state
        +makeMove(Position from, Position to) bool
        +isCheckmate(Color color) bool
        +isStalemate(Color color) bool
    }
    class Board {
        -Map~Position, Piece~ grid
        +getPiece(Position p) Piece
        +movePiece(Position from, Position to)
        +isInCheck(Color color) bool
        +clone() Board
    }
    class Piece {
        <<abstract>>
        #Color color
        #Position position
        +getAttackSquares(Board b)* List~Position~
        +getPseudoLegalMoves(Board b)* List~Position~
    }
    class King
    class Queen
    class Rook
    class Bishop
    class Knight
    class Pawn
    Game *-- Board : "owns"
    Board o-- Piece : "sparse 32-piece map"
    Piece <|-- King
    Piece <|-- Queen
    Piece <|-- Rook
    Piece <|-- Bishop
    Piece <|-- Knight
    Piece <|-- Pawn
```

## 1. The Problem & Intuition

Open/Closed and Liskov say each piece type should own its movement rules behind one interface, and chess is the problem that stress-tests that advice, because the rule "never leave your own king attacked" couples every piece to every other.

**Prompt:** Design a two-player backend Chess engine supporting all six piece types, legal move validation (rejecting moves that expose one's own king), check, checkmate, and stalemate.

**Clarifying dialogue:**

- *Full standard piece rules, check, checkmate, stalemate?* Yes.
- *Special moves (castling, en passant, pawn promotion, threefold repetition)?* Start with standard moves; treat castling, en passant, repetition, and AI opponent as extension points.
- *Backend only or UI / persistence?* Pure backend engine—no UI or database persistence needed.

**Scope:** **In scope:** turn alternation (`WHITE` first), piece-specific geometric movement and blocking, self-check filtering, checkmate vs stalemate detection. **Out of scope:** UI rendering, network multiplayer, persistence (mention castling/en passant/AI/3-fold repetition in deep dives).

**Why the naive design breaks.** Storing a `type` enum inside one concrete `Piece` class forces a giant `switch` statement on every move check, violating Open/Closed. Even worse, calling `getValidMoves()` inside `isInCheck()` causes **infinite mutual recursion**: validating whether White's King can step onto `e2` asks if Black's King attacks `e2`, which calls Black King's `getValidMoves()`, which asks if White's King attacks `e2`—stack overflow.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Game` | Owns turn state (`current_color`), `GameState` (`IN_PROGRESS`, `WHITE_WINS`, `BLACK_WINS`, `DRAW`), and `make_move` validation |
| `Board` | Sparse `dict[Position, Piece]` (max 32 entries); handles placement, movement, cloning, and `is_in_check(color)` |
| `Piece` (abstract) | Holds `color`, `position`, `has_moved`; separates `get_attack_squares(board)` from `get_pseudo_legal_moves(board)` |
| `King` / `Queen` / `Rook` / `Bishop` / `Knight` / `Pawn` | Implement pure movement geometry & ray blocking without mutating `Game` |
| `Position` | Immutable `(row, col)` value object with `0 <= row, col < 8` bounds checking |
| `Player` | Data holder (`name`, `color`) |

### Breaking the check-detection recursion cycle

Separate movement into two explicit layers so `is_in_check` never recurses:

1. **`get_attack_squares(board)`**: pure geometry + blocking (what squares a piece *threatens*, including Pawn diagonal attacks even when empty and King's 1-square ring—never checking whether the target puts the attacker in check).
2. **`get_pseudo_legal_moves(board)`**: candidate moves (equals `get_attack_squares` for sliding/leaping pieces, differs for `Pawn` which moves straight forward but attacks diagonally).
3. **Legality filter (`Game.make_move` / `has_legal_moves`)**: simulate each candidate move on a cloned board and keep only moves where `!cloned_board.is_in_check(own_color)`.

### Patterns applied and rejected

- **Template Method / Polymorphism (`Piece` + `SlidingPiece` helper):** Sliding pieces (`Rook`, `Bishop`, `Queen`) share directional ray traversal while supplying their own direction vectors.
- **Factory (setup helper):** `Board.standard_setup()` builds the initial 32-piece placement cleanly without exposing constructor wiring.
- **Memento (optional extension):** Recording `Board` snapshots / move deltas supports undo and threefold-repetition hashing.
- **Strategy per move rule (rejected):** Six piece types are fixed by chess rules and bind tightly to `Piece` identity; subclass polymorphism is cleaner than injecting strategy objects into generic pieces.

## 3. Worked Numerical / Trace Example

Trace: White Rook at `(7, 0)`, White King at `(7, 4)`, White Queen at `(6, 4)`, Black King at `(0, 4)`. White moves Queen `(6, 4) -> (1, 4)`:

| Step | Method | Check / State | Result |
|---|---|---|---|
| 1 | `Game.make_move((6,4), (1,4))` | `state == IN_PROGRESS`, piece is White `Queen` | Proceeds |
| 2 | `Queen.get_pseudo_legal_moves` | Ray north `(6,4)->(5,4)->...->(1,4)` unobstructed | `(1,4)` is valid |
| 3 | Simulate on `board.clone()` | Move Queen to `(1,4)`, run `test.is_in_check(WHITE)` | `False` (safe) |
| 4 | Apply on real `board` | Queen moves `(6,4)->(1,4)` | `board` updated |
| 5 | `is_in_check(BLACK)` | Queen at `(1,4)` threatens `(0,4)` via `get_attack_squares` | `True` (Check!) |
| 6 | `_has_legal_moves(BLACK)` | Queen at `(1,4)` attacks `(0,3)` and `(0,5)` diagonally, but nothing defends the Queen, so King captures `(0,4)->(1,4)`; clone shows no check | Escape exists -> game continues |
| 7 | Turn switch | `state = IN_PROGRESS`, `current_color = BLACK` | Next turn |

Note cloning efficiency: a sparse `dict[Position, Piece]` holds at most **32 items**, so `board.clone()` copies `<= 32` lightweight objects (`O(32) = O(1)`), beating copying an 8x8 empty-null matrix.

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple


class Color(Enum):
    WHITE = "WHITE"
    BLACK = "BLACK"

    def opponent(self) -> Color:
        return Color.BLACK if self == Color.WHITE else Color.WHITE


class GameState(Enum):
    IN_PROGRESS = "IN_PROGRESS"
    WHITE_WINS = "WHITE_WINS"
    BLACK_WINS = "BLACK_WINS"
    DRAW = "DRAW"


@dataclass(frozen=True)
class Position:
    row: int
    col: int

    def is_valid(self) -> bool:
        return 0 <= self.row < 8 and 0 <= self.col < 8


class Piece(ABC):
    def __init__(self, color: Color, position: Position, has_moved: bool = False) -> None:
        self.color = color
        self.position = position
        self.has_moved = has_moved

    @abstractmethod
    def get_attack_squares(self, board: Board) -> List[Position]: ...

    def get_pseudo_legal_moves(self, board: Board) -> List[Position]:
        return self.get_attack_squares(board)

    @abstractmethod
    def clone(self) -> Piece: ...

    def _sliding_moves(self, board: Board, directions: Tuple[Tuple[int, int], ...]) -> List[Position]:
        moves: List[Position] = []
        for dr, dc in directions:
            r, c = self.position.row + dr, self.position.col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                pos = Position(r, c)
                occ = board.get_piece(pos)
                if occ is not None:
                    if occ.color != self.color:
                        moves.append(pos)
                    break
                moves.append(pos)
                r += dr
                c += dc
        return moves


class King(Piece):
    def get_attack_squares(self, board: Board) -> List[Position]:
        moves: List[Position] = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                pos = Position(self.position.row + dr, self.position.col + dc)
                if pos.is_valid():
                    occ = board.get_piece(pos)
                    if occ is None or occ.color != self.color:
                        moves.append(pos)
        return moves

    def clone(self) -> Piece:
        return King(self.color, self.position, self.has_moved)


class Rook(Piece):
    DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))

    def get_attack_squares(self, board: Board) -> List[Position]:
        return self._sliding_moves(board, self.DIRS)

    def clone(self) -> Piece:
        return Rook(self.color, self.position, self.has_moved)


class Bishop(Piece):
    DIRS = ((1, 1), (1, -1), (-1, 1), (-1, -1))

    def get_attack_squares(self, board: Board) -> List[Position]:
        return self._sliding_moves(board, self.DIRS)

    def clone(self) -> Piece:
        return Bishop(self.color, self.position, self.has_moved)


class Queen(Piece):
    DIRS = Rook.DIRS + Bishop.DIRS

    def get_attack_squares(self, board: Board) -> List[Position]:
        return self._sliding_moves(board, self.DIRS)

    def clone(self) -> Piece:
        return Queen(self.color, self.position, self.has_moved)


class Knight(Piece):
    OFFSETS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))

    def get_attack_squares(self, board: Board) -> List[Position]:
        moves: List[Position] = []
        for dr, dc in self.OFFSETS:
            pos = Position(self.position.row + dr, self.position.col + dc)
            if pos.is_valid():
                occ = board.get_piece(pos)
                if occ is None or occ.color != self.color:
                    moves.append(pos)
        return moves

    def clone(self) -> Piece:
        return Knight(self.color, self.position, self.has_moved)


class Pawn(Piece):
    def get_attack_squares(self, board: Board) -> List[Position]:
        step = -1 if self.color == Color.WHITE else 1
        attacks: List[Position] = []
        for dc in (-1, 1):
            pos = Position(self.position.row + step, self.position.col + dc)
            if pos.is_valid():
                attacks.append(pos)
        return attacks

    def get_pseudo_legal_moves(self, board: Board) -> List[Position]:
        step = -1 if self.color == Color.WHITE else 1
        moves: List[Position] = []
        fwd = Position(self.position.row + step, self.position.col)
        if fwd.is_valid() and board.get_piece(fwd) is None:
            moves.append(fwd)
            start_row = 6 if self.color == Color.WHITE else 1
            dbl = Position(self.position.row + 2 * step, self.position.col)
            if self.position.row == start_row and board.get_piece(dbl) is None:
                moves.append(dbl)
        for sq in self.get_attack_squares(board):
            occ = board.get_piece(sq)
            if occ is not None and occ.color != self.color:
                moves.append(sq)
        return moves

    def clone(self) -> Piece:
        return Pawn(self.color, self.position, self.has_moved)


class Board:
    def __init__(self) -> None:
        self._grid: Dict[Position, Piece] = {}

    def get_piece(self, pos: Position) -> Optional[Piece]:
        return self._grid.get(pos)

    def set_piece(self, pos: Position, piece: Piece) -> None:
        piece.position = pos
        self._grid[pos] = piece

    def move_piece(self, from_pos: Position, to_pos: Position) -> None:
        piece = self._grid.pop(from_pos)
        piece.has_moved = True
        self.set_piece(to_pos, piece)

    def get_pieces(self, color: Color) -> List[Piece]:
        return [p for p in self._grid.values() if p.color == color]

    def find_king(self, color: Color) -> Position:
        for p in self._grid.values():
            if isinstance(p, King) and p.color == color:
                return p.position
        raise ValueError(f"King missing for {color}")

    def is_in_check(self, color: Color) -> bool:
        king_pos = self.find_king(color)
        for opp in self.get_pieces(color.opponent()):
            if king_pos in opp.get_attack_squares(self):
                return True
        return False

    def clone(self) -> Board:
        copy = Board()
        for pos, piece in self._grid.items():
            copy._grid[pos] = piece.clone()
        return copy


class Game:
    def __init__(self, board: Optional[Board] = None) -> None:
        self.board = board or Board()
        self.current_color = Color.WHITE
        self.state = GameState.IN_PROGRESS

    def _has_legal_moves(self, color: Color) -> bool:
        for piece in self.board.get_pieces(color):
            for dest in piece.get_pseudo_legal_moves(self.board):
                sim = self.board.clone()
                sim.move_piece(piece.position, dest)
                if not sim.is_in_check(color):
                    return True
        return False

    def make_move(self, from_pos: Position, to_pos: Position) -> bool:
        if self.state != GameState.IN_PROGRESS:
            return False
        piece = self.board.get_piece(from_pos)
        if piece is None or piece.color != self.current_color:
            return False
        if to_pos not in piece.get_pseudo_legal_moves(self.board):
            return False

        sim = self.board.clone()
        sim.move_piece(from_pos, to_pos)
        if sim.is_in_check(self.current_color):
            return False

        self.board.move_piece(from_pos, to_pos)
        opp = self.current_color.opponent()
        if not self._has_legal_moves(opp):
            if self.board.is_in_check(opp):
                self.state = GameState.WHITE_WINS if self.current_color == Color.WHITE else GameState.BLACK_WINS
            else:
                self.state = GameState.DRAW
        else:
            self.current_color = opp
        return True
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Infinite check recursion | `RecursionError` on `make_move` | `is_in_check` calls check-filtered `get_valid_moves` | Separate `get_attack_squares` (geometry only) from legal-move filter |
| Mutating real board during test | Piece vanishes or stays moved after rejected move | Testing legality directly on `self.board` instead of `clone()` | Always simulate on `board.clone()` (or apply + undo via Memento) |
| Pawn forward check false positive | King blocked from stepping in front of enemy pawn | Treating `Pawn` forward step as an attack square | `Pawn.get_attack_squares` returns *only* diagonal captures |
| Board clone CPU bottleneck at 1M games | High CPU / GC pressure during checkmate or AI search | Allocating 32 `Piece` objects per candidate move check | Use make/unmake move stack or 64-bit bitboards in high-throughput engines |
| Stalemate misclassified as win | Drawing position awards victory | Returning win whenever `has_legal_moves == False` | Checkmate requires `is_in_check AND no legal moves`; else stalemate (`DRAW`) |

**What breaks first in practice:** **infinite mutual recursion** between `King` legality and `is_in_check` in single-game interviews, and **allocation-heavy `board.clone()` GC overhead** when scaling to 1M concurrent online games or deep alpha-beta AI trees (solved by reversible make/unmake moves or bitboards).

## 6. Interview Angles

**[Easy] Why use an abstract `Piece` hierarchy instead of a `type` enum, and how do checkmate and stalemate differ?**
Abstract `Piece` isolates each piece's movement logic cleanly behind polymorphism (Open/Closed Principle) instead of maintaining a giant `switch` across six pieces. Checkmate = the side to move **is in check AND has zero legal moves** (loss). Stalemate = the side to move is **NOT in check AND has zero legal moves** (draw).
**Cross-questions to expect:** Why store `Board` as a sparse map instead of an 8x8 matrix? How do `Rook`, `Bishop`, and `Queen` share ray traversal?
**Trap:** Mixing `Pawn` forward movement into `get_attack_squares`, causing a King to be treated as "in check" from directly in front of a pawn.

**[Medium] Explain how check validation avoids infinite recursion, and walk through adding castling and threefold repetition.**
`is_in_check` queries `piece.get_attack_squares(board)` (pure geometry/blocking, zero check-filtering), while `make_move` / `has_legal_moves` tests each `get_pseudo_legal_moves` candidate on `board.clone()` and discards moves leaving own king in check. Add castling by tracking `has_moved` on `King`/`Rook`, checking empty intermediate squares, and ensuring the king neither starts in check nor passes through an attacked square. Add threefold repetition by hashing `(grid + current_color + castling_rights)` into a `position_history` counter map on `Game`.
**Cross-questions to expect:** How would you add en passant? (Store `last_move` on `Board`/`Game` so a pawn knows an adjacent enemy pawn just double-stepped.)
**Trap:** Checking castling safety only on the final destination square while letting the king castle *through* an attacked square.

**[Hard] Scale to 1M concurrent server-authoritative games under a 100 ms move budget, plus Minimax AI and anti-cheat isolation.**
At 1M concurrent games, cloning 32 Python/Java objects per candidate move (~35 moves x 35 replies) burns CPU and GC. Replace `board.clone()` inside validation and alpha-beta Minimax search (`O(b^(d/2))` pruning) with **reversible in-place `make_move` / `unmake_move`** on a compact array or **64-bit bitboards** (using precomputed attack masks so `is_in_check` is a single bitwise `AND`). Decouple anti-cheat completely from the synchronous move path: `Game` emits immutable `(game_id, move, think_time_ms, fen_after)` events to an async Kafka stream consumed by Stockfish centipawn-loss / timing-entropy evaluators—never blocking the 100 ms authoritative move loop.
**Cross-questions to expect:** How do you shard active games across stateful game servers cleanly? Why is make/unmake safer with single-threaded per-game actors?
**Trap:** Running deep engine evaluation synchronously inside `Game.make_move()` and blowing the 100 ms move SLA.

## 7. Takeaways & Connections

- Split **`get_attack_squares` (pure geometry)** from **legal check filtering** so check detection never infinitely recurses.
- Keep `Board` as a rule-agnostic 32-piece sparse map and `Game` as the turn/win-state orchestrator.
- Differentiate checkmate (`in_check` + 0 moves) from stalemate (`not in_check` + 0 moves).
- Related patterns: [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Memento Pattern](../../03-design-patterns/03-behavioral/memento-pattern.md).
- SOLID & method: [Open/Closed](../../02-solid-principles/02-open-closed.md), [Liskov Substitution](../../02-solid-principles/03-liskov-substitution.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Not handled: pawn promotion (a pawn reaching the last row stays a pawn), castling, en passant; each is a localized extension in `Pawn`, `King`, and `Game.last_move`.
- Practice next: [Design Tic-Tac-Toe](../01-core-problems/03-design-tic-tac-toe.md), [Design Tetris](../04-advanced-niche/28-design-tetris.md).
