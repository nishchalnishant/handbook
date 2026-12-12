---
module: "System Design / Reference"
topic: "Head First Java: Breaking the Surface"
subtopic: "Compile and run, JVM, main, syntax, loops"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java"]
status: "unread"
---

# Chapter 01: Breaking the Surface

The point: Java source compiles to bytecode, and the JVM runs that bytecode on any platform. Everything else in the chapter (syntax, loops, `main`) is ordinary C-family material. The part worth keeping is the build-and-run pipeline, because it explains errors you will see later.

## Compile, then run

```mermaid
flowchart LR
    A["Source: Hello.java"] -->|"javac"| B["Bytecode: Hello.class"]
    B -->|"java Hello"| C["JVM executes"]
```

- `javac` checks syntax and types, and produces `.class` files. Compile errors stop here.
- `java ClassName` starts a JVM, loads the class, and calls its `main`. Runtime errors (exceptions) happen here.
- Since Java 11 you can run a single file directly with `java Hello.java`, which helps for quick experiments. In LLD rounds you will usually be in an IDE or an online judge anyway.
- The JVM, not the OS, provides memory management and threads. The JIT compiler turns hot bytecode into native code at runtime, so long-running services get faster after warm-up.

## Anatomy of a program

```java
public class Greeter {
    public static void main(String[] args) {
        int count = 0;
        while (count < 3) {
            System.out.println("hello " + count);
            count++;
        }
    }
}
```

- One public top-level class per file, and the file name must match it.
- `main` is `public static void main(String[] args)`: `static` because no object exists yet when the JVM starts.
- Statements end with `;`, blocks use `{}`, and conditions must be real `boolean` expressions. `if (x = 5)` does not compile, unlike C.
- `=` assigns, `==` compares. `&&` and `||` short-circuit, which matters when the right side has a side effect or a possible null dereference.
- Loops: `while`, `do/while`, `for`, enhanced `for`. `break` and `continue` work as in C.

## Modern Java

- `var` infers a local variable's type: `var names = new ArrayList<String>();`. It is still statically typed.
- Since Java 21 an "unnamed class" with an instance `main` is available as a preview for teaching, but real code still uses the classic form.
- `jshell` is a REPL for trying a snippet without a class.

## Where this shows up in the handbook

- [OOP in Java](../../../06-lld/01-oop-fundamentals/java-oops.md)
- Previous: [Chapter 00](./chapter-00-how-to-use-this-book.md). Next: [Chapter 02](./chapter-02-classes-and-objects.md)
