---
module: "System Design / Reference"
topic: "Cloud Services Cheat Sheet"
subtopic: "AWS, GCP and Azure service equivalents, storage selection, and managed-service properties"
prerequisites: ["numbers-to-know.md", "../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md"]
difficulty: "intermediate"
tags: ["cloud", "aws", "gcp", "azure", "reference", "storage", "managed-services"]
status: "unread"
---

# Cloud Services Cheat Sheet

```mermaid
flowchart LR
    A["Workload requirement"] --> B{"Access pattern"}
    B -->|"Whole objects (HTTP)"| C["Object: S3 / GCS / Blob"]
    B -->|"Random block I/O (one host)"| D["Block: EBS / PD / Disk"]
    B -->|"Shared POSIX (many hosts)"| E["File: EFS / Filestore / Files"]
```

## 1. The Problem & Intuition

An interviewer says "design this on AWS" and you freeze on a service name, or you say "a managed queue" for the third time and the interviewer asks which one. The opposite failure is just as common: reciting vendor names where the design question is about the property you need (ordering, replay, strong consistency). The right habit is to reason in generic components first ("a durable queue with at-least-once delivery"), then map to the vendor product when asked. This sheet is that map, plus the handful of properties per service that change a design decision.

The mapping is approximate by design. Names correspond, but limits, consistency modes, and pricing do not. Treat each row as "same job, check the limits," and spend your interview time on the properties in §2.

## 2. First-Principles Mechanics

### Compute

| Category | AWS | GCP | Azure | Notes |
|---|---|---|---|---|
| Virtual machines | EC2 | Compute Engine | Azure VMs | AWS has the largest market share |
| Managed Kubernetes | EKS | GKE | AKS | GKE pioneered the managed model; all three are production-grade |
| Serverless functions | Lambda | Cloud Run functions (formerly Cloud Functions) | Azure Functions | Same concept, different limits |
| Serverless containers | Fargate | Cloud Run | Container Apps | Cloud Run has the best developer experience |
| Batch processing | AWS Batch | Cloud Batch | Azure Batch | |
| VM auto-scaling | EC2 Auto Scaling Group | Managed Instance Group | VM Scale Set | |

Lambda versus Fargate: Lambda for event-driven work shorter than 15 minutes; Fargate (or Cloud Run) for long-running containers. Use managed services when operations overhead exceeds engineering cost (most organisations under roughly 500 engineers). Self-host when cost at scale exceeds the managed price or you need deep configuration control. For Kubernetes operations see [../../devops/](../../devops/README.md).

### Storage

| Category | AWS | GCP | Azure | Notes |
|---|---|---|---|---|
| Object | S3 | GCS | Blob Storage | S3 is the reference implementation |
| Block (SSD) | EBS | Persistent Disk | Azure Disk | EBS gp3: 3K IOPS baseline, up to 16K IOPS and 16 TiB per volume |
| File (NFS) | EFS | Filestore | Azure Files | Shared across hosts |
| Archive | S3 Glacier | Archive Storage | Archive Tier | Glacier Deep Archive takes hours; GCS Archive reads in milliseconds but bills a retrieval fee |
| Local NVMe (ephemeral) | Instance Store | Local SSD | Temp Disk | High IOPS, data lost on stop |

S3 properties that matter in a design:

```text
Durability:   99.999999999% (11 nines), 3+ AZ replication
Availability: 99.99% (standard tier)
Latency:      first byte ~100-200 ms for S3 Standard (S3 Express One Zone is single-digit ms)
Consistency:  strongly consistent for reads after writes and for lists since Dec 2020
Use for:      static assets, backups, data lake, model artifacts
```

"Why S3 over self-hosted storage?" Eleven nines of durability, no operations, pay-per-use.

### Databases

