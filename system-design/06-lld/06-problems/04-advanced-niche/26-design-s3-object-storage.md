---
module: "System Design / Low-Level Design"
topic: "Design S3 Object Storage / File System"
subtopic: "Metadata-data separation, prefix-indexed flat buckets, Composite FS hierarchy, per-bucket ReadWriteLock, ACL fallthrough, and multipart upload"
prerequisites: ["../../03-design-patterns/02-structural/composite-pattern.md", "../../03-design-patterns/02-structural/facade-pattern.md", "../../04-concurrency/concurrency-patterns.md"]
difficulty: "advanced"
tags: ["06-lld", "lld", "s3", "object-storage", "composite", "acl", "java", "concurrency"]
status: "unread"
---

# Design S3 Object Storage / File System

```mermaid
classDiagram
    class StorageService {
        -buckets: Map~String, Bucket~
        +createBucket(caller, name) Bucket
        +putObject(caller, bucket, key, data, contentType, versioned) ObjectMetadata
        +getObject(caller, bucket, key) StorageObject
        +listObjects(caller, bucket, prefix) List
    }
    class Bucket {
        -name: String
        -acl: ACL
        -objects: NavigableMap~String, List~
        -rwLock: ReentrantReadWriteLock
        +put(key, obj) void
        +listByPrefix(prefix) List
    }
    class StorageObject {
        -key: String
        -versionId: String
        -metadata: ObjectMetadata
        -data: byte[]
        -acl: ACL
    }
    class ACL {
        -grants: Map~String, Set~
        +hasPermission(principal, perm) boolean
    }
    class FileSystemEntry {
        <<interface>>
        +getName() String
        +getSize() int
    }
    StorageService "1" *-- "0..*" Bucket
    Bucket "1" *-- "0..*" StorageObject
    Bucket --> ACL
    StorageObject --> ACL
    FileSystemEntry <|.. FileEntry
    FileSystemEntry <|.. DirectoryEntry
    DirectoryEntry o-- FileSystemEntry
```

## 1. The Problem & Intuition

This lesson builds on the [Composite Pattern](../../03-design-patterns/02-structural/composite-pattern.md) for the file tree and the [Facade Pattern](../../03-design-patterns/02-structural/facade-pattern.md) for the service entry point. Asked at Amazon, Dropbox, and Google. Design an S3-style object store supporting buckets, prefix-filtered object CRUD, metadata separated from binary payloads, per-bucket and per-object ACLs, plus optional versioning, multipart uploads, and a Composite hierarchical file-system abstraction.

**Clarifying Q&A and scope:**

- *Flat S3 buckets vs POSIX tree?* S3 buckets are flat maps keyed by path-like strings (`"2024/june/photo.jpg"`) with prefix listing; also contrast how a true hierarchical FS models directories via the `Composite` pattern.
- *Operations?* `createBucket`, `putObject`, `getObject`, `deleteObject`, `listObjects(prefix)`, and ACL checks (`READ`, `WRITE`, `DELETE`).
- *Scale & extensions?* Single-node in-memory/local abstraction with metadata separated from bytes; discuss versioning, multipart upload, and 11-nines durability as extensions.

**Why naive designs break.** Storing raw binary bytes inside the same record/lock as listing metadata forces `HEAD` and `LIST` requests to touch giant payloads. Scanning every key in a `HashMap` for `listObjects(prefix)` degrades linearly as buckets grow to millions of objects instead of using a sorted `NavigableMap` / prefix range scan. And neglecting read-write locking lets concurrent `putObject` and `listObjects` trigger `ConcurrentModificationException`.

## 2. First-Principles Mechanics

### Core entities and metadata-data separation

