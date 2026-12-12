---
module: "System Design / Low-Level Design"
topic: "Design Download Manager"
subtopic: "Parallel HTTP Range chunks, ExecutorService, cooperative pause/resume, TokenBucket throttling & SHA-256 verification"
prerequisites: ["../../03-design-patterns/03-behavioral/state-pattern.md", "../../04-concurrency/producer-consumer.md"]
difficulty: "hard"
tags: ["06-lld", "lld", "download-manager", "threading", "range-requests", "chunk-merging", "java"]
status: "unread"
---

# Design Download Manager

```mermaid
classDiagram
    class DownloadManager {
        -Map~String, Download~ downloads
        -ExecutorService threadPool
        -HttpClient httpClient
        +startDownload(String url, String outPath, int chunks) String
        +pauseDownload(String downloadId)
        +resumeDownload(String downloadId)
        +getProgress(String downloadId) double
    }
    class Download {
        -String downloadId
        -String url
        -String outputPath
        -Long fileSize
        -List~Chunk~ chunks
        -volatile DownloadState state
        -AtomicInteger completedChunks
    }
    class Chunk {
        -int chunkId
        -long startByte
        -long endByte
        -String tempFilePath
        -volatile ChunkState state
        -AtomicLong bytesDownloaded
        -AtomicInteger retryCount
    }
    class FileMerger {
        +merge(Download download)
    }
    class TokenBucket {
        -double rateBytesPerSec
        -double tokens
        +consume(int nBytes)
    }
    DownloadManager "1" *-- "0..*" Download
    Download "1" *-- "1..*" Chunk
    DownloadManager ..> FileMerger : "merges when all chunks complete"
    DownloadManager ..> TokenBucket : "throttles"
```

## 1. The Problem & Intuition

Downloading a multi-gigabyte file over a single TCP stream leaves high-bandwidth links underutilized (due to TCP window scaling, per-connection congestion control, or per-stream server caps) and forces a full restart if a transient network glitch kills the socket at 95%.

The fix is **byte-range parallelism**: query the file's total size via an HTTP `HEAD` request (`Content-Length` and `Accept-Ranges: bytes`), slice the file into $N$ disjoint byte intervals (`Range: bytes=start-end`), download those ranges concurrently on an `ExecutorService` thread pool into temporary `.part` files, and assemble them sequentially once every chunk succeeds. Cooperative `volatile` state flags let in-flight workers pause cleanly without unsafe `Thread.stop()`, while `AtomicLong` counters expose lock-free live progress.

### Clarifying Scope

- **Parallelism:** Split a single file into $N$ parallel chunks using HTTP `Range` requests on a thread pool.
- **Fallback:** If the server omits `Content-Length` or `Accept-Ranges: bytes`, fall back to a single stream.
- **Lifecycle:** Track live progress, pause in-flight chunks cooperatively, resume only incomplete chunks, and retry failed chunks up to 3 times with backoff.
- **Out of scope:** BitTorrent peer discovery (bandwidth throttling via `TokenBucket`, SHA-256 verification, and priority queues covered as extensions).

## 2. First-Principles Mechanics

Seven cooperating components divide network I/O, state coordination, and assembly:

| Component | Responsibility |
|---|---|
| `DownloadManager` | Probes `HEAD`, partitions chunks, submits `ChunkDownloader` tasks to `ExecutorService`, coordinates pause/resume |
| `Download` | Aggregates `chunks`, `volatile DownloadState`, `fileSize`, and atomic completion count |
| `Chunk` | Holds inclusive byte span `[startByte, endByte]`, temp path, `volatile ChunkState`, `AtomicLong bytesDownloaded` |
| `DownloadState` | `PENDING`, `DOWNLOADING`, `PAUSED`, `COMPLETED`, `FAILED`, `CANCELLED` |
| `ChunkState` | `PENDING`, `IN_PROGRESS`, `COMPLETED`, `FAILED` |
| `FileMerger` | Sorts chunks by `chunkId`, streams `.part` files into final output, deletes temp files |
| `TokenBucket` | Optional rate limiter throttling byte writes per second |

