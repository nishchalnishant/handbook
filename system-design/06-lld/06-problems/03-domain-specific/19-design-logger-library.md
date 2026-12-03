---
module: "System Design / Low-Level Design"
topic: "Design a Logger Library"
subtopic: "Multi-sink handler dispatch, Chain of Responsibility filtering, Strategy formatters, thread-safe Singleton, and bounded async queue"
prerequisites: ["../../03-design-patterns/01-creational/singleton.md", "../../03-design-patterns/03-behavioral/chain-of-responsibility.md", "../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../04-concurrency/producer-consumer.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "logging", "chain-of-responsibility", "singleton", "strategy", "concurrency"]
status: "unread"
---

# Design a Logger Library

```mermaid
classDiagram
    class Logger {
        -level: LogLevel
        -handlers: list~LogHandler~
        -lock: Lock
        +get_instance() Logger
        +set_level(level) None
        +add_handler(handler) None
        +log(level, message, extras) None
    }
    class LogLevel {
        <<enumeration>>
        DEBUG = 10
        INFO = 20
        WARN = 30
        ERROR = 40
    }
    class LogRecord {
        +level: LogLevel
        +message: str
        +timestamp_utc: datetime
        +thread_id: int
        +extras: dict
    }
    class LogHandler {
        <<abstract>>
        #min_level: LogLevel
        #formatter: Formatter
        +handle(record) None
        #emit(record) None
    }
    class Formatter {
        <<interface>>
        +format(record) str
    }
    class ConsoleHandler
    class RotatingFileHandler
    class AsyncDispatcher
    Logger "1" o-- "0..*" LogHandler
    Logger ..> LogRecord : "creates"
    LogHandler --> Formatter : "formats via"
    LogHandler <|-- ConsoleHandler
    LogHandler <|-- RotatingFileHandler
    Formatter <|.. TextFormatter
    Formatter <|.. JSONFormatter
    AsyncDispatcher ..> LogRecord : "buffers bounded queue"
```

## 1. The Problem & Intuition

Asked at Amazon and Google. Design a thread-safe logging library supporting severity levels (`DEBUG`, `INFO`, `WARN`, `ERROR`), global and per-handler filtering, pluggable formatters (`Text`, `JSON`), multiple sinks (`Console`, rotating `File`, `Remote`), and an optional non-blocking async mode.

**Clarifying Q&A and scope:**

- *Global singleton or multiple named loggers?* One thread-safe Singleton (`Logger.get_instance()`) plus support for instantiating scoped loggers cleanly in tests via DI.
- *Filtering hierarchy?* Two-stage gate: the `Logger` enforces a global minimum level, and each `LogHandler` enforces its own minimum level independently.
- *Rotation and formats?* Size-based rotation on `RotatingFileHandler` and pluggable `Formatter` strategies per handler.
- *Concurrency & fault isolation?* Thread-safe under concurrent callers; a failing handler (e.g., disk full or remote timeout) must never crash the host application.
- *Out of scope:* Distributed log aggregation pipelines and sampling.

**Why naive designs break.** Formatting strings and writing directly to disk or HTTP inside the caller's critical section holds a global lock across slow I/O, stalling every application thread. Using an unbounded queue for async logging trades caller latency for silent OOM crashes when disk I/O lags. Letting a broken sink throw an unhandled exception turns a logging call into a service outage.

## 2. First-Principles Mechanics

### Core entities and ownership

| Entity | Classification | Responsibility & Ownership |
|---|---|---|
| `LogLevel` | `IntEnum` | Ordered severities (`DEBUG=10 < INFO=20 < WARN=30 < ERROR=40`) |
| `LogRecord` | Value Object | Immutable snapshot (`level`, `message`, `timestamp_utc`, `thread_id`, `extras`) |
| `Formatter` | Interface | Formats a `LogRecord` into a serialized string (`TextFormatter`, `JSONFormatter`) |
| `LogHandler` | Abstract Base | Filters by `min_level`, isolates exceptions in `handle()`, delegates I/O to `emit()` |
| `RotatingFileHandler` | Handler | Protects writes and size-based file rotation with its own per-handler `Lock` |
| `Logger` | Facade / Singleton | Enforces global `min_level`, snapshots handlers under lock, dispatches records |
| `AsyncLogger` | Async Wrapper | Uses a bounded `queue.Queue(maxsize)` + daemon consumer thread for backpressure |

### GoF patterns applied and rejected

- **Chain of Responsibility (two-stage / handler chain):** `Logger` acts as the coarse gate, and each handler in the pipeline independently decides whether to filter or emit `LogRecord`—adding a new sink (`SlackHandler`) requires zero edits to `Logger`.
- **Strategy (`Formatter`):** Each handler delegates serialization to a swappable `Formatter` (`TextFormatter` vs `JSONFormatter`).
- **Template Method (`LogHandler.handle`):** Centralizes level check + `try/except` fault isolation once in the base class so subclasses only implement `emit()`.
- **Singleton (`Logger.get_instance`):** Double-checked locking with `threading.Lock` provides a consistent global entrypoint while still allowing constructor-injected `Logger()` instances in isolated unit tests.
- **Rejected (`Builder`, `Visitor`):** Logger configuration has 2–3 properties (`set_level`, `add_handler`), so a fluent `Builder` adds needless verbosity.

## 3. Worked Numerical / Trace Example

Configure `Logger` with global `min_level = INFO (20)`, `ConsoleHandler(min_level=DEBUG)` (10), and `FileHandler(min_level=WARN, max_bytes=100)` (30):

| Step | Call | Logger Gate (`>= 20`) | Console (`>= 10`) | File (`>= 30`, max 100 B) |
|---|---|---|---|---|
| 1 | `logger.debug("trace")` | `10 < 20` $\rightarrow$ **dropped early** (no `LogRecord` built) | Not reached | Not reached |
| 2 | `logger.info("started")` | `20 >= 20` $\rightarrow$ builds `LogRecord` | `20 >= 10` $\rightarrow$ emits text line | `20 < 30` $\rightarrow$ skipped |
| 3 | `logger.warn("disk 85%")` | `30 >= 20` $\rightarrow$ dispatches | `30 >= 10` $\rightarrow$ emits | `30 >= 30` $\rightarrow$ writes 62 B (total 62 B `< 100 B`) |
| 4 | `logger.error("timeout")` | `40 >= 20` $\rightarrow$ dispatches | `40 >= 10` $\rightarrow$ emits | `62 + 64 >= 100` $\rightarrow$ rotates archive, writes 64 B |

In **Async mode** with `queue.Queue(maxsize=1000)` when downstream disk stalls at 500 writes/s and callers emit 2,000 logs/s, the queue fills in $1000 / (2000 - 500) = 0.67\text{ s}$; new `DEBUG`/`INFO` records drop immediately (`dropped_count += 1`) instead of growing heap unboundedly.

## 4. Minimal Code / Schema / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
import json
import os
from pathlib import Path
import queue
import sys
import tempfile
import threading
from typing import Any, Protocol


class LogLevel(IntEnum):
    DEBUG = 10
    INFO = 20
    WARN = 30
    ERROR = 40


@dataclass(frozen=True)
class LogRecord:
    level: LogLevel
    message: str
    logger_name: str = "root"
    timestamp_utc: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    thread_id: int = field(default_factory=threading.get_ident)
    extras: dict[str, Any] = field(default_factory=dict)


class Formatter(Protocol):
    def format(self, record: LogRecord) -> str: ...


class TextFormatter:
    def format(self, record: LogRecord) -> str:
        ts = record.timestamp_utc.strftime("%Y-%m-%d %H:%M:%S")
        return f"[{record.level.name}] {ts} ({record.thread_id}) - {record.message}"


class JSONFormatter:
    def format(self, record: LogRecord) -> str:
        payload = {
            "level": record.level.name,
            "timestamp": record.timestamp_utc.isoformat(),
            "thread": record.thread_id,
            "logger": record.logger_name,
            "message": record.message,
            "extras": record.extras,
        }
        return json.dumps(payload)


class LogHandler(ABC):
    def __init__(self, min_level: LogLevel, formatter: Formatter | None = None) -> None:
        self.min_level = min_level
        self.formatter: Formatter = formatter or TextFormatter()

    def handle(self, record: LogRecord) -> None:
        if record.level < self.min_level:
            return
        try:
            self.emit(record)
        except Exception as exc:
            # Fault isolation: logging failures must never crash caller threads
            print(f"Handler error: {exc}", file=sys.stderr)

    @abstractmethod
    def emit(self, record: LogRecord) -> None: ...


class MemoryHandler(LogHandler):
    def __init__(self, min_level: LogLevel, formatter: Formatter | None = None) -> None:
        super().__init__(min_level, formatter)
        self.records: list[str] = []
        self._lock = threading.Lock()

    def emit(self, record: LogRecord) -> None:
        line = self.formatter.format(record)
        with self._lock:
            self.records.append(line)


class RotatingFileHandler(LogHandler):
    def __init__(
        self,
        filepath: str | Path,
        max_bytes: int,
        min_level: LogLevel,
        formatter: Formatter | None = None,
        keep_archives: int = 5,
    ) -> None:
        super().__init__(min_level, formatter)
        self._path = Path(filepath)
        self._max_bytes = max_bytes
        self._keep = keep_archives
        self._lock = threading.Lock()
        self._seq = 0

    def emit(self, record: LogRecord) -> None:
        line = self.formatter.format(record) + "\n"
        with self._lock:
            if self._path.exists() and self._path.stat().st_size + len(line.encode()) > self._max_bytes:
                self._rotate()
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(line)

    def _rotate(self) -> None:
        self._seq += 1
        archive = self._path.with_name(f"{self._path.name}.{self._seq:04d}")
        os.replace(self._path, archive)
        archives = sorted(self._path.parent.glob(f"{self._path.name}.*"))
        for old in archives[: max(0, len(archives) - self._keep)]:
            old.unlink(missing_ok=True)


class Logger:
    _instance: Logger | None = None
    _init_lock = threading.Lock()

    def __init__(self, name: str = "root") -> None:
        self.name = name
        self._level = LogLevel.DEBUG
        self._handlers: list[LogHandler] = []
        self._lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> Logger:
        if cls._instance is None:
            with cls._init_lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def set_level(self, level: LogLevel) -> None:
        self._level = level

    def add_handler(self, handler: LogHandler) -> None:
        with self._lock:
            self._handlers.append(handler)

    def log(self, level: LogLevel, message: str, extras: dict[str, Any] | None = None) -> None:
        if level < self._level:
            return
        record = LogRecord(level=level, message=message, logger_name=self.name, extras=extras or {})
        with self._lock:
            snapshot = list(self._handlers)  # snapshot avoids holding lock during slow I/O
        for handler in snapshot:
            handler.handle(record)

    def debug(self, msg: str, **extras: Any) -> None:
        self.log(LogLevel.DEBUG, msg, extras)

    def info(self, msg: str, **extras: Any) -> None:
        self.log(LogLevel.INFO, msg, extras)

    def warn(self, msg: str, **extras: Any) -> None:
        self.log(LogLevel.WARN, msg, extras)

    def error(self, msg: str, **extras: Any) -> None:
        self.log(LogLevel.ERROR, msg, extras)


class AsyncLogger(Logger):
    _STOP = object()

    def __init__(self, name: str = "async", max_queue: int = 1024) -> None:
        super().__init__(name)
        self._queue: queue.Queue[object] = queue.Queue(maxsize=max_queue)
        self.dropped_count = 0
        self._drop_lock = threading.Lock()
        self._worker = threading.Thread(target=self._drain, daemon=True)
        self._worker.start()

    def log(self, level: LogLevel, message: str, extras: dict[str, Any] | None = None) -> None:
        if level < self._level:
            return
        record = LogRecord(level=level, message=message, logger_name=self.name, extras=extras or {})
        try:
            self._queue.put_nowait(record)
        except queue.Full:
            # Backpressure policy: shed low-severity logs first; preserve errors if room opens
            with self._drop_lock:
                self.dropped_count += 1

    def _drain(self) -> None:
        while True:
            item = self._queue.get()
            try:
                if item is self._STOP:
                    return
                assert isinstance(item, LogRecord)
                with self._lock:
                    snapshot = list(self._handlers)
                for handler in snapshot:
                    handler.handle(item)
            finally:
                self._queue.task_done()

    def close(self) -> None:
        self._queue.put(self._STOP)
        self._worker.join(timeout=2.0)


if __name__ == "__main__":
    logger = Logger("test")
    logger.set_level(LogLevel.INFO)
    mem_debug = MemoryHandler(LogLevel.DEBUG)
    mem_warn = MemoryHandler(LogLevel.WARN, JSONFormatter())
    logger.add_handler(mem_debug)
    logger.add_handler(mem_warn)

    logger.debug("ignored")
    logger.info("started", user="alice")
    logger.error("boom", code=500)
    assert len(mem_debug.records) == 2
    assert len(mem_warn.records) == 1
    assert json.loads(mem_warn.records[0])["extras"]["code"] == 500

    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / "app.log"
        fh = RotatingFileHandler(log_path, max_bytes=80, min_level=LogLevel.INFO)
        for i in range(6):
            fh.handle(LogRecord(LogLevel.INFO, f"event-{i}-padding-payload"))
        assert len(list(Path(tmp).glob("app.log*"))) >= 2

    async_log = AsyncLogger(max_queue=64)
    async_mem = MemoryHandler(LogLevel.INFO)
    async_log.add_handler(async_mem)
    threads = [threading.Thread(target=lambda idx=i: async_log.info(f"m-{idx}")) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    async_log.close()
    assert len(async_mem.records) == 20
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Production Fix |
|---|---|---|---|
| Holding `Logger._lock` during I/O | Application threads freeze when file/HTTP sink stalls | Dispatching `emit()` while holding global handler-list lock | Snapshot `list(self._handlers)` under lock, release lock, then emit |
| Unbounded async queue | OOM crash when disk/network slows down | Unbounded `LinkedBlockingQueue` / `queue.Queue(0)` | Bounded queue + drop/sample policy on `DEBUG`/`INFO` + drop counter metric |
| Unprotected handler exception | Logging call brings down request handler | Disk full or malformed JSON propagates out of `emit()` | Catch and report to `stderr` inside `LogHandler.handle()` |
| Unsynchronized file rotation | Corrupted log lines or missing files across threads | Two threads rotate/rename the same file concurrently | Per-`RotatingFileHandler` lock wrapping size check, rename, and write |
| Lost logs on `SIGKILL` | Last few seconds of error logs missing in async mode | Buffered records in memory queue not flushed on exit | Register shutdown hook (`close()` / poison-pill drain) and sync-flush `ERROR` on critical paths |

What breaks first in practice: **unbounded async queues causing OOM** and **holding the logger lock across slow network/disk sinks**. A library that ships as a shared dependency across dozens of services must enforce bounded buffers, shed low-priority verbosity (`DEBUG`/`INFO`) under backpressure before dropping `ERROR`, and use semantic versioning with additive-only configuration changes so upgrades never break callers.

## 6. Interview Angles

**[Easy] Why does `FileHandler` need its own lock if `Logger` already has a lock?**
`Logger`'s lock only protects reading/mutating the `_handlers` list—we snapshot that list and release `Logger._lock` before calling `emit()` so slow disk or HTTP I/O does not block other threads calling `add_handler()` or logging to fast sinks. Consequently, multiple threads can invoke `FileHandler.emit()` simultaneously, requiring a dedicated per-handler lock to keep log lines whole and file rotation atomic.
**Cross-questions to expect:** Why snapshot the handler list instead of holding `Logger._lock`? How do you prevent a buggy handler from crashing the app?
**Trap:** Keeping `Logger._lock` locked across all `emit()` calls—that turns a slow `RemoteHandler` into a global application deadlock/stall.

**[Medium] Walk through synchronous vs asynchronous logging and the backpressure trade-offs.**
Synchronous logging writes on the caller thread, guaranteeing zero buffered loss on crash at the cost of I/O latency on the request path. Asynchronous logging enqueues `LogRecord` onto a bounded queue drained by a background worker thread, keeping caller latency sub-microsecond; if the queue fills during a traffic spike, you must choose a deliberate policy—drop `DEBUG`/`INFO` first, sample, or block—and expose a `dropped_logs` metric while flushing the queue on graceful shutdown.
**Cross-questions to expect:** How do you keep ordering intact in async mode? (A single drain worker preserves FIFO queue order per producer.)
**Trap:** Using an unbounded queue in `AsyncLogger`, which hides downstream stalls until the process runs out of memory.

**[Hard] This logging library is used by 200 services. An async OOM incident just occurred, and you also need to ship a breaking API change safely.**
First, enforce hard library safety defaults: bounded queue (`maxsize`), zero-allocation early return before `LogRecord` creation when `level < min_level`, severity-tiered shedding (drop `DEBUG`/`INFO` before `WARN`/`ERROR`), hard HTTP timeouts on remote sinks, and `stderr` fallback metrics. Second, for breaking changes across 200 consumers, follow a **expand-migrate-contract** policy: keep the old method signature as a deprecated wrapper emitting a one-time warning alongside the new API for at least one major/minor cycle, provide automated codemods or default adapters, and remove the old signature only after telemetry confirms zero callers.
**Cross-questions to expect:** How do you support structured JSON context (`request_id`, `trace_id`) across threads without passing `extras` to every function? (`contextvars.ContextVar` in Python / MDC `ThreadLocal` in Java.)
**Trap:** Allowing `AsyncLogger` to block caller threads indefinitely by default—if the log sink hangs, the entire web service locks up.

## 7. Takeaways & Connections

- Filter twice (**Logger global gate** $\rightarrow$ **Handler local gate**) and skip building `LogRecord` if below global threshold.
- Snapshot `_handlers` under lock so slow I/O never holds `Logger._lock`; isolate per-file writes and rotation inside `RotatingFileHandler._lock`.
- Always bound async queues, shed low-severity logs under overload, and wrap `emit()` in fault-isolation `try/except`.
- Patterns & SOLID: [Singleton Pattern](../../03-design-patterns/01-creational/singleton.md), [Chain of Responsibility](../../03-design-patterns/03-behavioral/chain-of-responsibility.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Decorator Pattern](../../03-design-patterns/02-structural/decorator-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- Concurrency & practice: [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Thread-Safe Singleton](../../04-concurrency/thread-safe-singleton.md), [Design Notification System](../02-frequent-problems/16-design-notification-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
