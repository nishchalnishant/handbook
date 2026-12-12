---
module: "System Design / Low-Level Design"
topic: "Design HTTP Tunneling Service"
subtopic: "Outbound NAT-traversal reverse connection, requestId CompletableFuture multiplexing, SubdomainRegistry, timeouts, streaming chunks, and per-tunnel rate limiting"
prerequisites: ["../../03-design-patterns/02-structural/proxy-pattern.md", "../../03-design-patterns/03-behavioral/observer-pattern.md", "../../04-concurrency/futures-async-patterns.md"]
difficulty: "advanced"
tags: ["06-lld", "lld", "tunneling", "ngrok", "reverse-proxy", "multiplexing", "java", "concurrency"]
status: "unread"
---

# Design HTTP Tunneling Service

```mermaid
flowchart LR
    EXT["External Caller"] -->|"GET a3f9c012.tunnel.example.com"| TS["TunnelServer (Reverse Proxy)"]
    TS -->|"lookup subdomain"| REG["TunnelRegistry (Thread-Safe Index)"]
    TS -->|"multiplex requestId + await Future"| TUN["Tunnel (pending Map)"]
    TC["TunnelClient (Local Machine)"] -->|"1. Outbound Persistent Conn (NAT Bypass)"| TUN
    TC -->|"2. Forward HTTP"| LOC["Localhost:8080"]
    LOC -->|"3. HTTP 200"| TC
    TC -->|"4. Relay response + requestId"| TUN
    TC -.->|"Observer event"| DASH["Local Inspector Dashboard"]
```

## 1. The Problem & Intuition

The proxy and futures lessons covered forwarding a call and waiting for its result; a tunnel does both across a connection that the *far* side opened. Design an ngrok-like HTTP tunneling service that exposes a developer's `localhost` port to the public internet under a unique subdomain URL, multiplexes concurrent HTTP requests across one persistent client-initiated connection, and handles local timeouts, disconnects, streaming, and rate limiting.

**Clarifying Q&A and scope:**

- *Protocol & URLs?* HTTP reverse tunneling first (contrast TCP/WebSocket upgrades as extensions); random 8-char subdomains (`https://a3f9c012.tunnel.example.com`), custom subdomains optional.
- *NAT traversal?* `TunnelClient` initiates an **outbound** persistent WebSocket/HTTP2/TCP connection to `TunnelServer`; the server never dials into the user's firewall.
- *Errors & timeouts?* Return `404` for unknown subdomains, `504` when `localhost` times out, `502` if the tunnel drops mid-flight, and `429` if per-tunnel rate limits trip.

**Why naive designs break.** Trying to connect *inbound* from the cloud server to a developer's laptop fails immediately behind home NATs and corporate firewalls. Sending multiple concurrent HTTP requests down a single shared socket without tagging each frame with a unique `requestId` scrambles responses across callers. Holding locks across blocking socket I/O deadlocks `receiveResponse()`, while forgetting to clean up timed-out entries in `pending` leaks memory until OOM.

## 2. First-Principles Mechanics

### Core entities and multiplexing

| Entity | Classification | Responsibility |
|---|---|---|
| `TunnelServer` | Reverse Proxy Facade | Extracts subdomain from `Host` header, validates active status, dispatches via `Tunnel` |
| `TunnelRegistry` | Thread-Safe Index | Maps `tunnelId <-> Tunnel` and `subdomain -> tunnelId` under `ReentrantLock` |
| `Tunnel` | Multiplexed Session | Holds outbound `Connection` and `ConcurrentHashMap<String, CompletableFuture<HttpResponse>>` |
| `Connection` | Transport Channel | Persistent outbound socket/WebSocket wrapper sending serialized frames |
| `SubdomainGenerator` | Utility | Produces collision-checked random subdomain tokens |
| `RateLimitedTunnel` | Decorator / Subclass | Enforces per-tunnel sliding-window or token-bucket limits (`429 Retry-After`) |

### Request/response correlation and concurrency

