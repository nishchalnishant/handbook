---
module: "System Design / Advanced Topics"
topic: "gRPC vs REST vs GraphQL"
subtopic: "API paradigms, Protobuf encoding, HTTP/2 streaming, over-fetching and N+1, DataLoader, hybrid architectures"
prerequisites: ["03-microservices.md"]
difficulty: "intermediate"
tags: ["grpc", "rest", "graphql", "protobuf", "api-design", "dataloader"]
status: "unread"
---

# gRPC vs REST vs GraphQL

```mermaid
flowchart LR
    C["Mobile / Web client"] -->|"REST or GraphQL (JSON)"| G["API gateway / BFF"]
    G -->|"gRPC (Protobuf over HTTP/2)"| O["Order service"]
    G -->|"gRPC (Protobuf over HTTP/2)"| U["User service"]
    O -->|"gRPC"| P["Payment service"]
```

## 1. The Problem & Intuition

Picking the wrong API style shows up as a specific pain: a mobile app downloads a 4 KB user object to render a name and an avatar (over-fetching), a feed screen makes 21 sequential calls (under-fetching), or an internal call path burns CPU parsing JSON at 50,000 requests per second. The three paradigms each remove one of these pains and introduce another. REST optimizes for ubiquity and cacheability, gRPC for efficient typed service-to-service calls, GraphQL for client-shaped queries. The skill being tested is matching the style to the caller (unknown public clients, internal services, or varied first-party frontends), not picking a favorite. Where these sit relative to the edge is covered in [API Gateway](../../02-building-blocks/01-networking/03-api-gateway.md), and the interview-time checklist is in [API Design Template](../../07-interview-templates/01-frameworks/03-api-design-template.md).

## 2. First-Principles Mechanics

### REST

Resources are URLs, HTTP verbs are the operations (GET, POST, PUT, PATCH, DELETE), and status codes carry results. Requests are **stateless** (each carries everything needed), responses to GET are **cacheable** by browsers, proxies, and CDNs (ETag, Cache-Control), and the contract is typically JSON described by optional OpenAPI. Versioning is by URL (`/v1/`) or `Accept` header, which drifts: clients pin to v1 forever and you maintain several versions. Streaming is not native (SSE, long-polling, chunked transfer; see [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md)).

Two structural weaknesses follow from fixed resource shapes. **Over-fetching:** `GET /users/123` returns name, email, avatar, preferences, address, and plan when the client needs two fields. **Under-fetching (N+1 round trips):** a feed of 20 posts with authors needs `GET /posts` plus 20 `GET /users/{id}` calls: 21 round trips.

### gRPC

Protobuf messages over HTTP/2, with a required `.proto` schema that generates client and server stubs in every major language, so a remote call looks like a local function call.

- **Compact encoding:** fields are identified by number, not name, so no field-name strings travel on the wire; integers use varints. Typically 3-10x smaller and faster to parse than JSON.
- **HTTP/2 multiplexing:** many concurrent streams on one TCP connection, binary framing, header compression, no HTTP-level head-of-line blocking.
- **Four call modes:** unary, server streaming, client streaming, bidirectional streaming.
- **Deadlines:** a deadline set at the edge (say 500 ms) propagates across hops, so every downstream call times out within the remaining budget instead of piling up.
- **Streaming mechanics:** streams ride on HTTP/2 flow control, so a slow consumer applies backpressure to the sender instead of exhausting memory. A long-lived stream pins to one backend for its lifetime, so set keepalives and a maximum connection age to force periodic re-balancing, and make clients resume from a cursor after a reconnect.
- **Errors and retries:** gRPC has its own status codes (`DEADLINE_EXCEEDED`, `UNAVAILABLE`, `RESOURCE_EXHAUSTED`) independent of HTTP. Only retry `UNAVAILABLE` (and idempotent methods) with jittered backoff and a retry budget; retrying `DEADLINE_EXCEEDED` after the budget is spent only adds load. Deadlines are absolute in effect: each hop subtracts the time already used, so a 500 ms edge budget leaves ~300 ms for a downstream call after 200 ms of work.
- **Evolution:** add fields with new numbers; never reuse or renumber an existing field number, since that is the breaking change.
- **Limits:** browsers cannot speak raw gRPC (gRPC-Web needs an Envoy-style proxy), payloads are not curl-readable (use `grpcurl`), and schema changes require regenerating stubs. HTTP caching does not apply.

