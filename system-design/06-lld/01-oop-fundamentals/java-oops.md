---
module: "System Design / Low-Level Design"
topic: "Java OOP Mechanics"
subtopic: "Class anatomy, constructors, this, static, access modifiers, String identity, arrays, overloading, interfaces and abstract classes"
prerequisites: ["introduction.md", "four-pillars.md"]
difficulty: "beginner"
tags: ["lld", "java", "constructors", "static", "access-modifiers", "strings", "interfaces"]
status: "unread"
---

# Java OOP Mechanics

```mermaid
flowchart LR
    A["new Student(#quot;Alice#quot;)"] --> B["Heap: allocate object (fields zeroed)"]
    B --> C["Constructor runs (this = new object)"]
    C --> D["Reference stored in variable (stack)"]
    D -->|"s.introduce()"| E["Instance method (uses this)"]
    F["static members (class level)"] -.->|"one copy shared"| E
```

This lesson covers the Java-specific mechanics behind the concepts in [four-pillars.md](four-pillars.md): how an object is built, where state lives, who can see it, and the gotchas that appear in interview code.

## 1. The Problem & Intuition

Knowing "encapsulation hides state" is not enough when you must write the class in 20 minutes on a whiteboard. The same handful of Java mechanics cause most bugs: a field that every instance accidentally shares (`static`), a string compared with `==` that works in one test and fails in another, a constructor that silently disappears when you add a second one, a subclass that cannot see a field because of its modifier, and a loop that throws `ArrayIndexOutOfBoundsException` on index `length`.

Mental model: the class is the recipe, the object is the cake on the table, a variable is a remote control pointing at the cake (a reference), and `static` is the kitchen's single shared notice board that every cake can read.

## 2. First-Principles Mechanics

### Anatomy and construction

A class declares fields (state, camelCase), constructors, and methods (behaviour). A constructor has the same name as the class and no return type (not even `void`), and runs automatically on `new`. If you write no constructor, the compiler supplies an invisible no-argument one; the moment you write any constructor, that default disappears. `this` is a reference to the current object, used to disambiguate `this.name = name`, and `this(...)` chains to another constructor of the same class (must be the first statement).

`new ClassName(args)` allocates the object on the heap, runs the constructor, and returns a reference. Objects are reference types (default `null`); primitives (`int`, `double`, `boolean`, `char`) hold values directly. Java is always pass-by-value: for objects, the value copied is the reference.

### Static vs instance

| Aspect | Instance | Static |
|---|---|---|
| Belongs to | Each object | The class (one copy) |
| Example | `name`, `balance` | counter, constant, `Math.sqrt` |
| Access `this`? | Yes | No |
| Can read instance fields? | Yes | No (no object context) |
| Access style | `obj.field` | `ClassName.field` (not via an instance) |

### Access modifiers

| Modifier | Visible to | Use |
|---|---|---|
| `public` | Everywhere | The contract |
| `protected` | Same package and subclasses | Hooks for subclasses |
| default (none) | Same package | Package internals |
| `private` | Same class only | Fields and helpers (default choice for fields) |

### Strings, arrays, overloading

- `String` is an immutable object. Literals are interned in the String Pool, so `"Java" == "Java"` is `true`, while `new String("Java")` creates a distinct heap object and `==` is `false`. `==` compares identity; `.equals()` compares content. Always use `.equals()` for values. "Modifying" a string (`trim()`, `toUpperCase()`) returns a new string; the original is unchanged. Use `StringBuilder` for concatenation in loops.
- Arrays have fixed size, zero-based indexes, last index `length - 1`; `arr.length` is a field, `s.length()` is a method. `new int[5]` is auto-filled with 0.
- Overloading (compile-time polymorphism): same name, different parameter types or count, chosen by the compiler from static types.
- `switch` arrow syntax (Java 14+): `case 1 -> ...` with no fall-through.

### Interface vs abstract class (the mechanics)

An `interface` is a contract; methods are abstract unless marked `default` (Java 8+, lets an interface evolve without breaking implementors) or `static`. A class may implement many interfaces but extend one class. An `abstract class` can hold fields and constructors and mixes implemented and abstract methods; it cannot be instantiated. Rule of thumb: interface for a behaviour contract, abstract class for shared code and state. Annotate overrides with `@Override` so a typo is a compile error. If you override `equals()`, override `hashCode()` too: equal objects must have equal hashes, otherwise `HashMap`/`HashSet` misbehave. Use `enum` for a fixed set of constants (order status); enums are classes and may have fields and methods.