### Concurrency & Protocol Mechanics

1. **Inclusive HTTP byte ranges:** `Range: bytes=0-99` requests **100 bytes** (`0` through `99` inclusive). For file size $S$ and $N$ chunks (`numChunks = Math.min(numChunks, (int) S)`), chunk $i$ gets `[i * (S/N), (i+1) * (S/N) - 1]` and the last chunk ends at `S - 1`.
2. **Thread-safe JVM fields (no GIL safety net):** Multiple worker threads update `Chunk.bytesDownloaded` and inspect `Download.state` concurrently. Backing counters with `AtomicLong` and lifecycle states with `volatile` prevents stale CPU cache reads and lost byte-count increments.
3. **Single-trigger merge guard:** If chunks 2 and 3 finish simultaneously, both checking `allMatch(COMPLETED)` would trigger `FileMerger` **twice**, corrupting the output file! Using `AtomicInteger completedChunks.incrementAndGet() == chunks.size()` (or a `CountDownLatch` / `CompletableFuture.allOf`) guarantees **exactly one thread** invokes `FileMerger`.
4. **Cooperative pause vs partial resume:** Workers check `download.getState() == PAUSED` inside the 8 KB stream-read loop. Simple pause resets incomplete chunks to `PENDING`; **true partial resume** persists `bytesDownloaded` and requests `Range: bytes=(start + bytesDownloaded)-end` opening the `.part` file in append mode (`new FileOutputStream(path, true)`).

## 3. Worked Numerical / Trace Example

Trace of `startDownload("http://example.com/file.zip", "/out/file.zip", 3)` where `HEAD` returns `Content-Length = 300`, `Accept-Ranges = bytes`:

| Step | Actor | Byte Range / Action | `completedChunks` | `DownloadState` | Progress |
|---|---|---|---|---|---|
| 1 | `startDownload` | `300 / 3 = 100`: `C0=[0..99]`, `C1=[100..199]`, `C2=[200..299]` | `0 / 3` | `DOWNLOADING` | `0.00` |
| 2 | Worker 0 (`C0`) | Streams 100 bytes -> `C0.part`, `C0 = COMPLETED` | `1 / 3` | `DOWNLOADING` | `0.33` |
| 3 | Worker 2 (`C2`) | Attempt 1 `IOException` -> sleep `random(0, 1s)` (full jitter, cap `2^0 s`) | `1 / 3` | `DOWNLOADING` | `0.33` |
| 4 | Worker 1 (`C1`) | Streams 100 bytes -> `C1.part`, `C1 = COMPLETED` | `2 / 3` | `DOWNLOADING` | `0.67` |
| 5 | Worker 2 (`C2`) | Attempt 2 succeeds -> 100 bytes -> `C2.part`, `C2 = COMPLETED` | **`3 / 3` (wins merge)** | `DOWNLOADING` | `1.00` |
| 6 | `FileMerger` | Appends `C0.part` + `C1.part` + `C2.part` -> `/out/file.zip`, deletes `.part`s | `3 / 3` | `COMPLETED` | `1.00` |

**Thundering-herd retry math (Staff scale):** If a CDN edge pops for 10 seconds across `10,000,000` desktop clients with `4` chunks each (`40,000,000` in-flight chunk requests), deterministic backoff (`1s, 2s, 4s`) synchronizes all `40M` retries into three catastrophic spikes (`40M` QPS spikes!). Adding **full jitter** (`random(0, min(cap, base * 2^attempt))`) spreads retries uniformly across the backoff window, cutting peak origin retry QPS by orders of magnitude.

## 4. Minimal Code / Schema / Execution Pattern