1. **Multiplexing via `requestId -> CompletableFuture`:** On every `sendRequest()`, generate a UUID `requestId`, register `CompletableFuture<HttpResponse>` in `tunnel.pending`, write `{requestId, method, path, headers, body, localPort}` onto the persistent `Connection`, and block only on `future.get(timeoutMs, MILLISECONDS)` (with `pending.remove(requestId)` in `finally` so timed-out entries never leak!).
2. **Non-blocking `receiveResponse()`:** When the `TunnelClient` finishes calling `localhost:8080`, it sends `{requestId, statusCode, headers, body}` back over the same persistent connection. A reader thread calls `pending.remove(requestId)` and `future.complete(response)`—unblocking the exact waiting HTTP caller thread. Late responses after timeout see `null` and are silently discarded.
3. **Graceful teardown (`close()`):** Marks `TunnelStatus.CLOSED`, closes `Connection`, and calls `future.complete(502 Bad Gateway)` on every remaining entry in `pending` so callers fail fast instead of hanging until timeout.
4. **Patterns:** `Proxy` (`TunnelServer` forwarding public HTTP), `Strategy` (HTTP vs raw TCP byte-stream vs WebSocket `101 Switching Protocols` frame relay), `Observer` (emitting request/response traces to a local `localhost:4040` developer replay UI).

## 3. Worked Numerical / Trace Example

1. Developer starts local client for port `8080`; client opens outbound connection `conn-1` to `TunnelServer`.
2. `registerTunnel(8080, conn-1)` generates `"a3f9c012"`, stores in `TunnelRegistry`, returns `"https://a3f9c012.tunnel.example.com"`.
3. Two external requests arrive **concurrently** for `a3f9c012.tunnel.example.com`: `/api/a` (`req-1`) and `/api/b` (`req-2`).
4. `Tunnel` registers `pending["req-1"]` and `pending["req-2"]`, sending both frames over `conn-1`.
5. Local `/api/b` finishes faster (5 ms) -> client returns `(req-2, 200 OK "B")` -> `receiveResponse` completes `req-2`'s future immediately even though `req-1` is still running (head-of-line response freedom!).
6. `/api/a` takes 40s against a 30s timeout -> `future.get(30s)` throws `TimeoutException` -> `finally` removes `req-1` -> external caller receives `504 Gateway Timeout`.

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.locks.ReentrantLock;

enum TunnelStatus { ACTIVE, CLOSED }

final class HttpRequest {
    private final String method;
    private final String path;
    private final Map<String, String> headers;
    private final String body;
    private final String host;

    public HttpRequest(String method, String path, Map<String, String> headers, String body, String host) {
        this.method = method;
        this.path = path;
        this.headers = headers != null ? headers : Collections.emptyMap();
        this.body = body != null ? body : "";
        this.host = host != null ? host : "";
    }

    public String getMethod() { return method; }
    public String getPath() { return path; }
    public Map<String, String> getHeaders() { return headers; }
    public String getBody() { return body; }
    public String getHost() { return host; }
}

final class HttpResponse {
    private final int statusCode;
    private final Map<String, String> headers;
    private final String body;

    public HttpResponse(int statusCode, Map<String, String> headers, String body) {
        this.statusCode = statusCode;
        this.headers = headers != null ? headers : Collections.emptyMap();
        this.body = body != null ? body : "";
    }

    public int getStatusCode() { return statusCode; }
    public Map<String, String> getHeaders() { return headers; }
    public String getBody() { return body; }
}

class TunnelConnection {
    private final String connId;
    private volatile boolean alive = true;
    private final BlockingQueue<Map<String, Object>> outboundFrames = new LinkedBlockingQueue<>();

    public TunnelConnection(String connId) { this.connId = connId; }

    public synchronized void send(Map<String, Object> frame) {
        if (!alive) throw new IllegalStateException("Connection closed: " + connId);
        outboundFrames.add(frame);
    }

    public Map<String, Object> pollOutboundFrame() { return outboundFrames.poll(); }
    public boolean isAlive() { return alive; }
    public void close() { alive = false; }
}

class Tunnel {
    private final String tunnelId;
    private final String subdomain;
    private final int localPort;
    private final TunnelConnection connection;
    private volatile TunnelStatus status = TunnelStatus.ACTIVE;
    private final ConcurrentHashMap<String, CompletableFuture<HttpResponse>> pending = new ConcurrentHashMap<>();

    public Tunnel(String tunnelId, String subdomain, int localPort, TunnelConnection connection) {
        this.tunnelId = tunnelId;
        this.subdomain = subdomain;
        this.localPort = localPort;
        this.connection = connection;
    }