## 3. Worked Numerical / Trace Example

### Static counter and instance IDs

Using the `Student` class in Section 4 (`totalStudents` static starts at 0).

| Step | Statement | `totalStudents` | `s1.id` | `s2.id` |
|---|---|---|---|---|
| 0 | class loaded | 0 | - | - |
| 1 | `new Student("Alice")` | 1 | 1 | - |
| 2 | `new Student("Bob")` | 2 | 1 | 2 |
| 3 | `Student.getTotalStudents()` | 2 (one shared copy) | 1 | 2 |

`id` is copied from the shared counter at construction, so it is frozen per object while `totalStudents` keeps moving. Had `totalStudents` been an instance field, each object would hold its own 0 and both IDs would be 1.

### String identity

```text
s1 = "Java"            -> pool slot P
s2 = "Java"            -> same slot P        s1 == s2        true
s3 = new String("Java")-> new heap object H   s1 == s3        false
                                              s1.equals(s3)   true
```

### Constructor chaining

`new User()` runs `this("Guest")`, which runs `User(String)` and sets `name = "Guest"`: 2 constructors, 1 object, 1 field assignment. `new User("Alice")` runs 1 constructor.

### Array bounds

`int[] arr = new int[3]` has indexes 0, 1, 2. `arr[3]` throws `ArrayIndexOutOfBoundsException` because valid indexes stop at `length - 1 = 2`.

## 4. Minimal Code / Config / Execution Pattern

Class anatomy, constructors, `this`, and static/instance:

```java
public class Student {
    private static int totalStudents = 0;        // shared
    static final String SCHOOL_NAME = "Lincoln High";  // constant

    private final String name;                   // per object
    private final int id;

    public Student(String name) {
        this.name = name;
        Student.totalStudents += 1;
        this.id = Student.totalStudents;
    }

    public Student() {
        this("Unknown");                         // constructor chaining
    }

    public static int getTotalStudents() {       // static: class-level data only
        return totalStudents;
    }

    public void introduce() {
        System.out.println("Hi, I am " + name + " (ID: " + id + ")");
        System.out.println("I go to " + Student.SCHOOL_NAME);
    }

    public static void main(String[] args) {
        Student s1 = new Student("Alice");
        Student s2 = new Student("Bob");
        s1.introduce();   // ID: 1
        s2.introduce();   // ID: 2
        System.out.println("Total Enrolled: " + Student.getTotalStudents());   // 2
    }
}
```

Shared class state and a mutable class variable:

```java
public class SmartPhone {
    static String osType = "Android";   // shared by all phones
    private String brand;
    private int batteryLevel;

    public SmartPhone(String brand, int batteryLevel) {
        this.brand = brand;
        this.batteryLevel = batteryLevel;
    }

    public void showStats() {
        System.out.println("Phone: " + brand + " | OS: " + SmartPhone.osType);
    }
}
// SmartPhone.osType = "Android 14";  // changes the value seen by EVERY phone
```

Strings, arrays, and the immutability demo:

```java
String s1 = "Java";
String s2 = "Java";
String s3 = new String("Java");
System.out.println(s1 == s2);       // true  (interned)
System.out.println(s1 == s3);       // false (different object)
System.out.println(s1.equals(s3));  // true  (use this)

int[] scores = new int[5];          // [0, 0, 0, 0, 0]
String[] names = {"Alice", "Bob", "Charlie"};
for (int num : new int[]{10, 20, 30}) {
    System.out.println("Value: " + num);
}

String original = "   Java   ";
String cleaned = original.trim();   // original is NOT changed
```

Overloading and control flow:

```java
public class Printer {
    public void printValue(int value)          { System.out.println(value); }
    public void printValue(int a, int b)       { System.out.println(a + " & " + b); }
    public void printValue(String value)       { System.out.println(value); }
}

int battery = 15;
if (battery > 50)      { System.out.println("Green Light"); }
else if (battery > 20) { System.out.println("Yellow Light"); }
else                   { System.out.println("Red Light"); }

int day = 3;
switch (day) {
    case 1 -> System.out.println("Monday");
    case 2 -> System.out.println("Tuesday");
    default -> System.out.println("Midweek");
}
```

Access modifiers plus validation in one class:

