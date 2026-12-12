---
module: "System Design / Low-Level Design"
topic: "Single Responsibility Principle"
subtopic: "Reasons to change, cohesion, god-class decomposition, orchestrators"
prerequisites: ["../01-oop-fundamentals/four-pillars.md"]
difficulty: "beginner"
tags: ["lld", "solid", "srp", "cohesion", "refactoring"]
status: "unread"
---

# Single Responsibility Principle (SRP)

```mermaid
flowchart LR
    A["Employee (god class)"] -->|"split by actor"| B["Employee (data)"]
    A --> C["SalaryCalculator (HR)"]
    A --> D["EmployeeRepository (DBA)"]
    A --> E["EmployeeReportGenerator (Product)"]
    F["LoginController (orchestrator)"] --> G["AuthenticationService"]
    F --> H["SessionManager"]
    F --> I["AuditLogger"]
```

## 1. The Problem & Intuition

The [four pillars of OOP](../01-oop-fundamentals/four-pillars.md) tell you how to build a class; SRP tells you where to stop adding to it. Picture an `Employee` class with `setName()`, `setSalary()`, `calculateBonus()`, `save()` and `generateReport()`. The DBA team changes the schema, the reporting team changes the output format, and HR changes the bonus rule. All three requests land in the same file. Every change forces a recompile of a class imported everywhere, every bug in the bonus code puts persistence and reporting at risk during testing, and two engineers working on database logic and bonus logic collide in merge conflicts. Testing the bonus rule requires a class that also knows how to reach a database.

The mental model is a kitchen: a chef who also takes orders, runs the till and cooks is a single point of failure for three jobs. Splitting the jobs does not make any one job easier, but it makes a change to one job unable to break the others.

The rule is not "a class does one thing" in a vague sense. It is about **who asks for changes**. A reason to change maps to a stakeholder or concern: HR owns salary logic, the DBA owns persistence, Product owns report layout. If two different stakeholders can request edits that land in the same class, that class violates SRP.

## 2. First-Principles Mechanics

**Statement.** A class should have one, and only one, reason to change. Equivalently, it should be responsible to one actor. SRP is the practical face of **high cohesion** (the methods of a class are tightly related and use the same fields) and it produces **low coupling** (a schema change no longer touches payroll code).

**Diagnostic questions:**

1. What is this class's one job, in one sentence? If the sentence needs "and", it is doing too much.
2. If X changes (DB schema, UI, business rule, third-party API), does this class need to change? Test with several different X.
3. Does its unit test need four or more unrelated mocks?
4. Is the name vague (`Manager`, `Handler`, `Utils`) or does it contain "And" (`ReportAndPrinter`)?

SRP does not mean one method per class. Methods that change together for the same reason belong together. It also does not remove coordination: an **orchestrator** (controller/use case) may call several single-purpose collaborators; it has exactly one responsibility, namely sequencing the use case.

| Aspect | Violation (god class) | Compliant (split by actor) |
|---|---|---|
| Reasons to change | 3-4 (DB, HR, Product, UI) | 1 per class |
| Test setup | Real or mocked DB needed even for bonus math | Pure function of `Employee`, no mocks |
| Merge conflicts | High (everyone edits one file) | Low (teams own separate files) |
| Reuse | Cannot reuse bonus logic without persistence | `SalaryCalculator` reusable anywhere |
| Failure blast radius | Whole class and all importers | One collaborator |
| Risk | Rigid, fragile | Over-splitting into trivial classes |

Common violation shapes and fixes:

| Violation | Symptom | Fix |
|---|---|---|
| God class | One class with 20+ methods | Split by responsibility domain |
| Utility dumping ground | `Utils.java` with unrelated methods | Group into cohesive `StringUtils`, `DateUtils`, or move methods to owners |
| Mixed persistence and logic | `save()` on a domain object | Extract a `Repository` |
| Fat controller | 100-line controller method of business rules | Extract a `Service` |

## 3. Worked Numerical / Trace Example

Count reasons to change for the original `Employee`:

| Method | Actor who requests changes |
|---|---|
| `setName`, `setSalary` | Domain owner (data shape) |
| `calculateBonus` | HR |
| `save` | DBA |
| `generateReport` | Product / Reporting |

That is 4 reasons to change in 1 class. Now trace three feature requests before and after the split.

| Request | Classes touched before | Classes touched after |
|---|---|---|
| Add `calculateTax()` at 20% | 1 (`Employee`, retest save and report too) | 1 (`SalaryCalculator`) |
| Change schema to add a column | 1 (`Employee`) | 1 (`EmployeeRepository`) |
| Add PDF report | 1 (`Employee`) | 1 (`EmployeeReportGenerator`) |

