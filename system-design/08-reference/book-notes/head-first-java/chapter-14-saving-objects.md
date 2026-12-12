---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 14, Saving Objects"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java", "serialization", "io"]
status: "unread"
---

# Ch 14: Saving Objects

The point: objects live in memory and die with the process, so to persist or send one you must flatten it to bytes or text and rebuild it later. The book teaches Java's built-in serialization, then plain text files. Treat the first as something to recognize and avoid, and the second as the everyday tool.

## Java serialization

Implement the marker interface `Serializable`, write with `ObjectOutputStream`, read with `ObjectInputStream`.

```java
record Player(String name, int score) implements Serializable {}

try (var out = new ObjectOutputStream(new FileOutputStream("p.ser"))) {
    out.writeObject(new Player("asha", 42));
}
try (var in = new ObjectInputStream(new FileInputStream("p.ser"))) {
    Player p = (Player) in.readObject();    // cast needed; throws ClassNotFoundException
}
```

How it behaves:

- The whole object graph is written. Every object reachable through fields must also be `Serializable` or you get `NotSerializableException` at runtime.
- Fields marked `transient` are skipped and come back as `null`, `0`, or `false`. Use it for caches, threads, connections, and secrets.
- On read, the constructor of the serializable class is not run; the JVM rebuilds fields from bytes. The first non-serializable superclass does get its no-arg constructor called.
- Static fields are not saved; they belong to the class.
- `serialVersionUID` fingerprints the class. If you change the class and the ID differs, deserialization fails with `InvalidClassException`. Declare it explicitly if you must use this mechanism.

## Why not to use it

Java serialization is a known security hazard. Deserializing untrusted bytes can run attacker-chosen code paths through "gadget chains" in the classpath, which has been behind many remote-code-execution CVEs. Java's own architects have called it a horrible mistake and have discussed removing it. It is also brittle across versions, Java-only, opaque, and verbose. Effective Java's advice is blunt: prefer anything else.

If you inherit it, apply an `ObjectInputFilter` allowlist and never read data from outside your trust boundary.

## What to use instead

| Need | Choice |
|---|---|
| Readable, web-facing | JSON (Jackson, Gson) |
| Compact, typed, evolvable schema across services | Protobuf or Avro |
| Config and fixtures | YAML or JSON |
| Rows | A database |

Schema-based formats handle versioning with field numbers and optional fields, which is exactly what `serialVersionUID` tries and fails to do. Records pair well with JSON libraries because they are plain data.

## Text files

`File` represents a path (exists, length, delete, mkdir). The old reader/writer stack is `FileWriter` wrapped in `BufferedWriter`, and `FileReader` wrapped in `BufferedReader` with `readLine()`. Buffering matters because it batches disk calls. Modern code uses `java.nio.file`:

```java
Files.writeString(Path.of("notes.txt"), "line1\nline2");
List<String> lines = Files.readAllLines(Path.of("notes.txt"));
try (var s = Files.lines(Path.of("big.log"))) { s.filter(l -> l.contains("ERROR")).count(); }
```

Use `Files.lines` or a `BufferedReader` for large files rather than loading everything. Always close via try-with-resources ([Ch 11](chapter-11-risky-behavior.md)), and specify a charset (UTF-8) when it is not the default.

For delimited data, the book splits each line with `String.split`. That breaks on quoted commas, so use a CSV library for anything real.

## Where this shows up in the handbook

- Saving and restoring state as a design pattern: [memento-pattern](../../../06-lld/03-design-patterns/03-behavioral/memento-pattern.md)
- Wire formats between services: [networking foundations](../../../01-foundations/02-hardware-and-networking/02-networking.md)
- Previous: [Ch 13](chapter-13-work-on-your-swing.md). Next: [Ch 15](chapter-15-make-a-connection.md)