| Category | AWS | GCP | Azure | Notes |
|---|---|---|---|---|
| Managed relational | RDS PostgreSQL/MySQL | Cloud SQL | Azure Database for PostgreSQL | Managed, easy ops |
| Cloud-native relational | Aurora PostgreSQL | AlloyDB | (none; Azure Database for PostgreSQL) | Aurora is AWS-proprietary, advertised as several times faster than RDS |
| Auto-scaling relational | Aurora Serverless v2 | (AlloyDB scales storage; compute is resized) | Azure SQL Hyperscale | Serverless v2 scales compute automatically |
| Global distributed SQL | Aurora Global (single writer region) | Spanner | Cosmos DB (multi-region writes, tunable consistency) | Spanner is the strongly consistent reference; CockroachDB and YugabyteDB are self-managed options |
| Key-value / wide-column | DynamoDB | Firestore / Bigtable | Cosmos DB | Serverless / managed |
| In-memory cache | ElastiCache (Redis) | Memorystore | Azure Cache for Redis | Managed Redis |
| Document | DocumentDB | Firestore | Cosmos DB (MongoDB API) | DynamoDB also works as a document store |

```text
Aurora vs RDS
  Aurora: storage shared across 6 copies in 3 AZs, auto-grows to 128 TB
          up to 15 read replicas (RDS: 5, up to 15 on newer engines); 128 TiB storage; failover about 30 s (RDS Multi-AZ: about 1-2 min)
          cost ~20% above RDS
  RDS:    single-server Postgres/MySQL with managed ops; pick when you do
          not need Aurora's scale and want lower cost

DynamoDB
  On-Demand (per request) or Provisioned (WCU/RCU); single-digit ms at any scale
  Global Tables: multi-region active-active; item max 400 KB
  Partition key: high cardinality (userId) good; createdAt bad (hot partition)
  DAX: in-memory cache in front, microsecond reads

Bigtable
  Wide-column (HBase lineage); one indexed row key, so design it for scans
  Column families group related columns; < 10 ms row reads
  Use: time series, IoT, analytics over billions of rows
  Not for: ad-hoc queries (no secondary indexes) or small datasets
```

"When would you use Spanner?" When you need global strong consistency with SQL and accept higher cost and latency.

### Messaging and streaming

| Category | AWS | GCP | Azure | Notes |
|---|---|---|---|---|
| Queue | SQS | Cloud Tasks / Pub/Sub | Service Bus | SQS is the simple queue |
| Pub/sub fan-out | SNS | Pub/Sub | Event Grid | |
| Event streaming | Kinesis Data Streams | Pub/Sub | Event Hubs | Kafka-compatible options |
| Managed Kafka | MSK | Google Cloud Managed Service for Apache Kafka | Event Hubs (Kafka protocol) | |

```text
SQS     at-least-once; Standard = no ordering, FIFO = ordered
        max message 256 KB (raised to 1 MiB in 2025); default retention 4 days, up to 14; job queues, decoupling
SNS     pushes to many SQS/Lambda/HTTP subscribers; no persistence, so a down
        subscriber loses the message; notifications and fan-out
Kinesis ordered partitioned stream; replay 24 h default, up to 365 days extended;
        independent consumers; real-time analytics, event sourcing, CDC
```

For delivery semantics and retries, see [../09-patterns/](../09-patterns/README.md).

### Networking, CDN and security

| Category | AWS | GCP | Azure | Notes |
|---|---|---|---|---|
| CDN | CloudFront | Cloud CDN | Azure CDN / Front Door | CloudFront Functions / Lambda@Edge for edge compute |
| L7 load balancer | ALB | Cloud Load Balancing | Application Gateway | |
| L4 load balancer | NLB | Cloud Load Balancing | Azure Load Balancer | Ultra-low latency |
| API gateway | API Gateway / AppSync | API Gateway / Apigee | API Management | |
| Private network | VPC | VPC | Virtual Network | |
| DNS | Route 53 | Cloud DNS | Azure DNS | Route 53: health checks + GeoDNS |
| Private connectivity | Direct Connect / PrivateLink | Cloud Interconnect | ExpressRoute | |
| IAM | IAM | Cloud IAM | Azure RBAC + AAD | |
| Secrets | Secrets Manager / Parameter Store | Secret Manager | Key Vault | |
| Keys | KMS | Cloud KMS | Key Vault | |
| Certificates | ACM | Certificate Manager | Key Vault certificates | |
| WAF | WAF (ALB/CloudFront) | Cloud Armor | Azure WAF | |
| DDoS | Shield Standard / Advanced | Cloud Armor | DDoS Protection | |

