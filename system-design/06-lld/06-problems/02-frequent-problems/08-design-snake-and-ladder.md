---
module: "System Design / Low-Level Design"
topic: "Design Snake and Ladder"
subtopic: "O(1) jumper map resolution, setup-time cycle/collision validation, injectable Dice Strategy, and deterministic testing"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/01-creational/factory-pattern.md"]
difficulty: "beginner"
tags: ["lld", "snake-and-ladder", "strategy", "factory", "observer", "game-loop"]
status: "unread"
---

# Design Snake and Ladder

```mermaid
classDiagram
    class Game {
        -Board board
        -List~Player~ players
        -Dice dice
        -int currentIndex
        -Player winner
        +takeTurn() TurnResult
        +isOver() bool
    }
    class Board {
        -int size
        -Map~int, int~ snakes
        -Map~int, int~ ladders
        +resolve(int pos) int
        +fromConfig(dict cfg)$ Board
    }
    class Player {
        -String name
        -int position
    }
    class Dice {
        <<interface>>
        +roll() int
    }
    class StandardDice {
        +roll() int
    }
    class LoadedDice {
        -List~int~ sequence
        +roll() int
    }
    class DiceSet {
        -List~Dice~ dice
        +roll() int
    }
    Game *-- Board : "owns"
    Game o-- Player : "2..N players"
    Game --> Dice : "uses"
    Dice <|.. StandardDice
    Dice <|.. LoadedDice
    Dice <|.. DiceSet
```

## 1. The Problem & Intuition

The [Strategy pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md) pays off whenever a behavior you need to vary (here, randomness) would otherwise be hardwired into the class that must be tested. Snake and Ladder is small enough to hold in your head, which makes it a good place to practice that separation along with eager validation of external configuration.

**Prompt:** Design a Snake and Ladder game for 2 or more players with a configurable 100-cell board, snakes, ladders, dice rolling, and win detection.

**Clarifying dialogue:**

- *How many players and board size?* 2–4 (arbitrary 2..N) players on a configurable 100-cell board.
- *Are snakes and ladders configurable?* Yes, provided at setup time.
- *What if a snake head and ladder base occupy the same cell?* Invalid configuration—reject eagerly at board setup.
- *Multiple dice & overshooting cell 100?* Start with one die (multiple dice as Strategy extension); exact roll required to land on 100—if you overshoot, stay in place.

**Scope:** **In scope:** 2..N player turn loop, `O(1)` snake/ladder resolution, exact-roll win detection, setup config validation, and deterministic testing via `LoadedDice`. **Out of scope:** UI, persistence (multi-dice, power-ups, undo, JSON factory covered as extensions).

**Why the naive design breaks.** Scattering `if/elif` checks or iterating a `List<Snake>` / `List<Ladder>` on every move degrades to `O(S + L)` scans per roll and mixes board rules into `Game`. Hardcoding `random.randint(1, 6)` directly inside `take_turn()` makes unit tests flaky and impossible to assert deterministically. Worse, skipping config validation allows a snake head and ladder base on the same cell (or a cycle `14 -> 4 -> 14`), causing non-deterministic behavior or infinite loops if chaining is enabled.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Responsibility & Ownership |
|---|---|
| `Game` | Owns turn rotation (`current_index`), calls `dice.roll()`, applies overshoot & `board.resolve()`, tracks `winner` |
| `Board` | Owns `size`, `snakes` (`head -> tail`), `ladders` (`base -> top`), config validation, and `resolve(pos)` |
| `Player` | Pure state (`name`, `position`, starting at `0`) |
| `Dice` (interface) | Strategy contract (`roll() -> int`) enabling `StandardDice`, `LoadedDice` (tests), and `DiceSet` (multi-dice) |
| `TurnResult` | Value object (`player_name`, `roll`, `start_pos`, `end_pos`, `won`) |

Note the clean modeling shortcut: conceptually, snakes (`start > end`) and ladders (`start < end`) are both directional **jumpers** `(start -> end)`. Storing them in validated `dict[int, int]` maps gives `O(1)` lookup on every move while keeping distinct `snakes` and `ladders` invariants explicit (`tail < head`, `top > base`, no shared start cell, and nothing placed on cell `100`).

### Patterns applied and rejected

- **Strategy (`Dice`):** Decouples randomness from `Game`. Swapping in `LoadedDice([4, 6, 3])` makes every test 100% deterministic, and swapping in `DiceSet` supports 2+ dice with zero edits to `Game`.
- **Factory (`Board.from_config`):** Parses JSON/dict configs and enforces `is_valid_config()` before returning a valid `Board`.
- **Observer (borderline, optional):** Skipped for core win/move flow; add `PlayerLanded` listeners only if cell power-ups (`SKIP_TURN`, `ROLL_AGAIN`) or UI event feeds multiply beyond 2–3 handlers.
- **Distributed queues / microservices (rejected):** A turn-based board game runs cleanly in-memory in one process; adding Kafka or microservices here is pure over-engineering unless multi-server multiplayer persistence is explicitly required.

