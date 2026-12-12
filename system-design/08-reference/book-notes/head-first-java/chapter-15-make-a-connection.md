---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 15, Make a Connection"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java", "sockets", "threads", "concurrency"]
status: "unread"
---

# Ch 15: Make a Connection

The point: a program that talks over a network needs two things, a socket to carry bytes and a way to wait on I/O without freezing everything else. The book builds a chat client and server from `Socket` plus raw threads. The shared-state bug at the end of the chapter is the most interview-relevant part.

## Sockets

TCP gives you a reliable ordered byte stream between two endpoints, each identified by IP and port. Ports 0-1023 are reserved for well-known services; pick something higher for your own.

- Server: `new ServerSocket(port)`, then `accept()` blocks until a client arrives and returns a `Socket` for that one conversation.
- Client: `new Socket(host, port)`.
- Both sides get an input stream and an output stream from the socket. Wrap them in a `BufferedReader` / `PrintWriter` for lines of text.

```java
try (var server = new ServerSocket(5000)) {
    while (true) {
        Socket s = server.accept();                     // blocks
        new Thread(() -> handle(s)).start();            // one thread per client
    }
}
```

TCP has no message boundaries, only a stream. Chat protocols therefore need framing: newline-delimited text, or a length prefix. Forgetting this is a classic bug.

## Threads

Without threads, a chat client that blocks on `readLine()` cannot also react to the user typing. Give the reading loop its own thread.

- Put the work in a `Runnable` (or a lambda), hand it to a `Thread`, call `start()`. Calling `run()` directly just executes on the current thread.
- States: new, runnable, running, blocked/waiting, dead. The scheduler decides which runnable thread runs and for how long, and you cannot control it. `Thread.sleep` hints but guarantees nothing about ordering.
- Output order varying between runs is normal, not a bug in your machine.

## Shared state

Two threads doing read-modify-write on the same field interleave and lose updates (check-then-act on a balance is the standard demo). The book's fix is `synchronized`: a method or block that takes the object's monitor, so only one thread at a time is inside. Increment is not atomic, which is why `count++` on a shared field is broken without it.

Know the next tier: `volatile` for visibility only, `AtomicInteger` for lock-free counters, `ConcurrentHashMap` for shared maps, and lock the smallest region possible. Deadlock occurs when threads hold locks while waiting for each other; fix by always acquiring locks in a fixed order.

## What changed in modern Java

- Thread-per-connection used to cap out at a few thousand clients because platform threads are heavy. Java 21 virtual threads make that model cheap again: `Thread.ofVirtual().start(r)` or `Executors.newVirtualThreadPerTaskExecutor()`, and blocking calls like `accept()` or `read()` park the virtual thread instead of an OS thread. Simple blocking code, high concurrency. Keep `synchronized` regions short with virtual threads (older JDKs pin the carrier thread).
- Prefer an `ExecutorService` over creating raw `Thread` objects, and `CompletableFuture` for composing async results.
- At very high connection counts, event-loop frameworks (Netty, NIO selectors) remain the alternative.

## Where this shows up in the handbook

- Concurrency lessons: [concurrency README](../../../06-lld/04-concurrency/README.md), [producer-consumer](../../../06-lld/04-concurrency/producer-consumer.md), [concurrency patterns](../../../06-lld/04-concurrency/concurrency-patterns.md), [futures and async](../../../06-lld/04-concurrency/futures-async-patterns.md)
- TCP, ports, and connections: [networking](../../../01-foundations/02-hardware-and-networking/02-networking.md); long-lived connections: [WebSockets and SSE](../../../02-building-blocks/01-networking/06-websockets-sse.md)
- Previous: [Ch 14](chapter-14-saving-objects.md). Next: [Ch 16](chapter-16-data-structures.md)