### GraphQL

A query language over a typed schema (SDL) exposed at one endpoint (`POST /graphql`). The client names exactly the fields it wants, across related types, and the server returns exactly that shape. Over-fetching and protocol-level N+1 vanish: one query fetches posts and their authors in one round trip. Versioning is additive: add fields, mark old ones with `@deprecated(reason: "...")`, and track usage until they can be removed. Real-time uses subscriptions (usually WebSocket). Introspection lets tools generate typed clients.

The costs move to the server:

- **Resolver N+1:** `orders { user { name } }` runs the `User` resolver once per order, so 100 orders means 100 DB queries. The fix is **DataLoader**: collect all keys requested in one tick, issue one `WHERE id IN (...)` query, and return results by key.
- **Unbounded queries:** `user { orders { user { orders { ... } } } }` can recurse until the server dies. Enforce depth limits, complexity (cost) analysis, and timeouts.
- **Pagination and federation:** use cursor-based connections (`edges`, `pageInfo`) rather than offsets for lists, and split a large schema across teams with federation (Apollo Federation, or schema stitching) so each service owns its types behind one gateway.
- **Caching:** every query is a POST with a different body, so HTTP caching does not apply by default. Use persisted queries (hash the query, cache by hash, allow GET) or application-level caches (Redis, Apollo client cache).

### Comparison

| | REST | gRPC | GraphQL |
|---|---|---|---|
| Primary use | Public APIs, web backends | Service-to-service | Flexible client queries (mobile, web) |
| Transport | HTTP/1.1 or HTTP/2 | HTTP/2 only | HTTP/1.1 or HTTP/2 |
| Payload | JSON (readable) | Protobuf (binary, compact) | JSON |
| Schema | Optional (OpenAPI) | Required (.proto) | Required (SDL) |
| Type safety | Runtime at best | Compile-time stubs | Schema validation at runtime |
| Streaming | SSE / long-poll | Native (4 modes) | Subscriptions (WebSocket) |
| Browser | Native | Needs gRPC-Web proxy | Native |
| HTTP caching | Native | Not native | Needs persisted queries or app cache |
| Over-fetching | Yes | Yes | No |
| N+1 at protocol | Yes | Yes | No |
| N+1 at server | No | No | Yes (DataLoader) |
| Versioning | URL or header | Field numbers | Additive plus `@deprecated` |

### When to use what

- **REST:** public APIs with unknown clients, debugging by curl and Postman, CDN-cacheable content, simple CRUD.
- **gRPC:** internal microservice calls where latency and throughput matter, bidirectional streaming (telemetry, chat), polyglot services needing a strict contract.
- **GraphQL:** several client types needing different slices of the same hierarchical data, frontend teams iterating without backend endpoint changes, developer platforms (GitHub, Shopify).

Two questions resolve nearly every case. **Who calls this?** Third parties get REST, because they must debug with curl and cache with standard infrastructure; your own services get gRPC, because you control both ends and can take binary encoding and codegen, where breaking the contract becomes a compile error rather than a production 500. **Who initiates?** If the server must push, request/response is the wrong shape whatever the answer to the first question: SSE for one-directional flows (live scores, notifications; plain HTTP, reconnects natively, traverses proxies) and WebSocket only when the client must also push on the same connection (chat, collaborative editing). Answering "REST" reflexively in a design with heavy internal fan-out is a missed signal. A related status-code cost: GraphQL returns `200` with an `errors` array, which blinds proxies, monitors and retry logic that key off status codes (see [API Design Contracts](../../02-building-blocks/05-composition/02-api-design-contracts.md)).

### Hybrid architectures