    public HttpResponse sendRequest(HttpRequest req, long timeoutMillis) {
        if (status != TunnelStatus.ACTIVE) {
            return new HttpResponse(503, Collections.emptyMap(), "Tunnel inactive");
        }
        String requestId = UUID.randomUUID().toString();
        CompletableFuture<HttpResponse> future = new CompletableFuture<>();
        pending.put(requestId, future);

        Map<String, Object> frame = new LinkedHashMap<>();
        frame.put("request_id", requestId);
        frame.put("method", req.getMethod());
        frame.put("path", req.getPath());
        frame.put("headers", req.getHeaders());
        frame.put("body", req.getBody());
        frame.put("local_port", localPort);

        try {
            connection.send(frame);
            return future.get(timeoutMillis, TimeUnit.MILLISECONDS);
        } catch (IllegalStateException e) {
            return new HttpResponse(502, Collections.emptyMap(), "Bad Gateway: connection lost");
        } catch (TimeoutException e) {
            return new HttpResponse(504, Collections.emptyMap(), "Gateway Timeout");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return new HttpResponse(504, Collections.emptyMap(), "Interrupted");
        } catch (ExecutionException e) {
            return new HttpResponse(502, Collections.emptyMap(), "Bad Gateway");
        } finally {
            pending.remove(requestId);
        }
    }

    public void receiveResponse(String requestId, HttpResponse response) {
        CompletableFuture<HttpResponse> future = pending.remove(requestId);
        if (future != null) {
            future.complete(response);
        }
    }

    public void close() {
        status = TunnelStatus.CLOSED;
        connection.close();
        HttpResponse closedResp = new HttpResponse(502, Collections.emptyMap(), "Tunnel closed");
        for (String reqId : pending.keySet()) {
            CompletableFuture<HttpResponse> f = pending.remove(reqId);
            if (f != null) f.complete(closedResp);
        }
    }

    public String getTunnelId() { return tunnelId; }
    public String getSubdomain() { return subdomain; }
    public TunnelStatus getStatus() { return status; }
}

class RateLimitedTunnel extends Tunnel {
    private final int maxPerSecond;
    private final java.util.Deque<Long> windowMs = new java.util.ArrayDeque<>();
    private final ReentrantLock rlLock = new ReentrantLock();

    public RateLimitedTunnel(String id, String sub, int port, TunnelConnection conn, int maxPerSecond) {
        super(id, sub, port, conn);
        this.maxPerSecond = maxPerSecond;
    }

    @Override
    public HttpResponse sendRequest(HttpRequest req, long timeoutMillis) {
        long now = System.currentTimeMillis();
        rlLock.lock();
        try {
            while (!windowMs.isEmpty() && now - windowMs.peekFirst() >= 1000) {
                windowMs.pollFirst();
            }
            if (windowMs.size() >= maxPerSecond) {
                return new HttpResponse(429, Map.of("Retry-After", "1"), "Too Many Requests");
            }
            windowMs.addLast(now);
        } finally {
            rlLock.unlock();
        }
        return super.sendRequest(req, timeoutMillis);
    }
}

class TunnelRegistry {
    private final Map<String, Tunnel> byId = new HashMap<>();
    private final Map<String, String> bySubdomain = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock();

    public boolean tryAdd(Tunnel tunnel) {
        lock.lock();
        try {
            if (bySubdomain.containsKey(tunnel.getSubdomain())) return false;
            byId.put(tunnel.getTunnelId(), tunnel);
            bySubdomain.put(tunnel.getSubdomain(), tunnel.getTunnelId());
            return true;
        } finally {
            lock.unlock();
        }
    }

    public void remove(String tunnelId) {
        lock.lock();
        try {
            Tunnel t = byId.remove(tunnelId);
            if (t != null) bySubdomain.remove(t.getSubdomain());
        } finally {
            lock.unlock();
        }
    }

    public Tunnel findBySubdomain(String sub) {
        lock.lock();
        try {
            String tid = bySubdomain.get(sub);
            return tid != null ? byId.get(tid) : null;
        } finally {
            lock.unlock();
        }
    }

    public Tunnel findById(String tid) {
        lock.lock();
        try {
            return byId.get(tid);
        } finally {
            lock.unlock();
        }
    }
}

class TunnelServer {
    public static final String BASE_DOMAIN = "tunnel.example.com";
    private final TunnelRegistry registry = new TunnelRegistry();
    private final long requestTimeoutMs;

