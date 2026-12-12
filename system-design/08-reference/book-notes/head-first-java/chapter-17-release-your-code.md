---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 17, Release Your Code"
difficulty: "beginner"
tags: ["08-reference", "system-design", "book-notes", "java", "packages", "jar", "deployment"]
status: "unread"
---

# Ch 17: Release Your Code

The point: code on your laptop is not a product. To hand it to anyone you need a namespace that will not collide with others (packages), a single artifact to ship (a JAR), and a way to say which class starts it. The mechanics are still correct; the tooling around them has changed completely.

## Packages

A package groups related classes and gives them a namespace. By convention the name is your reversed domain, `com.example.billing`, and the source tree mirrors it: `src/com/example/billing/Invoice.java`. Each file starts with `package com.example.billing;`.

- Compile from the source root so the compiler can place classes in matching directories: `javac -d out $(find src -name '*.java')`.
- Run with the fully qualified name: `java -cp out com.example.billing.Main`.
- Access levels interact with packages: no modifier means package-private, visible only within the same package, while `protected` adds subclasses. Using package-private deliberately is a cheap way to hide internals.
- Imports are only a typing shortcut; they do not load anything.
- Two classes with the same simple name from different packages need one referenced by its full name.

## JARs

A JAR is a zip of compiled classes plus resources and a `META-INF/MANIFEST.MF`. To make it runnable, the manifest names the entry point with `Main-Class: com.example.billing.Main`, and then `java -jar app.jar` works.

```bash
jar cfe app.jar com.example.billing.Main -C out .    # c=create f=file e=entry point
java -jar app.jar
jar tf app.jar                                        # list contents
```

Dependencies go on the classpath (`-cp lib/*:app.jar`) or get bundled.

## What replaced the rest of the chapter

The book also covers Java Web Start, which downloaded and ran apps from a browser link. It is dead: removed in Java 11, and the applet era went with it. Skip it.

Modern release practice:

- Build tools (Maven, Gradle) handle directory layout, dependencies, and packaging. Nobody runs `javac` by hand on a real project.
- Fat or layered JARs (Spring Boot) bundle dependencies for `java -jar`.
- Java 9 modules (`module-info.java`) add strong encapsulation above packages; `jlink` builds trimmed runtimes. Useful to recognize, rarely required.
- Services ship as container images: a JDK base layer plus the JAR, deployed by an orchestrator. That is the real "release your code" step now.
- Versioning and publishing go through a repository (Maven Central, internal Artifactory), with semantic versions.

## Interview angle

Expect "what is the classpath", "what does package-private mean", and "what is in a JAR" as warm-ups. For deployment design questions, jump straight to build, container, and rollout strategy.

## Where this shows up in the handbook

- Encapsulation and access modifiers: [four pillars](../../../06-lld/01-oop-fundamentals/four-pillars.md), [java-oops](../../../06-lld/01-oop-fundamentals/java-oops.md)
- Packaging and rollout at scale: [scaling fundamentals](../../../03-scaling/01-scaling-fundamentals.md)
- Previous: [Ch 16](chapter-16-data-structures.md). Next: [Ch 18](chapter-18-distributed-computing.md)