## 3. Worked Numerical / Trace Example

Board: size `100`, ladder `4 -> 14`, snake `17 -> 7`. Players: Alice (`0`), Bob (`0`). The first three rows use a `LoadedDice([4, 6, 3])`. The last two rows skip ahead to a late-game state in which Bob already stands on `97`, which is how you would set up an endgame test without playing 20 turns:

| Turn | Player | Start Pos | Roll | Raw Target | `board.resolve()` | End Pos | Notes |
|---|---|---|---|---|---|---|---|
| 1 | Alice | `0` | `4` | `4` | Ladder `4 -> 14` | `14` | Climbs ladder |
| 2 | Bob | `0` | `6` | `6` | `6` | `6` | Normal move |
| 3 | Alice | `14` | `3` | `17` | Snake `17 -> 7` | `7` | Slides down snake |
| late | Bob | `97` | `5` | `102 > 100` | Overshoot -> stay | `97` | Exact roll required, turn passes to Alice |
| late+2 | Bob | `97` | `3` | `100` | `100` | `100` | `Bob` wins (`is_over() == True`) |

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol


class Dice(Protocol):
    def roll(self) -> int: ...


class StandardDice:
    def __init__(self, sides: int = 6) -> None:
        self._sides = sides

    def roll(self) -> int:
        return random.randint(1, self._sides)


class LoadedDice:
    """Deterministic dice Strategy for reproducible unit tests."""

    def __init__(self, rolls: List[int]) -> None:
        if not rolls:
            raise ValueError("rolls must not be empty")
        self._rolls = list(rolls)
        self._idx = 0

    def roll(self) -> int:
        val = self._rolls[self._idx % len(self._rolls)]
        self._idx += 1
        return val


class DiceSet:
    def __init__(self, dice: List[Dice]) -> None:
        self._dice = dice

    def roll(self) -> int:
        return sum(d.roll() for d in self._dice)


class Board:
    def __init__(self, size: int = 100, snakes: Optional[Dict[int, int]] = None, ladders: Optional[Dict[int, int]] = None) -> None:
        self.size = size
        self.snakes = dict(snakes or {})
        self.ladders = dict(ladders or {})
        if not self.is_valid_config():
            raise ValueError("Invalid snakes/ladders board configuration")

    def is_valid_config(self) -> bool:
        for head, tail in self.snakes.items():
            if not (1 <= tail < head < self.size):
                return False
        for base, top in self.ladders.items():
            if not (1 <= base < top <= self.size):
                return False
        if set(self.snakes.keys()) & set(self.ladders.keys()):
            return False
        return True

    def resolve(self, position: int) -> int:
        if position in self.snakes:
            return self.snakes[position]
        if position in self.ladders:
            return self.ladders[position]
        return position

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> Board:
        snakes = {s["head"]: s["tail"] for s in config.get("snakes", [])}
        ladders = {l["base"]: l["top"] for l in config.get("ladders", [])}
        return cls(size=config.get("size", 100), snakes=snakes, ladders=ladders)


@dataclass
class Player:
    name: str
    position: int = 0


@dataclass(frozen=True)
class TurnResult:
    player_name: str
    roll: int
    start_pos: int
    end_pos: int
    won: bool


