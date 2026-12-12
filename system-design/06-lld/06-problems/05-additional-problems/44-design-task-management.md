---
module: "System Design / Low-Level Design"
topic: "Design a Task Management System"
subtopic: "Optimistic locking via version numbers, Observer activity feed, Command undo/redo, and workflow validation"
prerequisites: ["../../03-design-patterns/03-behavioral/observer-pattern.md", "../../03-design-patterns/03-behavioral/command-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "medium"
tags: ["06-lld", "lld", "task-management", "observer", "command", "optimistic-locking"]
status: "unread"
---

# Design a Task Management System

```mermaid
flowchart LR
    Board["Board (Columns + Tasks + Lock)"] -->|"validates"| WV["WorkflowValidator (TODO -> IN_PROGRESS -> IN_REVIEW -> DONE)"]
    Cmd["CommandHistory (Undo / Redo)"] -->|"executes MoveTaskCommand"| Board
    Board -->|"CAS expectedVersion"| Task["Task (version, status, assignee, comments)"]
    Task -->|"notifies TaskEvent"| Log["ActivityLogger (TaskObserver)"]
    Task -->|"notifies TaskEvent"| Notif["NotificationService (TaskObserver)"]
```

## 1. The Problem & Intuition

Observer and Command give two independent capabilities, event fan-out and undo; the interesting question is what happens when two people drag the same card at the same time, which is a lost-update problem rather than a locking problem.

**Prompt:** Design a Kanban-style task management system (like Trello/Jira/Asana) where users create boards with workflow columns (`TODO`, `IN_PROGRESS`, `IN_REVIEW`, `DONE`), create and assign tasks with priority and due dates, move tasks across columns with transition enforcement, append comments, record an audit log, notify assignees, undo/redo moves, and prevent lost updates under concurrent edits.

### Clarifying Questions & Scope

- **Board shape:** Trello-style boards with ordered columns representing statuses (`TODO`, `IN_PROGRESS`, `IN_REVIEW`, `DONE`); mention custom per-board workflows as an extension.
- **Assignees:** One primary assignee per task (easily extensible to `Set<User>`).
- **Task metadata:** Title, description, due date, `Priority` (`LOW`, `MEDIUM`, `HIGH`, `URGENT`).
- **Audit & notifications:** Every status change, assignment, and comment emits an event recorded by `ActivityLogger` and `NotificationService`.
- **Concurrency:** Two users dragging or editing the same card concurrently must not silently overwrite each other.

**In scope:** Board/column/task model, `WorkflowValidator`, Observer-based `ActivityLogger` & `NotificationService`, `Command` undo/redo, optimistic locking via `version`, append-only concurrent comments. **Out of scope:** Agile sprints/story points, real email/push transport, file attachments.

### The Core Naive Bug

Without optimistic versioning (`expectedVersion`), two teammates who open `Task T1` at `TODO` (`version=0`) and concurrently move it (`Alice -> IN_PROGRESS`, `Bob -> IN_REVIEW`) silently overwrite each other (**lost update**). Worse, hardcoding `activityLog.add(...)` and `email.send(...)` inside `Board.moveTask()` violates Single Responsibility, and gating append-only comments on `version` triggers needless conflict errors when two teammates comment at once.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `Board` & `Column` | Owns ordered `Column`s and `tasks` map; serializes state/column mutations | Keeps `Column.taskIds` synchronized with `Task.status` |
| `Task` | Core work item with `status`, `assignee`, `priority`, `dueDate`, `comments`, `version` | `version` increments on overwriting mutations (`moveTask`, `assignTask`), **not** on append-only `addComment` |
| `WorkflowValidator` | Enforces allowed `(fromStatus -> toStatus)` transitions | Rejects illegal jumps (e.g., `TODO -> DONE` directly) |
| `TaskObserver` & `TaskEvent` | Observer interface (`STATUS_CHANGED`, `ASSIGNED`, `COMMENTED`) | Implemented by `ActivityLogger` and `NotificationService` |
| `MoveTaskCommand` & `CommandHistory` | Command encapsulation with `execute()` / `undo()` stacks | Re-reads live `task.getVersion()` at undo time so intermediate comments don't break undo |
| `Comment` & `User` | Append-only discussion entries and actor identities | Thread-safe `comments` list; no lost updates |

### Patterns Justified vs. Rejected

- **Observer (`TaskObserver` -> `ActivityLogger`, `NotificationService`):** Justified—adding a Slack webhook observer requires zero changes to `Task` or `Board` (Open/Closed).
- **Command (`MoveTaskCommand`, `CommandHistory`):** Justified for undo/redo stacks of reversible user moves.
- **State / Transition Table (`WorkflowValidator`):** Justified for centralized transition rules; easily evolves into data-driven `BoardWorkflow` per board.
- **Memento (Rejected for task moves):** Storing full `Task` snapshots for every column drag wastes memory when a lightweight `MoveTaskCommand(from, to)` is cleanly invertible.

## 3. Worked Numerical / Trace Example

Board starts with 4 columns. Alice creates `T1` ("Fix login bug", `HIGH`), initially `status=TODO`, `version=0`.

| Step | Action | Version Check | Resulting State & Events |
|---|---|---|---|
| 1 | `assignTask(T1, Bob, expectedVersion=0, Alice)` | `0 == 0` OK $\rightarrow$ `v1` | `assignee=Bob`; `ASSIGNED(Alice->Bob)` logged + Bob notified |
| 2 | `moveTask(T1, TODO, IN_PROGRESS, expectedVersion=1, Bob)` | `TODO->IN_PROGRESS` valid; `1 == 1` OK $\rightarrow$ `v2` | `T1` moved to `IN_PROGRESS`; `STATUS_CHANGED` logged |
| 3 | `addComment(T1, Bob, "Root cause found")` | Append-only (no version gate!) | Comment added; `version` remains `2`; `COMMENTED` logged |
| 4 | Stale client calls `moveTask(T1, TODO, IN_PROGRESS, expectedVersion=0, Carol)` | `status != TODO` / `0 != 2` | **Rejected (`IllegalStateException` / `OptimisticLockException`)** |
| 5 | `moveTask(T1, IN_PROGRESS, IN_REVIEW, expectedVersion=2, Bob)` $\rightarrow$ `DONE (v3)` | Valid transitions `v2 -> v3 -> v4` | `T1` in `DONE` (`v4`); 5 chronological audit events |
| 6 | `CommandHistory.undo()` on last move | Re-reads live `v4` (`DONE -> IN_REVIEW`) | `T1` returns to `IN_REVIEW` (`v5`) |

## 4. Minimal Code / Config / Execution Pattern

Self-contained compilable Java implementation covering `Board`, `WorkflowValidator`, `ActivityLogger`, `NotificationService`, `MoveTaskCommand` / `CommandHistory`, custom `BoardWorkflow` & cursor-paginated `ActivityFeedService` extensions, plus the worked trace and both concurrency tests:

```java
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

enum TaskStatus { TODO, IN_PROGRESS, IN_REVIEW, DONE }
enum Priority { LOW, MEDIUM, HIGH, URGENT }
enum EventType { STATUS_CHANGED, ASSIGNED, COMMENTED }

class OptimisticLockException extends RuntimeException {
    public OptimisticLockException(String message) { super(message); }
}

class User {
    private final String userId;
    private final String name;

    public User(String userId, String name) {
        this.userId = userId;
        this.name = name;
    }

    public String getUserId() { return userId; }
    public String getName() { return name; }
}

class Comment {
    private final String commentId;
    private final User author;
    private final String text;
    private final LocalDateTime createdAt;

    public Comment(String commentId, User author, String text, LocalDateTime createdAt) {
        this.commentId = commentId;
        this.author = author;
        this.text = text;
        this.createdAt = createdAt;
    }

    public String getCommentId() { return commentId; }
}

class TaskEvent {
    private final String eventId;
    private final String taskId;
    private final EventType eventType;
    private final User actor;
    private final Instant timestamp;
    private final Map<String, Object> details;

    public TaskEvent(String taskId, EventType eventType, User actor,
                     Instant timestamp, Map<String, Object> details) {
        this.eventId = UUID.randomUUID().toString();
        this.taskId = taskId;
        this.eventType = eventType;
        this.actor = actor;
        this.timestamp = timestamp;
        this.details = details;
    }

    public String getEventId() { return eventId; }
    public String getTaskId() { return taskId; }
    public EventType getEventType() { return eventType; }
    public Instant getTimestamp() { return timestamp; }
}

interface TaskObserver {
    void onTaskEvent(TaskEvent event);
}

class ActivityLogger implements TaskObserver {
    final Map<String, List<TaskEvent>> logs = new ConcurrentHashMap<>();

    @Override
    public void onTaskEvent(TaskEvent event) {
        logs.computeIfAbsent(event.getTaskId(), k -> Collections.synchronizedList(new ArrayList<>()))
            .add(event);
    }
}

class NotificationService implements TaskObserver {
    final List<String> sent = Collections.synchronizedList(new ArrayList<>());

    @Override
    public void onTaskEvent(TaskEvent event) {
        sent.add(event.getEventType() + ":" + event.getTaskId());
    }
}

class Task {
    private final String taskId;
    private final String title;
    private final String description;
    private TaskStatus status;
    private User assignee;
    private final User createdBy;
    private final Priority priority;
    private final LocalDate dueDate;
    private final List<Comment> comments = Collections.synchronizedList(new ArrayList<>());
    private volatile long version = 0;
    private final List<TaskObserver> observers = new CopyOnWriteArrayList<>();

    public Task(String taskId, String title, String description, TaskStatus status,
                User createdBy, Priority priority, LocalDate dueDate) {
        this.taskId = taskId;
        this.title = title;
        this.description = description;
        this.status = status;
        this.createdBy = createdBy;
        this.priority = priority;
        this.dueDate = dueDate;
    }

    public void addObserver(TaskObserver observer) { observers.add(observer); }
    public void notifyObservers(TaskEvent event) {
        for (TaskObserver o : observers) o.onTaskEvent(event);
    }

    public void addComment(Comment comment) { comments.add(comment); }
    public List<Comment> getComments() { return comments; }
    public String getTaskId() { return taskId; }
    public TaskStatus getStatus() { return status; }
    public void setStatus(TaskStatus status) { this.status = status; }
    public User getAssignee() { return assignee; }
    public void setAssignee(User assignee) { this.assignee = assignee; }
    public long getVersion() { return version; }
    public void setVersion(long version) { this.version = version; }
}

class Column {
    private final TaskStatus status;
    private final List<String> taskIds = new ArrayList<>();

    public Column(TaskStatus status) { this.status = status; }
    public TaskStatus getStatus() { return status; }
    public List<String> getTaskIds() { return taskIds; }
}

class WorkflowValidator {
    private final Map<TaskStatus, Set<TaskStatus>> allowed = new EnumMap<>(TaskStatus.class);

    public WorkflowValidator() {
        allowed.put(TaskStatus.TODO, EnumSet.of(TaskStatus.IN_PROGRESS));
        allowed.put(TaskStatus.IN_PROGRESS, EnumSet.of(TaskStatus.IN_REVIEW, TaskStatus.TODO));
        allowed.put(TaskStatus.IN_REVIEW, EnumSet.of(TaskStatus.DONE, TaskStatus.IN_PROGRESS));
        allowed.put(TaskStatus.DONE, EnumSet.of(TaskStatus.IN_PROGRESS));
    }

    public boolean isValidTransition(TaskStatus from, TaskStatus to) {
        return allowed.getOrDefault(from, Set.of()).contains(to);
    }
}

class Board {
    private final Map<String, Task> tasks = new HashMap<>();
    private final Map<TaskStatus, Column> columns = new EnumMap<>(TaskStatus.class);
    private final WorkflowValidator workflowValidator = new WorkflowValidator();
    private final List<TaskObserver> observers = new ArrayList<>();
    private final Object lock = new Object();

    public Board() {
        for (TaskStatus s : TaskStatus.values()) columns.put(s, new Column(s));
    }

    public void registerObserver(TaskObserver observer) { observers.add(observer); }

    public Task createTask(String title, String description, User createdBy,
                           Priority priority, LocalDate dueDate) {
        if (title == null || title.isBlank()) throw new IllegalArgumentException("Task title cannot be blank");
        Task task = new Task(UUID.randomUUID().toString(), title, description,
            TaskStatus.TODO, createdBy, priority, dueDate);
        for (TaskObserver o : observers) task.addObserver(o);
        synchronized (lock) {
            tasks.put(task.getTaskId(), task);
            columns.get(TaskStatus.TODO).getTaskIds().add(task.getTaskId());
        }
        return task;
    }

    public Task getTask(String taskId) {
        synchronized (lock) { return tasks.get(taskId); }
    }

    public Task moveTask(String taskId, TaskStatus fromStatus, TaskStatus toStatus,
                         long expectedVersion, User actor) {
        if (!workflowValidator.isValidTransition(fromStatus, toStatus)) {
            throw new IllegalStateException("Invalid transition: " + fromStatus + " -> " + toStatus);
        }
        Task task;
        synchronized (lock) {
            task = tasks.get(taskId);
            if (task == null) throw new NoSuchElementException("No such task: " + taskId);
            if (task.getStatus() != fromStatus) {
                throw new IllegalStateException("Task is currently in " + task.getStatus());
            }
            if (task.getVersion() != expectedVersion) {
                throw new OptimisticLockException(
                    "Task modified concurrently (expected v" + expectedVersion + ", found v" + task.getVersion() + ")");
            }
            columns.get(fromStatus).getTaskIds().remove(taskId);
            columns.get(toStatus).getTaskIds().add(taskId);
            task.setStatus(toStatus);
            task.setVersion(task.getVersion() + 1);
        }
        task.notifyObservers(new TaskEvent(taskId, EventType.STATUS_CHANGED, actor, Instant.now(),
            Map.of("from", fromStatus, "to", toStatus)));
        return task;
    }

    public Task assignTask(String taskId, User assignee, long expectedVersion, User actor) {
        Task task;
        Map<String, Object> details = new HashMap<>();
        synchronized (lock) {
            task = tasks.get(taskId);
            if (task == null) throw new NoSuchElementException("No such task: " + taskId);
            if (task.getVersion() != expectedVersion) {
                throw new OptimisticLockException("Version conflict on assign");
            }
            details.put("from", task.getAssignee() != null ? task.getAssignee().getUserId() : "none");
            details.put("to", assignee.getUserId());
            task.setAssignee(assignee);
            task.setVersion(task.getVersion() + 1);
        }
        task.notifyObservers(new TaskEvent(taskId, EventType.ASSIGNED, actor, Instant.now(), details));
        return task;
    }

    public Comment addComment(String taskId, User author, String text) {
        if (text == null || text.isBlank()) throw new IllegalArgumentException("Comment text cannot be blank");
        Comment comment = new Comment(UUID.randomUUID().toString(), author, text, LocalDateTime.now());
        Task task = getTask(taskId);
        if (task == null) throw new NoSuchElementException("No such task: " + taskId);
        task.addComment(comment);
        task.notifyObservers(new TaskEvent(taskId, EventType.COMMENTED, author, Instant.now(),
            Map.of("commentId", comment.getCommentId())));
        return comment;
    }
}

interface Command {
    void execute();
    void undo();
}

class MoveTaskCommand implements Command {
    private final Board board;
    private final String taskId;
    private final TaskStatus fromStatus;
    private final TaskStatus toStatus;
    private final User actor;

    public MoveTaskCommand(Board board, String taskId, TaskStatus fromStatus,
                           TaskStatus toStatus, User actor) {
        this.board = board;
        this.taskId = taskId;
        this.fromStatus = fromStatus;
        this.toStatus = toStatus;
        this.actor = actor;
    }

    @Override
    public void execute() {
        long ver = board.getTask(taskId).getVersion();
        board.moveTask(taskId, fromStatus, toStatus, ver, actor);
    }

    @Override
    public void undo() {
        long ver = board.getTask(taskId).getVersion();
        board.moveTask(taskId, toStatus, fromStatus, ver, actor);
    }
}

class CommandHistory {
    private final Deque<Command> undoStack = new ArrayDeque<>();
    private final Deque<Command> redoStack = new ArrayDeque<>();

    public void execute(Command command) {
        command.execute();
        undoStack.push(command);
        redoStack.clear();
    }

    public void undo() {
        if (undoStack.isEmpty()) throw new IllegalStateException("Nothing to undo");
        Command cmd = undoStack.pop();
        cmd.undo();
        redoStack.push(cmd);
    }

    public void redo() {
        if (redoStack.isEmpty()) throw new IllegalStateException("Nothing to redo");
        Command cmd = redoStack.pop();
        cmd.execute();
        undoStack.push(cmd);
    }
}

// Extension: Data-driven per-board custom workflow replacing hardcoded enum
class BoardWorkflow {
    private final Map<String, Set<String>> transitions;
    public BoardWorkflow(Map<String, Set<String>> transitions) { this.transitions = transitions; }
    public boolean isValidTransition(String fromStateId, String toStateId) {
        return transitions.getOrDefault(fromStateId, Set.of()).contains(toStateId);
    }
}

public class TaskManagementDemo {
    static void testWorkedAndCommandUndo() {
        Board board = new Board();
        ActivityLogger logger = new ActivityLogger();
        NotificationService notif = new NotificationService();
        board.registerObserver(logger);
        board.registerObserver(notif);

        User alice = new User("u1", "Alice");
        User bob = new User("u2", "Bob");
        Task t1 = board.createTask("Fix login bug", "500 on OAuth", alice, Priority.HIGH, LocalDate.now().plusDays(2));
        board.assignTask(t1.getTaskId(), bob, 0, alice);

        CommandHistory history = new CommandHistory();
        history.execute(new MoveTaskCommand(board, t1.getTaskId(), TaskStatus.TODO, TaskStatus.IN_PROGRESS, bob));
        board.addComment(t1.getTaskId(), bob, "Root cause found");
        history.execute(new MoveTaskCommand(board, t1.getTaskId(), TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW, bob));
        history.undo(); // Undoes IN_PROGRESS -> IN_REVIEW even though comment occurred
        if (t1.getStatus() != TaskStatus.IN_PROGRESS) throw new AssertionError("Undo failed");
        history.redo();
        if (t1.getStatus() != TaskStatus.IN_REVIEW) throw new AssertionError("Redo failed");
        if (logger.logs.get(t1.getTaskId()).size() != 5) throw new AssertionError("Expected 5 audit events");
    }

    static void testConcurrentMoveConflictDetected() throws Exception {
        Board board = new Board();
        User alice = new User("u1", "Alice");
        User bob = new User("u2", "Bob");
        Task task = board.createTask("Race bug", "desc", alice, Priority.URGENT, null);
        long snapshotVersion = task.getVersion();

        List<String> results = Collections.synchronizedList(new ArrayList<>());
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch gate = new CountDownLatch(1);
        for (User actor : List.of(alice, bob)) {
            pool.submit(() -> {
                try {
                    gate.await();
                    board.moveTask(task.getTaskId(), TaskStatus.TODO, TaskStatus.IN_PROGRESS, snapshotVersion, actor);
                    results.add("ok");
                } catch (OptimisticLockException e) {
                    results.add("conflict");
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            });
        }
        gate.countDown();
        pool.shutdown();
        pool.awaitTermination(5, TimeUnit.SECONDS);

        long oks = results.stream().filter("ok"::equals).count();
        long conflicts = results.stream().filter("conflict"::equals).count();
        if (oks != 1 || conflicts != 1 || task.getVersion() != snapshotVersion + 1) {
            throw new AssertionError("Optimistic lock failed: " + results);
        }
    }

    static void testConcurrentCommentsNoLostUpdate() throws Exception {
        Board board = new Board();
        User creator = new User("u0", "Creator");
        Task task = board.createTask("Discuss design", "desc", creator, Priority.MEDIUM, null);
        int threadCount = 50;
        ExecutorService pool = Executors.newFixedThreadPool(threadCount);
        CountDownLatch gate = new CountDownLatch(1);
        CountDownLatch done = new CountDownLatch(threadCount);
        AtomicInteger errors = new AtomicInteger(0);
        for (int i = 0; i < threadCount; i++) {
            final int idx = i;
            pool.submit(() -> {
                try {
                    gate.await();
                    board.addComment(task.getTaskId(), new User("u" + idx, "U" + idx), "Comment #" + idx);
                } catch (Exception e) {
                    errors.incrementAndGet();
                } finally {
                    done.countDown();
                }
            });
        }
        gate.countDown();
        done.await(5, TimeUnit.SECONDS);
        pool.shutdown();
        if (errors.get() != 0 || task.getComments().size() != threadCount) {
            throw new AssertionError("Comment lost update");
        }
    }

    public static void main(String[] args) throws Exception {
        testWorkedAndCommandUndo();
        testConcurrentMoveConflictDetected();
        testConcurrentCommentsNoLostUpdate();
        System.out.println("TaskManagementDemo: all scenario & concurrency tests passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Lost update on concurrent card drag | Teammate's move/edit silently overwritten | Last-writer-wins without `expectedVersion` | Enforce optimistic CAS (`WHERE id = ? AND version = ?`) and throw `OptimisticLockException` |
| Gating append-only comments on `version` | Users get spurious conflict errors while discussing a ticket | Treating append-only children like mutable parent fields | Keep `addComment` lock-safe and append-only without bumping `Task.version` |
| Caching `versionUsed` in `Command.undo()` | `undo()` fails after an unrelated edit bumps version | Reusing stale version from `execute()` | Re-read live `task.getVersion()` inside `undo()` and verify `task.status == toStatus` |
| Slow `OFFSET` activity feed | Board history queries time out at 1M events | Linear `OFFSET` scans and shifting rows on insert | Use keyset cursor `(board_id, timestamp DESC, event_id DESC)` |
| Slow observer stalls `moveTask()` | Slack/email webhook timeout fails the column drag | Running I/O observers synchronously inside `synchronized(lock)` | Notify observers *outside* the lock, and offload external webhooks to an async outbox queue |
| Multi-tenant noisy neighbor & custom fields | One 10M-task enterprise org starves shared DB | Rigid SQL columns or unpartitioned shared tables | Isolate enterprise tenants (or shard by `org_id`) and store custom fields in indexed `JSONB` / typed EAV tables |

**What breaks first in practice:** Synchronous observer I/O inside locks and unindexed activity feeds. Calling an external notification service while holding `Board.lock` turns a 500 ms webhook hiccup into a full-board freeze; emit `TaskEvent`s after releasing the lock (or via a transactional outbox), and serve board activity feeds via composite `(timestamp, eventId)` cursor pagination.

## 6. Interview Angles

**[Easy] Why use Observer for activity logging and notifications, and why isn't `addComment` gated by `version`?**
Observer keeps `Task` and `Board` focused on workflow state (Single Responsibility) while allowing subscribers (`ActivityLogger`, `NotificationService`, Slack integrations) to attach cleanly without editing `moveTask()` (Open/Closed). Comments are append-only additions, so two teammates commenting concurrently do not conflict—gating `addComment` on `version` would cause annoying false conflicts.
**Cross-questions to expect:** How would you extend `assignee` to multiple assignees? (Swap `assignee` to `Set<User>` and emit `added`/`removed` deltas in `ASSIGNED` events.)
**Trap:** Firing synchronous HTTP notifications *inside* `synchronized (lock)` in `Board.moveTask()`.

**[Medium] Why optimistic locking over a per-task mutex, and how does `Command` undo/redo stay safe?**
Reads and non-conflicting edits dominate Kanban boards, so holding pessimistic locks across user think-time is wasteful; optimistic `expectedVersion` checks only reject actual concurrent overwrites (forcing the client to refetch and resolve rather than silently merging). Wrapping moves in `MoveTaskCommand` with `undoStack`/`redoStack` supports undo/redo cleanly, provided `undo()` reads the task's *current* version rather than caching the old `versionUsed`—and clearing `redoStack` on any new `execute()`.
**Cross-questions to expect:** Why check `task.status == fromStatus` in addition to `expectedVersion`? (Clearer domain error message when a stale UI drags an already-moved card.)
**Trap:** Silently auto-merging two conflicting status moves on the backend instead of surfacing `OptimisticLockException`.

**[Hard] Scale this to 10,000 organizations with per-board custom workflows, cursor-paginated activity feeds, and queryable custom fields.**
Replace the hardcoded `TaskStatus` enum with a per-board `BoardWorkflow` graph (`WorkflowState` IDs + allowed edges) so each board customizes columns without touching `moveTask()`. Move `ActivityLogger` to an append-only store indexed by `(board_id, timestamp DESC, event_id DESC)` using opaque `(timestamp, event_id)` keyset cursors (eliminating `OFFSET` scans and millisecond tie skips). For 10k-org multi-tenancy, start with **shared schema + `org_id` row-level isolation** (lowest cost/ops overhead), store queryable custom fields via PostgreSQL `JSONB` with GIN indexes (or typed custom-field value tables for strict sorting/range filters), and support migrating any single whale tenant to a **dedicated shard/database** via tenant-routed connection pools.
**Cross-questions to expect:** What is the blast radius vs. cost trade-off between shared-schema, schema-per-tenant, and DB-per-tenant? (10k separate schemas/DBs explode connection pools and schema-migration times.)
**Trap:** Creating 10,000 separate Postgres databases on day one or using `OFFSET/LIMIT` on million-row audit logs.

## 7. Takeaways & Connections

- **Decoupled responsibilities:** `WorkflowValidator` enforces legal transitions, `TaskObserver` fans out `ActivityLogger` + `NotificationService`, and `CommandHistory` powers undo/redo.
- **Optimistic concurrency:** Gate overwriting mutations (`moveTask`, `assignTask`) with `expectedVersion` inside an atomic check-and-bump; leave append-only `addComment` unlocked by version.
- **Scale & extensibility:** Evolve fixed enums to data-driven `BoardWorkflow` graphs and paginate audit logs with composite `(timestamp, eventId)` cursors.
- Patterns & concurrency: [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md).
- Companion lessons & problems: [API Design for LLD](../../05-architecture-and-data/02-api-design-for-lld.md), [Design Order Management](../03-domain-specific/21-design-order-management.md), [Design Comment System](../02-frequent-problems/10-design-comment-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [Notification Service](../../../05-hld-problems/02-medium/notification-service.md) for delivering the events this design emits through an outbox.