- **gRPC inside, REST outside** (most common at scale): Mobile/Web to REST gateway or BFF (Backend for Frontend) to gRPC microservices. Internals get efficiency; the edge gets browser compatibility.
- **GraphQL at the edge:** clients talk to a GraphQL gateway, which is a thin aggregation layer calling REST or gRPC services.
- **REST for CRUD plus gRPC streaming:** different protocols for different access patterns of the same service.

## 3. Worked Numerical / Trace Example

### Protobuf vs JSON payload

Encode `ChargeRequest { string order_id = 1; int64 amount_cents = 2; string currency = 3; }` with order_id `"o-111"`, amount_cents `5998`, currency `"USD"`.

Each field costs a 1-byte tag `(field_number << 3) | wire_type`, then data:

```text
field 1 (string): tag 0x0A, length 5, "o-111"        -> 1 + 1 + 5 = 7 bytes
field 2 (varint): tag 0x10, 5998 as varint:
    5998 = 0b1011101101110 -> low 7 bits 0x6E | 0x80 = 0xEE, then 5998 >> 7 = 46 = 0x2E -> 2 bytes
                                                       -> 1 + 2 = 3 bytes
field 3 (string): tag 0x1A, length 3, "USD"           -> 1 + 1 + 3 = 5 bytes
total = 7 + 3 + 5 = 15 bytes
```

The equivalent compact JSON `{"order_id":"o-111","amount_cents":5998,"currency":"USD"}` is 57 bytes: about 3.8x larger, mostly field-name text that Protobuf replaces with 1-byte tags. At 50,000 calls/s that is 750 KB/s vs 2.85 MB/s on the wire, before headers.

### N+1 round trips

Feed of 20 posts at a 50 ms client-to-server round trip, with sequential author fetches:

```text
REST:     1 (posts) + 20 (authors) = 21 round trips * 50 ms = 1,050 ms
          (parallelizing the 20 calls still costs ~2 round trips = 100 ms plus connection limits)
GraphQL:  1 request = 50 ms network + server resolver time
Server side with DataLoader: 1 query for posts + 1 batched query for 20 authors = 2 DB queries
          without DataLoader: 1 + 20 = 21 DB queries
```

The N+1 does not disappear in GraphQL; it moves from the network (expensive, user-visible) to the database (cheap to batch).

## 4. Minimal Code / Config / Execution Pattern

REST example:

```http
POST /api/v1/orders
Content-Type: application/json

{ "user_id": "u-123", "items": [{ "product_id": "p-456", "quantity": 2 }], "delivery_address_id": "addr-789" }

201 Created
{ "order_id": "o-111", "status": "pending", "total": 59.98, "estimated_delivery": "2026-07-03" }

GET   /api/v1/orders/o-111
PATCH /api/v1/orders/o-111   { "status": "cancelled" }
```

gRPC schema:

```protobuf
syntax = "proto3";

package orders;

service OrderService {
  rpc CreateOrder (CreateOrderRequest) returns (CreateOrderResponse);
  rpc GetOrder (GetOrderRequest) returns (Order);
  rpc StreamOrderUpdates (GetOrderRequest) returns (stream OrderUpdate);  // server streaming
  rpc BatchGetOrders (stream GetOrderRequest) returns (stream Order);     // bidirectional
}

message OrderItem {
  string product_id = 1;
  int32 quantity = 2;
}

message GetOrderRequest {
  string order_id = 1;
}

message CreateOrderRequest {
  string user_id = 1;
  repeated OrderItem items = 2;
  string delivery_address_id = 3;
}

message CreateOrderResponse {
  string order_id = 1;
  string status = 2;
  double total = 3;
}

message Order {
  string order_id = 1;
  string user_id = 2;
  string status = 3;
  double total = 4;
  int64 created_at = 5;
}

message OrderUpdate {
  string order_id = 1;
  string new_status = 2;
  int64 timestamp = 3;
}
```

Generated Java client with a deadline (propagate it, do not leave calls unbounded):