The raw count of classes touched is the same (1), which is the honest point: the gain is not fewer edits but a smaller blast radius. Before the split, each of the 3 edits re-opened a class carrying 4 concerns, so every edit needed regression tests across all 4. After the split, each edit re-opens a class with 1 concern, so regression scope drops from 4 concerns to 1 per change (a 75% reduction in re-verified concerns). Test doubles: before, testing `calculateBonus` needs a database stub because the class cannot be instantiated cleanly (1 double); after, `SalaryCalculator` takes an `Employee` value and needs 0 doubles.

For the login example, the god `User` had 4 reasons to change (password hashing, session storage, logging, email). After the split there are 5 single-purpose classes plus a `LoginController` whose single job is sequencing: authenticate, then create session, log, notify on success, or log the failure.

## 4. Minimal Code / Config / Execution Pattern

Violation: one class with four responsibilities.

```java
class Employee {
    private String name;
    private double salary;

    // Responsibility 1: Employee data management
    public void setName(String name) {
        this.name = name;
    }

    public void setSalary(double salary) {
        this.salary = salary;
    }

    // Responsibility 2: Salary calculation (business logic)
    public double calculateBonus() {
        return salary * 0.1;
    }

    // Responsibility 3: Database operations
    public void save() {
        Database.execute("INSERT INTO employees VALUES (?, ?)", name, salary);
    }

    // Responsibility 4: Report generation
    public String generateReport() {
        return "Employee: " + name + ", Salary: $" + salary;
    }
}
```

Compliant: one class per reason to change.

```java
// Responsibility 1: Employee data (just data, no logic)
class Employee {
    private final String name;
    private final double salary;

    public Employee(String name, double salary) {
        this.name = name;
        this.salary = salary;
    }

    public String getName() { return name; }
    public double getSalary() { return salary; }
}


// Responsibility 2: Salary calculation
class SalaryCalculator {
    public double calculateBonus(Employee employee) {
        return employee.getSalary() * 0.1;
    }

    public double calculateTax(Employee employee) {
        return employee.getSalary() * 0.2;
    }
}


// Responsibility 3: Database operations
class EmployeeRepository {
    public void save(Employee employee) {
        Database.execute(
            "INSERT INTO employees VALUES (?, ?)",
            employee.getName(),
            employee.getSalary()
        );
    }

    public Employee findById(int id) {
        // Query database and return Employee
        return null;
    }
}


// Responsibility 4: Report generation
class EmployeeReportGenerator {
    public String generateReport(Employee employee) {
        return "Employee: " + employee.getName() + ", Salary: $" + employee.getSalary();
    }

    public void generatePdf(Employee employee) {
        // Generate PDF report
    }
}
```

Real-world version: a `User` god class that logs in, creates sessions, logs and emails.

```java
class User {
    private String username;
    private String password;

    public User(String username, String password) {
        this.username = username;
        this.password = password;
    }

    public void setPassword(String password) {
        this.password = password;
    }

    // Authentication logic
    public boolean login(String inputPassword) {
        return BCrypt.checkpw(inputPassword, password);
    }

    // Session management
    public void createSession() {
        SessionManager.create(username);
    }

    // Logging
    public void logLogin() {
        Logger.info("User " + username + " logged in");
    }

    // Email notification
    public void sendLoginEmail() {
        EmailService.send(username + "@example.com", "Login detected");
    }
}
```

Separated responsibilities with a single coordinator:

```java
// 1. Data model
class User {
    private final String username;
    private final String hashedPassword;

    public User(String username, String hashedPassword) {
        this.username = username;
        this.hashedPassword = hashedPassword;
    }

    public String getUsername() { return username; }
    public String getHashedPassword() { return hashedPassword; }
}


// 2. Authentication logic
class AuthenticationService {
    public boolean authenticate(User user, String inputPassword) {
        return BCrypt.checkpw(inputPassword, user.getHashedPassword());
    }
}


// 3. Session management
class SessionManager {
    public void createSession(User user) {
        // Create session
    }

    public void invalidateSession(String sessionId) {
        // Remove session
    }
}


// 4. Audit logging
class AuditLogger {
    public void logLoginAttempt(User user, boolean success) {
        String status = success ? "successful" : "failed";
        Logger.info("Login " + status + " for user: " + user.getUsername());
    }
}


// 5. Notification service
class NotificationService {
    public void sendLoginNotification(User user) {
        EmailService.send(user.getUsername() + "@example.com", "New login detected");
    }
}


// 6. Orchestration in a controller (one coordinator, not one God)
class LoginController {
    private final AuthenticationService authService;
    private final SessionManager sessionManager;
    private final AuditLogger auditLogger;
    private final NotificationService notificationService;
    private final UserRepository userRepository;

    public LoginController(
        UserRepository userRepository,
        AuthenticationService authService,
        SessionManager sessionManager,
        AuditLogger auditLogger,
        NotificationService notificationService
    ) {
        this.userRepository = userRepository;
        this.authService = authService;
        this.sessionManager = sessionManager;
        this.auditLogger = auditLogger;
        this.notificationService = notificationService;
    }

    public void login(String username, String password) {
        User user = userRepository.findByUsername(username);

        if (authService.authenticate(user, password)) {
            sessionManager.createSession(user);
            auditLogger.logLoginAttempt(user, true);
            notificationService.sendLoginNotification(user);
        } else {
            auditLogger.logLoginAttempt(user, false);
        }
    }
}
```