    public TunnelServer(long requestTimeoutMs) {
        this.requestTimeoutMs = requestTimeoutMs;
    }

    public Tunnel registerTunnel(int localPort, TunnelConnection conn, int rateLimitPerSec) {
        for (int attempt = 0; attempt < 5; attempt++) {
            String sub = UUID.randomUUID().toString().replace("-", "").substring(0, 8);
            String tid = UUID.randomUUID().toString();
            Tunnel t = rateLimitPerSec > 0
                ? new RateLimitedTunnel(tid, sub, localPort, conn, rateLimitPerSec)
                : new Tunnel(tid, sub, localPort, conn);
            if (registry.tryAdd(t)) return t;
        }
        throw new IllegalStateException("Subdomain collision limit exceeded");
    }

    public HttpResponse handleIncoming(HttpRequest req) {
        String sub = extractSubdomain(req.getHost());
        if (sub == null) return new HttpResponse(400, Collections.emptyMap(), "Invalid Host");
        Tunnel t = registry.findBySubdomain(sub);
        if (t == null) return new HttpResponse(404, Collections.emptyMap(), "Tunnel not found");
        return t.sendRequest(req, requestTimeoutMs);
    }

    public void closeTunnel(String tunnelId) {
        Tunnel t = registry.findById(tunnelId);
        if (t != null) {
            t.close();
            registry.remove(tunnelId);
        }
    }

    private String extractSubdomain(String host) {
        if (host == null) return null;
        String clean = host.split(":")[0].toLowerCase();
        String suffix = "." + BASE_DOMAIN;
        if (clean.endsWith(suffix) && clean.length() > suffix.length()) {
            return clean.substring(0, clean.length() - suffix.length());
        }
        return null;
    }
}