```java
ManagedChannel channel = ManagedChannelBuilder
    .forAddress("order-service", 9090)
    .usePlaintext()
    .build();

OrderServiceGrpc.OrderServiceBlockingStub stub =
    OrderServiceGrpc.newBlockingStub(channel).withDeadlineAfter(500, TimeUnit.MILLISECONDS);

CreateOrderRequest request = CreateOrderRequest.newBuilder()
    .setUserId("u-123")
    .addItems(OrderItem.newBuilder().setProductId("p-456").setQuantity(2))
    .setDeliveryAddressId("addr-789")
    .build();

CreateOrderResponse response = stub.createOrder(request);
System.out.println("Order created: " + response.getOrderId());

// Server streaming: receive real-time updates
Iterator<OrderUpdate> updates = stub.streamOrderUpdates(
    GetOrderRequest.newBuilder().setOrderId(response.getOrderId()).build());
while (updates.hasNext()) {
    System.out.println("Status: " + updates.next().getNewStatus());
}
```

GraphQL schema and queries:

```graphql
type Query {
  order(id: ID!): Order
  user(id: ID!): User
  orders(userId: ID!, status: OrderStatus): [Order!]!
}

type Mutation {
  createOrder(input: CreateOrderInput!): CreateOrderPayload!
  cancelOrder(orderId: ID!): CancelOrderPayload!
}

type Subscription {
  orderUpdates(orderId: ID!): OrderUpdate!
}

type Order {
  id: ID!
  status: OrderStatus!
  total: Float!
  items: [OrderItem!]!
  user: User!           # resolver fetches User by order.userId
  createdAt: DateTime!
  legacyRef: String @deprecated(reason: "use id")
}

type User {
  id: ID!
  name: String!
  email: String!
  orders: [Order!]!
}

enum OrderStatus { PENDING PROCESSING SHIPPED DELIVERED CANCELLED }
```

```graphql
# Feed component: only what it renders
query FeedQuery {
  orders(userId: "u-123", status: PENDING) {
    id
    status
    total
    items { productName quantity }
  }
}

# Detail screen: different fields, same endpoint
query OrderDetailQuery($orderId: ID!) {
  order(id: $orderId) {
    id
    status
    total
    user { name email }
    items { productId productName quantity price }
    createdAt
  }
}

subscription {
  orderUpdates(orderId: "o-111") {
    newStatus
    timestamp
  }
}
```

DataLoader and depth limiting (server-side JavaScript):