class Game:
    def __init__(self, players: List[Player], board: Board, dice: Dice) -> None:
        if len(players) < 2:
            raise ValueError("At least 2 players required")
        self.players = list(players)
        self.board = board
        self.dice = dice
        self.current_index = 0
        self.winner: Optional[Player] = None
        self._history: List[tuple[int, int]] = []

    def is_over(self) -> bool:
        return self.winner is not None

    def take_turn(self) -> Optional[TurnResult]:
        if self.is_over():
            return None
        player = self.players[self.current_index]
        start_pos = player.position
        self._history.append((self.current_index, start_pos))

        roll = self.dice.roll()
        target = start_pos + roll
        end_pos = start_pos if target > self.board.size else self.board.resolve(target)
        player.position = end_pos

        won = end_pos == self.board.size
        if won:
            self.winner = player
        else:
            self.current_index = (self.current_index + 1) % len(self.players)
        return TurnResult(player.name, roll, start_pos, end_pos, won)

    def undo(self) -> bool:
        if not self._history:
            return False
        idx, old_pos = self._history.pop()
        self.players[idx].position = old_pos
        self.current_index = idx
        self.winner = None
        return True
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Flaky unit tests | Tests pass/fail randomly on dice rolls | `random.randint` hardcoded inside `Game.take_turn()` | Inject `Dice` Strategy; pass `LoadedDice` in tests |
| Infinite jumper cycle | `take_turn()` hangs forever | Allowing chained jumps + unchecked config (`14->4` & `4->14`) | Resolve jumps once (no chaining) AND validate `tail < head`, `top > base`, disjoint starts |
| Snake on final cell `100` | Player lands on `100` and slides down instead of winning | Missing `head < size` check in board validation | Enforce `1 <= tail < head < size` at `Board` construction |
| Moves after game over | Loser takes extra turn and overwrites `winner` | Missing `if is_over(): return None` guard | Reject turns cleanly once `winner` is set |
| Concurrent turns on one game | Two clients call `take_turn()` together, one player moves twice or `current_index` skips | Unsynchronized read-modify-write on `current_index` and `position` | Serialize each `Game` behind one lock (or a single-threaded actor per game); validate the caller is the current player |
| Over-engineered architecture | Kafka/DB/Redis proposed for local turn loop | Treating a simple OOP game like a distributed system | Keep it in-memory until online multiplayer persistence/replay is requested |

**What breaks first in practice:** **untestable coupled randomness** (`random()` inside `Game`) and **invalid board setups** (snake on cell 100 or overlapping head/base) when configs come from external JSON.

## 6. Interview Angles

**[Easy] Why use dicts for snakes/ladders instead of lists, and can two players share a cell?**
`dict[int, int]` gives `O(1)` resolution at `board.resolve(pos)` instead of `O(S + L)` scanning lists on every turn. Multiple players can occupy the same cell simultaneously because `position` lives independently on each `Player`.
**Cross-questions to expect:** Why store `snakes` and `ladders` separately or validate them at construction? What happens on overshoot?
**Trap:** Searching `List<Snake>` linearly every roll, or forgetting to validate `head > tail` and `base < top`.

**[Medium] How do you test `Game` deterministically, support multiple dice, and implement undo or power-up cells?**
Inject `Dice` via constructor (Strategy Pattern): use `LoadedDice([4, 6, 3])` in tests and `DiceSet([StandardDice(), StandardDice()])` for multiple dice—zero edits to `Game`. Support undo with a lightweight `(player_idx, prev_pos)` stack (Memento). Support power-ups (`SKIP_TURN`, `ROLL_AGAIN`) either via a cell-effect map on `Board` or an Observer firing `PlayerLanded` events when effects grow beyond 2–3 types.
**Cross-questions to expect:** How would you load board layouts from JSON/YAML? Should snakes and ladders chain?
**Trap:** Returning `random.randint(1, 6)` inline inside `Game.take_turn()`, making deterministic verification impossible.

**[Hard] Staff check: Why reject distributed queues/microservices here—and what single production extension *is* warranted at online scale?**
For a 2–4 player turn-based board game, adding microservices, Kafka, or distributed locks solves a bottleneck that does not exist (each game holds ~200 bytes of state and runs microseconds per turn). Add external persistence/sharding *only* when supporting millions of concurrent online rooms across servers—and even then, keep each game authoritative on one shard. The one extension genuinely warranted in real-money/competitive online play is **deterministic replay for dispute resolution**: record `(game_id, seed / server_CSPRNG_roll, move_seq, config_hash)` as an immutable event log so any contested match can be replayed identically bit-for-bit using `LoadedDice`.
**Cross-questions to expect:** How do you prevent client-side dice spoofing in online multiplayer? (Server generates roll and emits signed state + `TurnResult`.)
**Trap:** Over-engineering a simple OOP exercise with distributed infrastructure instead of defending simplicity and pinpointing deterministic replay.

## 7. Takeaways & Connections

- Inject `Dice` as a **Strategy** so `StandardDice`, `LoadedDice` (testing), and `DiceSet` (multi-dice) swap cleanly.
- Validate board invariants (`1 <= tail < head < size`, `base < top`, no overlapping starts) eagerly at setup inside `Board` / `Board.from_config`.
- Keep the model minimal—knowing when *not* to add microservices or unnecessary abstractions is part of senior judgment.
- Extension follow-ups to be ready for: two dice with a bonus turn on a double six, a cap of three consecutive sixes, and chained jumpers (which require cycle detection at setup).
- Related patterns: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- Practice next: [Design Tic-Tac-Toe](../01-core-problems/03-design-tic-tac-toe.md), [Design Minesweeper](../04-advanced-niche/25-design-minesweeper.md).