```java
public class ATM {
    private double balance;
    private final int pin = 1234;

    public ATM(double initialBalance) { this.balance = initialBalance; }

    public boolean verifyPin(int inputPin) { return inputPin == this.pin; }

    public void withdraw(int amount) {
        if (amount <= 0) {
            System.out.println("Error: Amount must be positive.");
        } else if (amount > balance) {
            System.out.println("Error: Insufficient Funds.");
        } else {
            balance -= amount;
            System.out.println("Success! Please take your $" + amount);
        }
    }

    public double getBalance() { return balance; }
}
```

Interface with a default method, abstract class, and the equals/hashCode contract:

```java
interface Notifier {
    void send(String to, String msg);
    default void sendAll(java.util.List<String> to, String msg) {
        for (String t : to) send(t, msg);
    }
}

abstract class BaseAccount {
    protected double balance;
    abstract double fee();
    void charge() { balance -= fee(); }
}

final class Point {
    private final int x, y;
    Point(int x, int y) { this.x = x; this.y = y; }

    @Override public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Point)) return false;
        Point p = (Point) o;
        return x == p.x && y == p.y;
    }

    @Override public int hashCode() { return java.util.Objects.hash(x, y); }
}
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| String compared with `==` | Passes with literals, fails with `new String` or input | Identity vs content | `.equals()` |
| Accidental `static` field | All objects see the last write | `static` where per-object state was meant | Make it an instance field |
| Default constructor vanishes | `new Foo()` no longer compiles after adding `Foo(int)` | Compiler supplies no-arg only if none declared | Declare it explicitly |
| `ArrayIndexOutOfBoundsException` | Crash at `arr[arr.length]` | Off-by-one | Loop `i < length`, or for-each |
| Static method touching instance state | Compile error "non-static from static context" | No `this` in static scope | Pass an object or make it instance |
| `equals` without `hashCode` | Object missing from `HashSet` | Equal objects with different hashes | Override both together |
| Public fields | Invariants broken externally | Skipped encapsulation | `private` plus methods |
| Mutable static shared state | Flaky tests, thread bugs | Global state in disguise | Inject instances; see [concurrency](../04-concurrency/README.md) |

What breaks first in practice: `static`. Counters, caches and "convenient" singletons become hidden global state that makes tests order-dependent and is not thread-safe without synchronization. In interviews, reach for instance state plus constructor injection first and justify every `static`.

## 6. Interview Angles

**[Easy] What is the difference between `==` and `.equals()` for Strings, and why?**
Model answer: `==` compares references. Literals are interned in the String Pool so two identical literals are the same object, but `new String("Java")` is a separate heap object. `.equals()` compares character content. Strings are immutable, which is what makes pooling safe.
**Cross-questions to expect:** What does `intern()` do? Why is `String` a good `HashMap` key?
**Trap:** Saying `==` "sometimes works" and leaving it at that.

**[Medium] Static vs instance: write a class that hands out unique IDs and explain the thread-safety issue.**
Model answer: A `private static int counter` read and incremented in the constructor gives `id`. The increment is a read-modify-write, so two threads can read the same value and produce duplicate IDs; use `AtomicInteger.incrementAndGet()`. Static state also makes unit tests order-dependent.
**Cross-questions to expect:** Would `synchronized` on the constructor work? When is a static factory better than a constructor?
**Trap:** Assuming `static final` makes mutable contents thread-safe.

**[Hard] You override `equals()` on `Point` but a `HashSet<Point>` shows duplicates. Diagnose and fix.**
Model answer: `hashCode()` still uses `Object`'s identity hash, so equal points land in different buckets and `equals` is never consulted. Override `hashCode()` consistently from the same fields (`Objects.hash(x, y)`). The contract: equal objects must have equal hash codes; unequal objects may collide. Make the fields final so the hash does not change while the object sits in a set.
**Cross-questions to expect:** What breaks if a key is mutated after insertion? Why must `equals` be symmetric and transitive?
**Trap:** Using a mutable field in `hashCode`.

## 7. Takeaways & Connections

- Constructor, `this`, `static` vs instance, and the four access levels are the mechanics behind every LLD class you write.
- `==` is identity, `.equals()` is value; override `equals` and `hashCode` as a pair.
- Prefer interfaces for contracts and abstract classes for shared code; use enums for fixed value sets.
- Treat `static` as global state and justify each use.
- Concepts: [four-pillars.md](four-pillars.md), [principles.md](principles.md). Python counterpart: [python-oops.md](python-oops.md). Next: [SOLID](../02-solid-principles/README.md), [design patterns](../03-design-patterns/README.md), and the [LLD template](../../07-interview-templates/01-frameworks/02-lld-template.md).