| Entity | Classification | Responsibility |
|---|---|---|
| `StorageService` | Facade | Entry point enforcing bucket existence and ACL checks before delegating |
| `Bucket` | Aggregate | Owns `ACL`, `TreeMap<String, List<StorageObject>>` (prefix-sorted + versioned), and `ReentrantReadWriteLock` |
| `StorageObject` | Entity | Couples `versionId`, `ObjectMetadata`, opaque `data` reference, and object-level `ACL` |
| `ObjectMetadata` | Value Object | Stores `contentType`, `size`, `etag` (MD5/SHA-256 hex), `tags`, and timestamps independently of bytes |
| `ACL` | Policy Entity | Maps `principal` (or `"*"` public) to `Set<Permission>` (`READ`, `WRITE`, `DELETE`) |
| `MultipartUpload` | Staging Buffer | Collects ordered parts in a `TreeMap<Integer, byte[]>` and assembles atomically on `complete()` |
| `FileSystemEntry` | Composite Interface | Uniform `getSize()` across `FileEntry` (leaf) and `DirectoryEntry` (recursive composite) |

### Patterns applied and concurrency

- **Facade (`StorageService`):** Hides ACL evaluation, checksum hashing, and bucket indexing behind simple `putObject` / `getObject` calls.
- **Composite (`FileSystemEntry`):** For true hierarchical file systems (unlike flat S3), `DirectoryEntry.getSize()` recursively sums `children.values()`, letting callers treat files and nested directories identically.
- **Strategy (`AccessPolicy` / `ACL`):** Evaluates permissions cleanly via bucket-level fallthrough (`bucket.acl` OR `object.acl` OR public `*`), keeping IAM/bucket-policy extensions decoupled.
- **Concurrency (`ReentrantReadWriteLock` per `Bucket`):** Allows concurrent `getObject` / `listObjects` readers in parallel while serializing `putObject` / `deleteObject` writers per bucket without a global lock across all buckets. Using `TreeMap` (`subMap(prefix, prefix + Character.MAX_VALUE)`) turns prefix listing from `O(total_objects)` into `O(log N + matches)`.

## 3. Worked Numerical / Trace Example

1. Alice calls `createBucket("alice", "photos")` -> creates `Bucket("photos")` granting `alice -> {READ, WRITE, DELETE}`.
2. Alice calls `putObject("alice", "photos", "2024/june/vacation.jpg", bytes, "image/jpeg")` -> computes a SHA-256 hex ETag, inserts under `TreeMap` key `"2024/june/vacation.jpg"`.
3. Alice calls `listObjects("alice", "photos", "2024/june/")` -> `TreeMap.subMap("2024/june/", "2024/june/\uffff")` jumps directly to matching keys in `O(log N + k)`.
4. Bob calls `getObject("bob", "photos", "2024/june/vacation.jpg")` -> `bucket.acl("bob", READ)` is `false`, `obj.acl("bob", READ)` is `false`, `isPublic` is `false` -> throws `SecurityException`.
5. Alice grants `"*" -> {READ}` on the object -> Bob retries `getObject` and receives `(bytes, metadata)`.

## 4. Minimal Code / Schema / Execution Pattern