```text
CloudFront: origins S3/ALB/EC2/custom; behaviors by path (/api/* no cache,
  /static/* cache 1 year); CloudFront Functions at the PoPs and Lambda@Edge at regional edge caches (auth, rewrites, A/B);
  cache key by headers/query/cookies; price class All / 200 / 100 (US+Europe)
AWS IAM: least privilege; roles over users (no long-lived credentials);
  resource policies (S3, SQS); condition keys (source IP, MFA, time);
  Service Control Policies as org-wide guardrails
```

### Observability, ML and data

| Category | AWS | GCP | Azure |
|---|---|---|---|
| Metrics / dashboards / alerts | CloudWatch | Cloud Monitoring | Azure Monitor |
| Tracing | X-Ray | Cloud Trace | Application Insights |
| Logging | CloudWatch Logs | Cloud Logging | Log Analytics |
| ML platform | SageMaker | Vertex AI | Azure ML |
| Data warehouse | Redshift | BigQuery | Synapse (overlapping with Fabric) |
| Data lake | S3 + Athena | GCS + BigQuery | Data Lake + Synapse |
| Stream processing | Managed Service for Apache Flink (formerly Kinesis Data Analytics) | Dataflow | Stream Analytics |
| Batch ETL | Glue | Dataflow | Data Factory |
| LLM APIs | Bedrock | Vertex AI (Gemini) | Azure OpenAI |

```text
BigQuery: serverless; $6.25/TB scanned on demand (columnar, only touched columns);
  seconds for GB scale, minutes for TB scale; partition by date, cluster within;
  streaming inserts < 1 s freshness (batch load 1-2 min); best for ad-hoc analytics
```

### Service selection matrix

| Workload | AWS / GCP / Azure |
|---|---|
| 100K+ writes/s, flexible schema | DynamoDB / Bigtable / Cosmos DB |
| ACID, complex queries | Aurora PostgreSQL / AlloyDB / Azure PostgreSQL |
| Global strong consistency, SQL | Spanner / CockroachDB (multi-cloud) / Cosmos DB strong mode |
| Leaderboards, sessions, cache | ElastiCache / Memorystore / Azure Cache for Redis |
| Event streaming with replay | Kinesis / Pub/Sub / Event Hubs (or managed Kafka) |
| Full-text search | OpenSearch / Elasticsearch / Azure AI Search |
| Objects behind a CDN | S3 + CloudFront / GCS + Cloud CDN / Blob + CDN |
| Serverless HTTP APIs | Lambda + API Gateway / Cloud Run / Container Apps |

## 3. Worked Numerical / Trace Example

Workload: a photo service with 5M uploads/day at 2 MB each, a 10:1 read-to-write ratio, 20 app servers that share a 200 GB configuration and template directory, and a metadata database needing 5K IOPS. Which storage goes where?

1. Upload rate: 5M / 86,400 s ≈ 58 uploads/s average; with a 3x peak factor, about 174/s.
2. Ingest bandwidth: 174 x 2 MB ≈ 348 MB/s ≈ 2.8 Gbps at peak.
3. Daily volume: 5M x 2 MB = 10 TB/day; yearly 10 x 365 = 3,650 TB ≈ 3.65 PB/yr.
4. Block storage test: at the 16 TiB gp3 maximum, 3.65 PB is about 228 volumes, each attached to one host with no cross-host sharing. That is unmanageable, so photos are not block data.
5. File storage test: EFS shares across hosts, but the photos need HTTP delivery and PB-scale, not POSIX semantics. Reject for photos.
6. Object storage: S3 holds 3.65 PB/yr with 11 nines durability and no capacity planning. Verdict: photos go to S3, and old ones tier to Glacier (hours-to-days retrieval is acceptable for cold photos).
7. Reads: 10 x 174 = 1,740 reads/s x 2 MB ≈ 3.5 GB/s ≈ 28 Gbps at peak. With S3 Standard first-byte latency of 100-200 ms, put CloudFront in front so hot photos are served from the edge.
8. Metadata DB: 5K IOPS is well under one gp3 volume's 16K IOPS, so one EBS volume (or RDS/Aurora backed by it) suffices, with headroom of 11K IOPS.
9. Shared 200 GB config: needs POSIX and cross-host sharing, which is EFS (Filestore/Azure Files elsewhere).