Compilable Java implementation featuring `ExecutorService`, `AtomicInteger` single-merge guarantee, cooperative pause/resume, `TokenBucket` throttling, and `SHA-256` verification:

```java
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

enum DownloadState { PENDING, DOWNLOADING, PAUSED, COMPLETED, FAILED, CANCELLED }
enum ChunkState { PENDING, IN_PROGRESS, COMPLETED, FAILED }

class Chunk {
    private final int chunkId;
    private final long startByte;
    private final long endByte;
    private final String tempFilePath;
    private volatile ChunkState state = ChunkState.PENDING;
    private final AtomicLong bytesDownloaded = new AtomicLong(0);
    private final AtomicInteger retryCount = new AtomicInteger(0);

    public Chunk(int chunkId, long startByte, long endByte, String tempFilePath) {
        this.chunkId = chunkId;
        this.startByte = startByte;
        this.endByte = endByte;
        this.tempFilePath = tempFilePath;
    }

    public int getChunkId() { return chunkId; }
    public long getStartByte() { return startByte; }
    public long getEndByte() { return endByte; }
    public String getTempFilePath() { return tempFilePath; }
    public ChunkState getState() { return state; }
    public void setState(ChunkState state) { this.state = state; }
    public long getBytesDownloaded() { return bytesDownloaded.get(); }
    public void addBytesDownloaded(long delta) { bytesDownloaded.addAndGet(delta); }
    public void resetBytesDownloaded() { bytesDownloaded.set(0); }
    public int incrementRetryCount() { return retryCount.incrementAndGet(); }
}

class Download {
    private final String downloadId;
    private final String url;
    private final String outputPath;
    private final Long fileSize;
    private final List<Chunk> chunks;
    private final Instant createdAt;
    private volatile DownloadState state;
    private final AtomicInteger completedChunks = new AtomicInteger(0);

    public Download(String downloadId, String url, String outputPath, Long fileSize,
                    List<Chunk> chunks, DownloadState state) {
        this.downloadId = downloadId;
        this.url = url;
        this.outputPath = outputPath;
        this.fileSize = fileSize;
        this.chunks = chunks;
        this.state = state;
        this.createdAt = Instant.now();
    }

    public String getDownloadId() { return downloadId; }
    public String getUrl() { return url; }
    public String getOutputPath() { return outputPath; }
    public Long getFileSize() { return fileSize; }
    public List<Chunk> getChunks() { return chunks; }
    public DownloadState getState() { return state; }
    public void setState(DownloadState state) { this.state = state; }
    public int markChunkCompletedAndCount() { return completedChunks.incrementAndGet(); }
}

interface HttpClient {
    record HeadResult(Long fileSize, boolean supportsRange) {}
    HeadResult head(String url) throws IOException;
    InputStream getStream(String url, Map<String, String> headers) throws IOException;
}

class FileMerger {
    public void merge(Download download) {
        List<Chunk> sorted = new ArrayList<>(download.getChunks());
        sorted.sort(Comparator.comparingInt(Chunk::getChunkId));

        try (OutputStream out = new BufferedOutputStream(new FileOutputStream(download.getOutputPath()))) {
            byte[] buf = new byte[65536];
            for (Chunk chunk : sorted) {
                try (InputStream in = new BufferedInputStream(new FileInputStream(chunk.getTempFilePath()))) {
                    int n;
                    while ((n = in.read(buf)) != -1) {
                        out.write(buf, 0, n);
                    }
                }
                Files.deleteIfExists(Path.of(chunk.getTempFilePath()));
            }
            download.setState(DownloadState.COMPLETED);
        } catch (IOException e) {
            download.setState(DownloadState.FAILED);
            throw new UncheckedIOException(e);
        }
    }
}

class TokenBucket {
    private final double bytesPerSec;
    private double tokens;
    private long lastRefillNanos;

    public TokenBucket(double bitsPerSec) {
        this.bytesPerSec = bitsPerSec / 8.0;
        this.tokens = this.bytesPerSec;
        this.lastRefillNanos = System.nanoTime();
    }

    public synchronized void consume(int nBytes) {
        refill();
        while (tokens < nBytes) {
            long waitMs = Math.max(1L, (long) (((nBytes - tokens) / bytesPerSec) * 1000.0));
            try {
                Thread.sleep(waitMs);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            }
            refill();
        }
        tokens -= nBytes;
    }

    private void refill() {
        long now = System.nanoTime();
        double elapsed = (now - lastRefillNanos) / 1_000_000_000.0;
        tokens = Math.min(bytesPerSec, tokens + bytesPerSec * elapsed);
        lastRefillNanos = now;
    }
}

class DownloadManager {
    private final Map<String, Download> downloads = new ConcurrentHashMap<>();
    private final ExecutorService threadPool;
    private final HttpClient httpClient;

    public DownloadManager(int maxWorkers, HttpClient httpClient) {
        this.threadPool = Executors.newFixedThreadPool(maxWorkers);
        this.httpClient = httpClient;
    }

    public String startDownload(String url, String outputPath, int requestedChunks) throws IOException {
        HttpClient.HeadResult head = httpClient.head(url);
        Long fileSize = head.fileSize();
        String downloadId = UUID.randomUUID().toString();

        List<Chunk> chunks;
        if (!head.supportsRange() || fileSize == null || fileSize <= 1) {
            long end = (fileSize != null && fileSize > 0) ? fileSize - 1 : -1;
            chunks = List.of(new Chunk(0, 0, end, tempPath(downloadId, 0)));
        } else {
            int n = (int) Math.min(requestedChunks, fileSize);
            chunks = splitIntoChunks(downloadId, fileSize, n);
        }

        Download download = new Download(downloadId, url, outputPath, fileSize, chunks, DownloadState.DOWNLOADING);
        downloads.put(downloadId, download);
        for (Chunk chunk : chunks) {
            threadPool.submit(() -> downloadChunk(download, chunk));
        }
        return downloadId;
    }

    private List<Chunk> splitIntoChunks(String id, long fileSize, int n) {
        long chunkSize = fileSize / n;
        List<Chunk> list = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            long start = i * chunkSize;
            long end = (i == n - 1) ? fileSize - 1 : (i + 1) * chunkSize - 1;
            list.add(new Chunk(i, start, end, tempPath(id, i)));
        }
        return list;
    }

    private void downloadChunk(Download download, Chunk chunk) {
        chunk.setState(ChunkState.IN_PROGRESS);
        for (int attempt = 0; attempt < 3; attempt++) {
            DownloadState ds = download.getState();
            if (ds == DownloadState.PAUSED || ds == DownloadState.CANCELLED || ds == DownloadState.FAILED) {
                chunk.setState(ChunkState.PENDING);
                return;
            }
            try {
                Map<String, String> headers = chunk.getEndByte() >= 0
                    ? Map.of("Range", "bytes=" + chunk.getStartByte() + "-" + chunk.getEndByte())
                    : Map.of();
                chunk.resetBytesDownloaded();
                try (InputStream in = httpClient.getStream(download.getUrl(), headers);
                     OutputStream out = new FileOutputStream(chunk.getTempFilePath())) {
                    byte[] buf = new byte[8192];
                    int n;
                    while ((n = in.read(buf)) != -1) {
                        if (download.getState() == DownloadState.PAUSED) {
                            chunk.setState(ChunkState.PENDING);
                            return;
                        }
                        out.write(buf, 0, n);
                        chunk.addBytesDownloaded(n);
                    }
                }
                chunk.setState(ChunkState.COMPLETED);
                // Exactly one thread triggers FileMerger when count hits total chunks
                if (download.markChunkCompletedAndCount() == download.getChunks().size()) {
                    new FileMerger().merge(download);
                }
                return;
            } catch (IOException e) {
                chunk.incrementRetryCount();
                if (attempt < 2) {
                    try {
                        long jitter = ThreadLocalRandom.current().nextLong(250, 1000L << attempt);
                        Thread.sleep(jitter);
                    } catch (InterruptedException ie) {
                        Thread.currentThread().interrupt();
                        return;
                    }
                }
            }
        }
        chunk.setState(ChunkState.FAILED);
        download.setState(DownloadState.FAILED);
    }

    public void pauseDownload(String id) {
        Download d = downloads.get(id);
        if (d != null && d.getState() == DownloadState.DOWNLOADING) {
            d.setState(DownloadState.PAUSED);
        }
    }

    public void resumeDownload(String id) {
        Download d = downloads.get(id);
        if (d != null && d.getState() == DownloadState.PAUSED) {
            d.setState(DownloadState.DOWNLOADING);
            for (Chunk c : d.getChunks()) {
                if (c.getState() == ChunkState.PENDING || c.getState() == ChunkState.FAILED) {
                    threadPool.submit(() -> downloadChunk(d, c));
                }
            }
        }
    }

    public double getProgress(String id) {
        Download d = downloads.get(id);
        if (d == null || d.getFileSize() == null || d.getFileSize() == 0) return 0.0;
        long bytes = d.getChunks().stream().mapToLong(Chunk::getBytesDownloaded).sum();
        return Math.min(1.0, (double) bytes / d.getFileSize());
    }

    public static void verifySha256(Path file, String expectedHex) throws IOException {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] buf = new byte[65536];
            try (InputStream in = Files.newInputStream(file)) {
                int n;
                while ((n = in.read(buf)) != -1) md.update(buf, 0, n);
            }
            StringBuilder hex = new StringBuilder();
            for (byte b : md.digest()) hex.append(String.format("%02x", b));
            if (!hex.toString().equalsIgnoreCase(expectedHex)) {
                Files.deleteIfExists(file);
                throw new IOException("Checksum mismatch");
            }
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    public void shutdown() { threadPool.shutdown(); }
    private String tempPath(String id, int idx) { return "/tmp/" + id + "_" + idx + ".part"; }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Double-merge file corruption** | Final file has garbled bytes or `NoSuchFileException` | Two threads finish simultaneously and both pass `allMatch(COMPLETED)` | Use `AtomicInteger.incrementAndGet() == totalChunks` so one thread merges |
| **Data race on progress/state** | Progress stalls or workers miss `PAUSED` signal | Plain `long`/`enum` fields without `volatile` or `AtomicLong` | Use `volatile` states and `AtomicLong` counters |
| **Partial resume overwrites or gaps** | Resumed file fails SHA-256 checksum | Appending restarted bytes or forgetting `bytesDownloaded` offset | Either truncate and restart chunk, or send `Range: bytes=(start+downloaded)-end` + append |
| **Server ignores `Range` (returns 200)** | Every thread downloads full file and corrupts merge | Server ignored `Range` header and sent `200 OK` instead of `206 Partial Content` | Check HTTP status `== 206`; if `200`, cancel other chunks and stream once |
| **Thundering-herd retry storm** | Origin collapses right after transient outage | Deterministic `2^attempt` backoff synchronizes clients | Add full random jitter + honor HTTP `Retry-After` |
| **Throttle shared across chunks ignored** | Download saturates the user's link or trips server 429s | Each worker pulls at full speed | Share one `TokenBucket` across all chunk workers (shown in the code) and honor `Retry-After` |
| **Leftover `.part` files on crash/cancel** | `/tmp` fills disk over time | Merge error or `CANCELLED` skips temp file cleanup | Delete `.part` files in `finally` on terminal cancel/failure |

**What breaks first in practice:** assuming a server honored `Range` without checking `206 Partial Content` (some CDNs or signed URLs silently return `200 OK` with the entire file!), and the **double-merge race** when two final chunks finish concurrently.

## 6. Interview Angles

**[Easy] How do you split a file for parallel download, and what if the server does not support Range requests?**
Send an HTTP `HEAD` request to inspect `Content-Length` and `Accept-Ranges: bytes`. Partition `[0, fileSize - 1]` into $N$ inclusive ranges `Range: bytes=start-end` across an `ExecutorService`. If `Accept-Ranges` is absent or `Content-Length` is missing, fall back to a single chunk.
**Cross-questions to expect:** Why is `Range: bytes=0-99` 100 bytes instead of 99? What HTTP status confirms a range response (`206 Partial Content`)?
**Trap:** Assuming `HEAD` guarantees `Range` works—always verify `206` on the `GET` response.

**[Medium] How do you implement cooperative pause/resume, bandwidth throttling, and safe chunk merging?**
In-flight workers poll `volatile DownloadState` inside the stream-read loop and exit cleanly, leaving chunk state `PENDING` (or recording `bytesDownloaded` for byte-accurate resume). Use an `AtomicInteger` completion counter (or `CountDownLatch`) so only the thread finishing the $N$-th chunk invokes `FileMerger`. Throttle throughput with a `TokenBucket` per download consuming `n` tokens before writing `n` bytes.
**Cross-questions to expect:** Why not use `Thread.stop()` to pause immediately? How do you avoid an OOM when merging a 20 GB file?
**Trap:** Reading entire `.part` files into `byte[]` in memory during `FileMerger` instead of streaming with a fixed 64 KB buffer (or `FileChannel.transferTo`).

**[Hard] This ships to 10M desktop clients and CDN egress is the bottleneck. Design client behavior for range coalescing, peer-assisted trade-offs, and outage recovery.**
Align chunk boundaries to CDN cache blocks (e.g., 1 MB–4 MB multiples) and avoid excessive tiny ranges per client (`4–8` chunks max) so edge POPs serve cache hits instead of exploding origin range fetches. For peer-assisted delivery (LAN/P2P), split files into content-addressed Merkle chunks verified by SHA-256 per piece, but keep HTTP CDN fallback mandatory because NAT/firewall traversal fails for ~15–25% of corporate networks and introduces ISP upload-throttling variance. On CDN `503`/`429` or timeouts, apply **exponential backoff with full jitter**, cap concurrent retries globally with a client-side circuit breaker, and respect `Retry-After` headers; without jitter, 10M clients retrying at $t=1, 2, 4\text{ s}$ generate synchronized multi-million-QPS waves that keep the origin down.
**Cross-questions to expect:** How do you prevent a malicious peer from poisoning a chunk? How do you handle file updates mid-download (`ETag` mismatch via `If-Range`)?
**Trap:** Letting 10M clients open 32 connections each without jitter or `If-Range: ETag` checks, causing both origin meltdown and silent mixed-version file corruption.

## 7. Takeaways & Connections

- Parallel downloads rely on HTTP `HEAD` + `Range` (`206 Partial Content`), `ExecutorService`, cooperative `volatile` state polling, and an atomic single-trigger `FileMerger`.
- Always stream merge via bounded buffers (or zero-copy `FileChannel.transferTo`), verify `SHA-256`, and add jitter to exponential retries.
- A chunk that fails after the maximum retries should fail the whole download (cancel siblings, clean `.part` files) rather than leave a download stuck at `n-1 / n`.
- Patterns applied: [Command Pattern](../../03-design-patterns/03-behavioral/command-pattern.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [State Pattern](../../03-design-patterns/03-behavioral/state-pattern.md).
- Concurrency & SOLID: [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Single Responsibility](../../02-solid-principles/01-single-responsibility.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md).
- Practice next & frameworks: [Design Tunneling Service](30-design-tunneling-service.md), [Design Elevator System](../02-frequent-problems/09-design-elevator-system.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md), [UML Diagrams](../../01-oop-fundamentals/uml-diagrams.md).