public class TunnelingDemo {
    public static void main(String[] args) throws Exception {
        TunnelServer server = new TunnelServer(150);
        TunnelConnection conn = new TunnelConnection("c1");
        Tunnel t = server.registerTunnel(8080, conn, 5);
        String host = t.getSubdomain() + "." + TunnelServer.BASE_DOMAIN;

        // Simulate TunnelClient answering on a background thread
        Thread clientResponder = new Thread(() -> {
            try {
                Map<String, Object> frame = null;
                while (frame == null) {
                    frame = conn.pollOutboundFrame();
                    Thread.sleep(5);
                }
                String reqId = (String) frame.get("request_id");
                t.receiveResponse(reqId, new HttpResponse(200, Collections.emptyMap(), "OK:" + frame.get("path")));
            } catch (InterruptedException ignored) {}
        });
        clientResponder.start();

        HttpResponse ok = server.handleIncoming(new HttpRequest("GET", "/api/health", null, "", host));
        clientResponder.join();
        assert ok.getStatusCode() == 200 && ok.getBody().equals("OK:/api/health");

        // Timeout returns 504 when client never responds
        HttpResponse timeout = server.handleIncoming(new HttpRequest("GET", "/slow", null, "", host));
        assert timeout.getStatusCode() == 504;

        // Unknown subdomain returns 404
        assert server.handleIncoming(new HttpRequest("GET", "/", null, "", "unknown." + TunnelServer.BASE_DOMAIN))
            .getStatusCode() == 404;

        server.closeTunnel(t.getTunnelId());
        System.out.println("TunnelingDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Scrambled responses | Caller A receives Caller B's JSON | Shared persistent socket lacks request ID multiplexing | Tag every frame with UUID `requestId` and correlate via `pending` map |
| Memory leak on timeouts | `pending` map grows until server OOMs | Timed-out caller exits without removing `requestId` | Always run `pending.remove(requestId)` in `finally` |
| Hung threads on disconnect | Callers block 30s after client unplugs | `close()` dropped connection without failing pending futures | Iterate `pending` inside `close()` and complete with `502 Bad Gateway` |
| Large payload OOM | 2 GB file download crashes proxy heap | Buffering full `HttpResponse` body in memory | Stream chunks via `BlockingQueue<byte[]>` / HTTP/2 DATA frames |
| Close/send race | A request registered just after `close()` sweeps `pending` hangs until its timeout | `status` check and `pending.put` are not atomic with `close()` | Re-check `status` after `pending.put` and complete the future with 502 if closed |
| Half-open connection | Tunnel looks ACTIVE but nothing is delivered | Laptop slept or NAT mapping expired without a FIN | Application-level ping/pong heartbeats; mark CLOSED after 2-3 missed beats |
| Registry inconsistent | Subdomain resolves to a removed tunnel | Two maps (`byId`, `bySubdomain`) updated separately | Keep both under one lock (or a single map keyed by subdomain), as `TunnelRegistry` does |
| Unbounded public abuse | Exposed `localhost` DDoS'd or mined for spam | No rate limit or auth on public subdomain | Wrap with `RateLimitedTunnel`, auth tokens, and bandwidth quotas |

**What breaks first in practice:** **leaked `pending` futures on client disconnects/timeouts** and **buffering huge HTTP bodies in memory** instead of streaming chunks backpressure-aware.

## 6. Interview Angles

**[Easy] Why must `TunnelClient` initiate the connection outbound, and how does subdomain routing work?**
Developers' machines sit behind NATs and firewalls with no public IP, so inbound connections from the cloud are blocked; an outbound persistent TCP/WebSocket/HTTP2 connection initiated from `localhost` punches through NAT and stays open for reverse traffic. Wildcard DNS (`*.tunnel.example.com`) and a wildcard TLS cert route public requests to `TunnelServer`, which parses the `Host` prefix and looks up the active `Tunnel` in `TunnelRegistry`.
**Cross-questions to expect:** What HTTP codes map to missing tunnel (`404`), dropped client (`502`), and hung local server (`504`)?
**Trap:** Assuming `TunnelServer` can open a fresh TCP connection directly to the user's laptop IP.

**[Medium] How do concurrent requests share one persistent tunnel without mixing responses, and how do HTTP vs TCP vs WebSocket tunneling differ?**
Each incoming HTTP request receives a unique `requestId` mapped to a `CompletableFuture` in `pending`, letting frames interleave out of order over one multiplexed connection without head-of-line response blocking. HTTP tunneling parses headers/Host at Layer 7 (enabling subdomain routing and request inspection); TCP tunneling binds a dedicated public port and relays raw Layer-4 bytes (supporting SSH/Postgres without HTTP visibility); WebSocket tunneling detects `Upgrade: websocket`, replies `101`, and switches to bidirectional frame relay.
**Cross-questions to expect:** How do you avoid buffering a 1 GB download inside the future? How do you avoid subdomain collisions?
**Trap:** Holding a `ReentrantLock` across `future.get()`, which blocks `receiveResponse()` and deadlocks the tunnel!

**[Hard] Design abuse prevention without inspecting payload contents, plus multi-region tunnel placement and reconnect storm prevention.**
Enforce abuse controls purely on metadata and transport metrics—TLS SNI/Host validation, per-account tunnel caps, token-bucket RPS + byte-throughput quotas (`429`/`509`), automated phishing-domain takedown feeds, and optional tunnel auth headers—without decrypting or logging customer bodies. For multi-region placement, terminate caller TLS at the nearest edge PoP and route over a private backbone (via global consistent routing table / anycast + home-region registry) to the region holding the client's persistent tunnel socket. On regional failover, clients reconnect using **exponential backoff with full jitter** plus staggered lease expiry so millions of disconnected agents don't trigger a synchronized thundering-herd reconnect storm.
**Cross-questions to expect:** How does the edge PoP know which regional `TunnelServer` currently holds `a3f9c012`? Why is full jitter critical on mass reconnects?
**Trap:** Broadcasting every public request across all regions or reconnecting all clients immediately with fixed intervals.

## 7. Takeaways & Connections

- **Outbound persistent connection** solves NAT/firewall traversal; **reverse proxy + `requestId -> CompletableFuture`** enables lock-free concurrent multiplexing.
- **Clean up `pending` in `finally` and fail-fast in `close()`** so timeouts and client drops never leak memory or hang threads.
- **Stream large bodies** and **rate-limit per tunnel** before exposing local ports publicly.
- `ConcurrentHashMap.remove` is the arbitration point: whichever of `receiveResponse`, the timeout `finally`, or `close()` removes the entry first owns the future, so a response can never be delivered twice.

Related: [Proxy Pattern](../../03-design-patterns/02-structural/proxy-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md), [Design Pub/Sub](../03-domain-specific/23-design-pub-sub.md), [Design Download Manager](32-design-download-manager.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