A compact Python equivalent of the Employee split:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Employee:
    name: str
    salary: float


class SalaryCalculator:
    def bonus(self, e: Employee) -> float:
        return e.salary * 0.1

    def tax(self, e: Employee) -> float:
        return e.salary * 0.2


class EmployeeRepository:
    def __init__(self, db):
        self._db = db

    def save(self, e: Employee) -> None:
        self._db.execute("INSERT INTO employees VALUES (?, ?)", (e.name, e.salary))


class EmployeeReport:
    def render(self, e: Employee) -> str:
        return f"Employee: {e.name}, Salary: ${e.salary}"
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| God class | 20+ methods, every sprint touches it | Responsibilities added by convenience | Split by actor/reason to change |
| Class explosion | 50 single-method classes, navigation pain | Applying SRP per method instead of per reason | Merge classes that change together |
| Anemic orchestrator hides logic | Controller grows business rules again | Coordinator absorbs rules | Keep controller to sequencing; push rules to services |
| Shotgun surgery | One feature edits 6 files | Split along technical layers, not actors | Group by reason to change |
| Premature split | Classes with one caller and no change history | Speculative design | Split when two concerns change at different rates |

What breaks first in practice is not the god class, it is over-correction: teams read SRP as "one method per class" and end up with a maze of tiny classes where a single feature spans many files. The reliable heuristic is to split only when two concerns demonstrably change at different rates or for different stakeholders, and to leave things together when they always change as a unit.

## 6. Interview Angles

**[Easy] Explain SRP with an example.**
A class should have one reason to change. A `User` class that authenticates, writes to the database and sends email has three; split it into `AuthenticationService`, `UserRepository` and `NotificationService`, each owned by a different concern.

**Cross-questions to expect:** How do you tell what a "reason to change" is? How does SRP relate to cohesion? What name smells signal a violation?

**Trap:** Answering "a class should do only one thing". The precise wording is one reason to change (one actor), not one method.

**[Medium] How do you balance SRP against having too many classes?**
Group methods that change together for the same reason. Split only when two concerns change at different rates or are owned by different stakeholders. Fifty single-method classes is a worse design than one cohesive class.

**Cross-questions to expect:** Where would you put the orchestration? Is a `Manager` class ever acceptable? How do you refactor a god class incrementally?

**Trap:** Saying the controller is exempt. A controller that contains business rules is itself a violation.

**[Hard] SRP vs separation of concerns: what is the difference, and how does SRP enable the other SOLID principles?**
Separation of concerns is the broad architectural idea of dividing a system by concern; SRP is its class-level, change-driven form keyed to actors. SRP shrinks classes, which makes them easier to extend without modification (OCP), naturally yields small interfaces (ISP), and makes each unit easy to hide behind an abstraction (DIP).

**Cross-questions to expect:** Design a logger that formats, persists and alerts: where are the seams? Can an entity have behavior and still obey SRP? How would you detect violations with metrics?

**Trap:** Moving `save()` to a repository but leaving the repository to also format reports; the split must follow actors, not file names.

## 7. Takeaways & Connections

- One reason to change means one actor, not one method.
- SRP raises cohesion, lowers coupling, shrinks the blast radius of change and the number of test doubles.
- Orchestrators are fine if they only sequence; over-splitting is the common failure.
- Next: [Open/Closed Principle](02-open-closed.md), then [Liskov Substitution](03-liskov-substitution.md), [Interface Segregation](04-interface-segregation.md), and [Dependency Inversion](05-dependency-inversion.md).
- Foundations: [Four pillars](../01-oop-fundamentals/four-pillars.md), [OOP principles](../01-oop-fundamentals/principles.md).
- Method: [Nouns to classes](../00-methodology/02-nouns-to-classes.md) and [Problem decomposition](../00-methodology/01-problem-decomposition.md).
- Patterns that embody SRP: [Facade](../03-design-patterns/02-structural/facade-pattern.md) as a thin coordinator over single-purpose collaborators, [Strategy](../03-design-patterns/03-behavioral/strategy-pattern.md) to lift one varying rule out of a class, and [Observer](../03-design-patterns/03-behavioral/observer-pattern.md) to move side effects such as email and audit out of the login path.
- Interview framework: [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
- Applied in: [Parking Lot](../06-problems/01-core-problems/01-design-parking-lot.md), [Vending Machine](../06-problems/01-core-problems/04-design-vending-machine.md), [Splitwise](../06-problems/01-core-problems/05-design-splitwise.md), [BookMyShow](../06-problems/02-frequent-problems/06-design-bookmyshow.md).