```javascript
// Without DataLoader: N DB queries
Order.user = async (order) => db.query("SELECT * FROM users WHERE id = ?", [order.userId])

// With DataLoader: 1 batched DB query per tick
const userLoader = new DataLoader(async (userIds) => {
    const users = await db.query("SELECT * FROM users WHERE id = ANY(?)", [userIds])
    return userIds.map(id => users.find(u => u.id === id))
})
Order.user = async (order) => userLoader.load(order.userId)

// Reject abusive nesting
import depthLimit from 'graphql-depth-limit'
const server = new ApolloServer({
    validationRules: [depthLimit(7)],  // max 7 levels of nesting
})
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| REST over-fetching | Slow mobile screens, wasted data | Fixed resource shapes | Sparse fieldsets, dedicated BFF endpoints, or GraphQL |
| REST chatty clients | Dozens of calls per screen | Under-fetching across resources | Aggregation endpoint or BFF, batching |
| Version sprawl | Many live API versions | Breaking changes shipped as new URL versions | Additive changes, deprecation policy and usage tracking |
| gRPC from browser fails | Calls blocked or need proxy | No raw HTTP/2 framing in browsers | gRPC-Web with Envoy, or REST/GraphQL at the edge |
| gRPC load imbalance | One backend hot | Long-lived HTTP/2 connection pinned by L4 balancer | L7 or client-side load balancing, mesh |
| Broken Protobuf compatibility | Garbled or zeroed fields after deploy | Renumbered or retyped field | Never reuse numbers; mark removed fields `reserved` |
| GraphQL resolver N+1 | DB QPS spikes with list size | Per-item resolvers | DataLoader batching, joins |
| GraphQL query DoS | Server saturated by one client | Unbounded depth or cost | Depth and complexity limits, persisted-query allowlist, timeouts |
| GraphQL cache misses | CDN offload near zero | POST bodies, per-client shapes | Persisted queries over GET, response caches by operation |
| Cascading timeouts | Latency stacks across hops | No deadline propagation | gRPC deadlines, per-hop budgets |

**What breaks first in practice:** GraphQL resolvers and gRPC connection balancing. A schema that looks clean generates database fan-out the first time a client asks for a list of lists, and gRPC's long-lived multiplexed connections defeat connection-level (L4) balancing, so one backend carries most traffic until you add L7 or client-side balancing. For REST, the first casualty is API versioning discipline.

## 6. Interview Angles

**[Easy] Why use gRPC over REST for internal microservices?**
Protobuf is smaller and faster to parse than JSON, HTTP/2 multiplexes many concurrent calls on one connection, bidirectional streaming is native, generated stubs give compile-time type safety, and deadlines propagate across hops. The trade-offs are no native browser support, a mandatory schema workflow, and binary payloads that are harder to debug.

**Cross-questions to expect:** How do browsers call it? (gRPC-Web proxy, or expose REST at a gateway.) How do you debug? (`grpcurl`, reflection.) What does HTTP/2 multiplexing fix? (Connection overhead and HTTP-level head-of-line blocking; TCP-level blocking remains.)

**Trap:** Claiming gRPC is always faster; for large payloads or public clients the difference is small and tooling costs dominate.

**[Medium] A mobile team says REST returns too much data and needs too many calls. What do you recommend?**
GraphQL fits: clients select exact fields (no over-fetching) and one query spans related entities (no multi-call under-fetching). Be explicit about the cost: resolver N+1 (fix with DataLoader), query depth and complexity limits, and weaker HTTP caching (persisted queries). A lighter alternative is a BFF with screen-shaped REST endpoints.

**Cross-questions to expect:** How do you cache? How do you stop expensive queries? How do you authorize per field? When is a BFF better than GraphQL?

**Trap:** Saying GraphQL removes N+1 entirely; it moves it to the resolver layer.

**[Hard] Design the API layer for a product with a public developer API, a web and mobile app, and 40 internal microservices.**
Internal: gRPC with shared `.proto` repos, deadlines, retries with idempotency, and mesh-level L7 balancing. Edge: a gateway terminating TLS, authn, and rate limiting, exposing REST for the public API (cacheable, curl-able, stable versioning) and optionally a GraphQL layer or BFFs for first-party clients that aggregates gRPC calls. Enforce schema compatibility checks in CI, propagate deadlines and trace IDs, and cap GraphQL cost. Real-time updates use server-streaming gRPC internally and WebSocket or SSE at the edge.

**Cross-questions to expect:** How do you evolve a Protobuf schema safely? (Add-only, reserved numbers.) How do you version GraphQL vs REST? (Additive plus `@deprecated` vs `/v2`.) What if the BFF becomes a bottleneck? (Scale it statelessly, split per client type.)

**Trap:** Exposing internal gRPC contracts directly to third parties, which couples their integrations to your internal schema churn.

## 7. Takeaways & Connections

- Match style to caller: REST for public and cacheable, gRPC for internal and streaming, GraphQL for varied first-party clients.
- Protobuf wins on size via field-number tags and varints (15 vs 57 bytes in the example); HTTP/2 wins on multiplexing.
- GraphQL moves N+1 from the network to the resolver; DataLoader, depth limits, and persisted queries are mandatory companions.
- Hybrids are the norm: gRPC inside, REST or GraphQL at the edge through a gateway or BFF.
- Ask who calls and who initiates: third parties get REST, internal fan-out gets gRPC, server push gets SSE (or WebSocket if bidirectional).
- Related: [Distributed Toolkit](02-distributed-concepts.md) (deadlines and idempotency), [Microservices](03-microservices.md), [API Gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [WebSockets and SSE](../../02-building-blocks/01-networking/06-websockets-sse.md), [API Design Template](../../07-interview-templates/01-frameworks/03-api-design-template.md), [Retry and Idempotency](../../09-patterns/02-architecture-and-scaling/03-retry-and-idempotency.md), [API Design Contracts](../../02-building-blocks/05-composition/02-api-design-contracts.md).