```java
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.NavigableMap;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.ReentrantReadWriteLock;

enum Permission { READ, WRITE, DELETE }

class ObjectMetadata {
    private final String contentType;
    private final long size;
    private final String etag;
    private final Map<String, String> tags;
    private final Instant createdAt;

    public ObjectMetadata(String contentType, long size, String etag, Map<String, String> tags, Instant createdAt) {
        this.contentType = contentType;
        this.size = size;
        this.etag = etag;
        this.tags = tags != null ? Collections.unmodifiableMap(new HashMap<>(tags)) : Collections.emptyMap();
        this.createdAt = createdAt;
    }

    public String getContentType() { return contentType; }
    public long getSize() { return size; }
    public String getEtag() { return etag; }
    public Map<String, String> getTags() { return tags; }
    public Instant getCreatedAt() { return createdAt; }
}

class ACL {
    public static final String PUBLIC_PRINCIPAL = "*";
    private final Map<String, Set<Permission>> grants = new HashMap<>();

    public synchronized void grant(String principal, Set<Permission> permissions) {
        grants.computeIfAbsent(principal, k -> EnumSet.noneOf(Permission.class)).addAll(permissions);
    }

    public synchronized void revoke(String principal, Set<Permission> permissions) {
        Set<Permission> existing = grants.get(principal);
        if (existing != null) existing.removeAll(permissions);
    }

    public synchronized boolean hasPermission(String principal, Permission permission) {
        return grants.getOrDefault(principal, Collections.emptySet()).contains(permission)
            || grants.getOrDefault(PUBLIC_PRINCIPAL, Collections.emptySet()).contains(permission);
    }
}

class StorageObject {
    private final String key;
    private final String versionId;
    private final byte[] data;
    private final ObjectMetadata metadata;
    private final ACL acl;

    public StorageObject(String key, String versionId, byte[] data, ObjectMetadata metadata, ACL acl) {
        this.key = key;
        this.versionId = versionId;
        this.data = data;
        this.metadata = metadata;
        this.acl = acl;
    }

    public String getKey() { return key; }
    public String getVersionId() { return versionId; }
    public byte[] getData() { return data; }
    public ObjectMetadata getMetadata() { return metadata; }
    public ACL getAcl() { return acl; }
}

class Bucket {
    private final String name;
    private final ACL acl = new ACL();
    private final NavigableMap<String, List<StorageObject>> objects = new TreeMap<>();
    private final ReentrantReadWriteLock rwLock = new ReentrantReadWriteLock();

    public Bucket(String name, String owner) {
        this.name = name;
        this.acl.grant(owner, EnumSet.allOf(Permission.class));
    }

    public String getName() { return name; }
    public ACL getAcl() { return acl; }

    public void putVersion(StorageObject obj, boolean versioningEnabled) {
        rwLock.writeLock().lock();
        try {
            if (!versioningEnabled) {
                objects.put(obj.getKey(), new ArrayList<>(List.of(obj)));
            } else {
                objects.computeIfAbsent(obj.getKey(), k -> new ArrayList<>()).add(obj);
            }
        } finally {
            rwLock.writeLock().unlock();
        }
    }

    public Optional<StorageObject> getLatest(String key, String versionId) {
        rwLock.readLock().lock();
        try {
            List<StorageObject> versions = objects.get(key);
            if (versions == null || versions.isEmpty()) return Optional.empty();
            if (versionId == null) return Optional.of(versions.get(versions.size() - 1));
            return versions.stream().filter(v -> v.getVersionId().equals(versionId)).findFirst();
        } finally {
            rwLock.readLock().unlock();
        }
    }

    public boolean deleteKey(String key) {
        rwLock.writeLock().lock();
        try {
            return objects.remove(key) != null;
        } finally {
            rwLock.writeLock().unlock();
        }
    }

    public List<StorageObject> listObjects(String prefix) {
        rwLock.readLock().lock();
        try {
            List<StorageObject> out = new ArrayList<>();
            Map<String, List<StorageObject>> view = (prefix == null || prefix.isEmpty())
                ? objects
                : objects.subMap(prefix, true, prefix + Character.MAX_VALUE, true);
            for (List<StorageObject> versions : view.values()) {
                if (!versions.isEmpty()) out.add(versions.get(versions.size() - 1));
            }
            return out;
        } finally {
            rwLock.readLock().unlock();
        }
    }
}

class MultipartUpload {
    private final String uploadId;
    private final String bucketName;
    private final String key;
    private final String contentType;
    private final Map<Integer, byte[]> parts = new TreeMap<>();

    public MultipartUpload(String uploadId, String bucketName, String key, String contentType) {
        this.uploadId = uploadId;
        this.bucketName = bucketName;
        this.key = key;
        this.contentType = contentType;
    }

    public synchronized void uploadPart(int partNumber, byte[] data) {
        if (partNumber <= 0) throw new IllegalArgumentException("partNumber must be >= 1");
        parts.put(partNumber, data);
    }

    public synchronized byte[] assemble() {
        int total = parts.values().stream().mapToInt(p -> p.length).sum();
        byte[] merged = new byte[total];
        int offset = 0;
        for (byte[] p : parts.values()) {
            System.arraycopy(p, 0, merged, offset, p.length);
            offset += p.length;
        }
        return merged;
    }

    public String getUploadId() { return uploadId; }
    public String getBucketName() { return bucketName; }
    public String getKey() { return key; }
    public String getContentType() { return contentType; }
}

class StorageService {
    private final Map<String, Bucket> buckets = new ConcurrentHashMap<>();
    private final Map<String, MultipartUpload> uploads = new ConcurrentHashMap<>();

    public Bucket createBucket(String owner, String name) {
        Bucket b = new Bucket(name, owner);
        if (buckets.putIfAbsent(name, b) != null) {
            throw new IllegalArgumentException("Bucket already exists: " + name);
        }
        return b;
    }

    public ObjectMetadata putObject(
        String caller, String bucketName, String key, byte[] data, String contentType, boolean versioned
    ) {
        Bucket b = requireBucket(bucketName);
        if (!b.getAcl().hasPermission(caller, Permission.WRITE)) {
            throw new SecurityException(caller + " lacks WRITE on " + bucketName);
        }
        if (key == null || key.isEmpty()) throw new IllegalArgumentException("Empty key");
        String etag = sha256Hex(data);
        ObjectMetadata meta = new ObjectMetadata(contentType, data.length, etag, null, Instant.now());
        b.putVersion(new StorageObject(key, UUID.randomUUID().toString(), data, meta, new ACL()), versioned);
        return meta;
    }

    public StorageObject getObject(String caller, String bucketName, String key, String versionId) {
        Bucket b = requireBucket(bucketName);
        StorageObject obj = b.getLatest(key, versionId)
            .orElseThrow(() -> new IllegalArgumentException("Object not found: " + key));
        boolean allowed = b.getAcl().hasPermission(caller, Permission.READ)
            || obj.getAcl().hasPermission(caller, Permission.READ);
        if (!allowed) throw new SecurityException(caller + " lacks READ on " + key);
        return obj;
    }

    public List<StorageObject> listObjects(String caller, String bucketName, String prefix) {
        Bucket b = requireBucket(bucketName);
        if (!b.getAcl().hasPermission(caller, Permission.READ)) {
            throw new SecurityException(caller + " lacks READ on " + bucketName);
        }
        return b.listObjects(prefix);
    }

    public String initMultipart(String caller, String bucketName, String key, String contentType) {
        Bucket b = requireBucket(bucketName);
        if (!b.getAcl().hasPermission(caller, Permission.WRITE)) throw new SecurityException("Denied");
        String id = UUID.randomUUID().toString();
        uploads.put(id, new MultipartUpload(id, bucketName, key, contentType));
        return id;
    }

    public void uploadPart(String uploadId, int partNo, byte[] data) {
        MultipartUpload up = uploads.get(uploadId);
        if (up == null) throw new IllegalArgumentException("Unknown uploadId");
        up.uploadPart(partNo, data);
    }

    public ObjectMetadata completeMultipart(String caller, String uploadId) {
        MultipartUpload up = uploads.remove(uploadId);
        if (up == null) throw new IllegalArgumentException("Unknown uploadId");
        return putObject(caller, up.getBucketName(), up.getKey(), up.assemble(), up.getContentType(), false);
    }

    private Bucket requireBucket(String name) {
        Bucket b = buckets.get(name);
        if (b == null) throw new IllegalArgumentException("Bucket not found: " + name);
        return b;
    }

    private static String sha256Hex(byte[] data) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(data);
            StringBuilder sb = new StringBuilder();
            for (byte x : hash) sb.append(String.format("%02x", x));
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException(e);
        }
    }
}

// Composite pattern for true hierarchical POSIX file systems
interface FileSystemEntry {
    String getName();
    int getSize();
}

class FileEntry implements FileSystemEntry {
    private final String name;
    private final byte[] content;
    public FileEntry(String name, byte[] content) { this.name = name; this.content = content; }
    @Override public String getName() { return name; }
    @Override public int getSize() { return content.length; }
}

class DirectoryEntry implements FileSystemEntry {
    private final String name;
    private final Map<String, FileSystemEntry> children = new HashMap<>();
    public DirectoryEntry(String name) { this.name = name; }
    public void add(FileSystemEntry e) { children.put(e.getName(), e); }
    @Override public String getName() { return name; }
    @Override public int getSize() {
        return children.values().stream().mapToInt(FileSystemEntry::getSize).sum();
    }
}

public class S3StorageDemo {
    public static void main(String[] args) {
        StorageService ss = new StorageService();
        ss.createBucket("alice", "photos");
        byte[] payload = "vacation-bytes".getBytes(StandardCharsets.UTF_8);
        ObjectMetadata meta = ss.putObject("alice", "photos", "2024/june/vacation.jpg", payload, "image/jpeg", true);
        assert meta.getSize() == payload.length;
        assert ss.listObjects("alice", "photos", "2024/june/").size() == 1;

        boolean denied = false;
        try {
            ss.getObject("bob", "photos", "2024/june/vacation.jpg", null);
        } catch (SecurityException expected) {
            denied = true;
        }
        assert denied;

        // Grant public READ on object
        StorageObject obj = ss.getObject("alice", "photos", "2024/june/vacation.jpg", null);
        obj.getAcl().grant(ACL.PUBLIC_PRINCIPAL, EnumSet.of(Permission.READ));
        assert ss.getObject("bob", "photos", "2024/june/vacation.jpg", null).getData().length == payload.length;

        // Multipart upload assembly in part order (2 then 1)
        String upId = ss.initMultipart("alice", "photos", "video.mp4", "video/mp4");
        ss.uploadPart(upId, 2, "WORLD".getBytes(StandardCharsets.UTF_8));
        ss.uploadPart(upId, 1, "HELLO-".getBytes(StandardCharsets.UTF_8));
        ss.completeMultipart("alice", upId);
        assert new String(ss.getObject("alice", "photos", "video.mp4", null).getData(), StandardCharsets.UTF_8)
            .equals("HELLO-WORLD");

        // Composite FileSystemEntry check
        DirectoryEntry root = new DirectoryEntry("/");
        DirectoryEntry sub = new DirectoryEntry("docs");
        sub.add(new FileEntry("a.txt", new byte[12]));
        root.add(sub);
        root.add(new FileEntry("b.txt", new byte[8]));
        assert root.getSize() == 20;
        System.out.println("S3StorageDemo passed.");
    }
}
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| O(N) prefix listing stall | `listObjects("2024/")` times out on 10M-key buckets | Unsorted `HashMap` scans every key | Use `NavigableMap.subMap(prefix, prefix + MAX_VALUE)` (or LSM/B-tree range index) |
| Concurrent list/put exception | `ConcurrentModificationException` under load | Unsynchronized `TreeMap` read during write | Guard each `Bucket` with `ReentrantReadWriteLock` |
| Metadata reads touch disk blobs | `HEAD` / `LIST` latency spikes | Metadata bundled inside large binary objects | Separate fast metadata index from blob storage path |
| Stale cache / silent corruption | Clients read corrupted bytes | No content integrity digest | Compute and verify `ETag` (MD5/SHA-256) on put/get |
| Multipart overflow | `assemble()` returns a wrong-sized or negative-length array past 2 GB | Part sizes summed with `mapToInt` into an `int` | Sum with `long`, cap object size, and stream parts to disk instead of one `byte[]` |
| Abandoned multipart leak | Disk fills with parts from uploads never completed | No abort or expiry on `MultipartUpload` | Add `abortUpload` and a lifecycle sweep that drops uploads idle for 7 days |
| Prefix upper bound off | `subMap(prefix, prefix + "\uffff")` skips keys with supplementary characters | `\uffff` is not the largest string suffix | Compute the exclusive upper bound by incrementing the prefix's last character |
| Delete skips authorization | Any caller removes an object | `deleteObject` listed in scope but missing from the `DELETE` ACL check in code | Check `DELETE` on bucket and object ACL, as `getObject` does for `READ` |
| Out-of-order multipart bug | Assembled video file corrupted | Parts concatenated in arrival order instead of part number | Buffer in `TreeMap<Integer, byte[]>` keyed by `partNumber` |

**What breaks first in practice:** **O(N) full-bucket scans for prefix listing** and **metadata-payload coupling** as object counts reach millions and object sizes reach gigabytes.

## 6. Interview Angles

**[Easy] How does S3 simulate folders when buckets are flat, and what is the `ETag`?**
S3 has no physical directories—keys are flat strings like `"images/2024/photo.jpg"`, and `listObjects(prefix="images/2024/")` queries keys matching that prefix. The `ETag` is the content digest (SHA-256 in this code; real S3 uses MD5 for single-part uploads) stored in `ObjectMetadata` for integrity verification and `If-None-Match` cache validation.
**Cross-questions to expect:** Why separate `ObjectMetadata` from `data`? How does ACL evaluation fall through from bucket to object?
**Trap:** Storing an actual recursive directory tree inside S3 `Bucket` when asked for flat prefix-keyed object storage.

**[Medium] Compare flat S3 buckets vs the `Composite` pattern for a POSIX file system, and design object versioning + multipart uploads.**
In a true hierarchical FS, `FileEntry` and `DirectoryEntry` implement `FileSystemEntry` so `DirectoryEntry.getSize()` recursively sums child sizes uniformly. For S3 versioning, store `List<StorageObject>` (or a version-keyed map) per key so overwrites append a new `versionId` and deletes insert a tombstone marker. For multipart upload, track `uploadId -> TreeMap<partNumber, byte[]>` so out-of-order parallel part uploads assemble deterministically on `completeMultipart`.
**Cross-questions to expect:** How do you keep `listObjects` fast when buckets hold millions of objects? What lock protects bucket reads vs writes?
**Trap:** Concatenating multipart chunks in arrival order instead of sorting by `partNumber`.

**[Hard] Achieve 11 nines (`99.999999999%`) of durability and transition objects to cold storage without breaking in-flight reads.**
Combine three-AZ replication for hot/small objects (or **Reed-Solomon erasure coding** like `10+4` parity shards across fault domains, cutting storage overhead from 3x to ~1.4x) with continuous background **integrity scrubbers** that verify block checksums and proactively reconstruct degraded shards before correlated disk failures stack up; measure durability continuously via Mean Time To Data Loss (MTTDL) modeling against real Annualized Failure Rates (AFR) and repair bandwidth. For cold-tier lifecycle transitions, write the object to Glacier/cold tier first, atomically flip the metadata storage-class pointer via CAS, and delay deleting the hot replica until a grace period covers all in-flight read leases.
**Cross-questions to expect:** Why does erasure coding hurt small-object write/read tail latency compared to 3-way replication? How do you avoid deleting a hot shard while a streaming GET is mid-transfer?
**Trap:** Claiming "3x replication automatically gives 11 nines" without accounting for bit-rot scrubbing and rebuild time.

## 7. Takeaways & Connections

- HLD counterpart: [HLD Object Storage (S3)](../../../05-hld-problems/03-hard/object-storage.md) for the metadata/data split, erasure coding and durability math; [HLD Google Drive](../../../05-hld-problems/03-hard/google-drive.md) for the sync layer built on top.
- **Separate metadata from bytes** so `HEAD` and `LIST` never read multi-gigabyte payloads.
- **`NavigableMap` + `ReentrantReadWriteLock` per bucket** turns prefix queries into `O(log N + k)` range scans with parallel readers.
- **Composite (`FileSystemEntry`)** models recursive POSIX trees cleanly, while **`TreeMap` parts** keep parallel multipart uploads ordered.

Related: [Composite Pattern](../../03-design-patterns/02-structural/composite-pattern.md), [Facade Pattern](../../03-design-patterns/02-structural/facade-pattern.md), [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Interface Segregation](../../02-solid-principles/04-interface-segregation.md), [Dependency Inversion](../../02-solid-principles/05-dependency-inversion.md), [Concurrency Patterns](../../04-concurrency/concurrency-patterns.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md), [Design Version Control](29-design-version-control.md), [Design LRU Cache](../02-frequent-problems/13-design-lru-cache.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