Result: S3 + CloudFront for photos, EBS-backed relational DB for metadata, EFS for the shared directory. Prices are intentionally omitted because they are not in this sheet; look up current price lists before quoting cost.

## 4. Minimal Code / Config / Execution Pattern

A least-privilege IAM policy for the upload service (writes only to its prefix, TLS required):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::photos-prod/uploads/*",
      "Condition": {"Bool": {"aws:SecureTransport": "true"}}
    }
  ]
}
```

A CloudFront-style cache behavior expressed as intent: `/static/*` cache one year, `/api/*` no cache, selected by path pattern.

A DynamoDB table with a high-cardinality partition key:

```bash
aws dynamodb create-table --table-name photos \
  --attribute-definitions AttributeName=userId,AttributeType=S AttributeName=photoId,AttributeType=S \
  --key-schema AttributeName=userId,KeyType=HASH AttributeName=photoId,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Hot DynamoDB partition | Throttling despite spare table capacity | Low-cardinality key such as `createdAt` | Use `userId`-style keys; add write sharding suffix |
| S3 on a latency-critical path | p99 above 100 ms | First-byte latency 100-200 ms | Cache in CloudFront, Redis, or DAX-style layer |
| Lost SNS message | Subscriber misses events during downtime | SNS has no persistence | Fan out SNS to SQS queues per consumer |
| Block volume used as shared store | Cannot mount on several hosts | EBS is single-host | Use EFS/Filestore or object storage |
| Ephemeral NVMe holds state | Data gone after stop | Instance Store is not durable | Treat as cache; replicate or use EBS |
| Vendor-name answer | Interviewer probes properties you did not state | Names given without requirements | State the property first, then the service |

What breaks first in practice: partition-key hot spots and treating "equivalent" services as identical. Limits (message size, retention, IOPS, consistency modes) differ across vendors even where names correspond, so check them before promising a design is portable.

## 6. Interview Angles

**[Easy] What is the AWS equivalent of GCP Pub/Sub and Azure Service Bus?** Pub/Sub maps to SNS (fan-out) and Kinesis (streaming); Service Bus maps to SQS for queues. Name the property you need (fan-out, ordering, replay) before the product.
**Cross-questions to expect:** Which of these persists messages? SQS and Kinesis do; SNS does not.
**Trap:** Treating SNS as a durable queue.

**[Medium] Lambda or Fargate for an image-processing worker?** Lambda for event-driven jobs under 15 minutes with spiky traffic; Fargate or Cloud Run for long-running or steady containers.
**Cross-questions to expect:** What changes at sustained high load? Managed cost can exceed self-hosted at scale.
**Trap:** Ignoring the 15-minute limit.

**[Hard] When would you choose Spanner or Aurora Global over RDS?** For global strong consistency with SQL (Spanner) or multi-region read scale with fast failover (Aurora); accept higher cost and latency. RDS suffices when you do not need that scale and want lower cost.
**Cross-questions to expect:** Failover times (Aurora under 30 s versus 1-2 min for RDS), replica limits (15 versus 5).
**Trap:** Claiming strong consistency is free; it costs cross-region latency.

## 7. Takeaways & Connections

- Reason in generic components, then map to vendors; know each service's limiting property.
- Pick storage by access pattern: object for HTTP and scale, block for single-host random I/O, file for shared POSIX.
- Key hot spots: partition keys, S3 first-byte latency, SNS non-persistence.
- Related: [numbers-to-know](numbers-to-know.md), [decision trees](decision-trees.md), [capacity estimation](../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md), [database selection tree](../07-interview-templates/02-cheat-sheets/03-database-selection-tree.md), [patterns](../09-patterns/README.md), [ML system design](ml-system-design.md).
