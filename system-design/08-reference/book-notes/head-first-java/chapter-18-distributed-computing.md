---
module: "System Design / Reference"
topic: "Book Summaries"
subtopic: "Head First Java: Ch 18, Distributed Computing"
difficulty: "intermediate"
tags: ["08-reference", "system-design", "book-notes", "java", "rmi", "rpc", "servlets"]
status: "unread"
---

# Ch 18: Distributed Computing

The point: once a program spans machines, a method call becomes a network call, and that changes failure behavior. The book teaches RMI, servlets, and Jini, which are all obsolete as written. The durable lesson is the stub-and-proxy idea behind every RPC system, plus the fact that remote calls fail in ways local calls do not.

## RMI, the original idea

RMI lets a client call methods on an object living in another JVM as if it were local.

- You define a remote interface (extends `Remote`; every method declares `RemoteException`).
- The server implements it and registers an instance under a name in the RMI registry.
- The client looks up the name and receives a stub: a generated proxy implementing the same interface. Calling it serializes arguments, sends them over a socket, and unmarshals the result. A skeleton on the server side dispatched the call (modern RMI no longer needs it).

That is the [proxy pattern](../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md) applied across a network, and it is the template for gRPC stubs, Thrift, and OpenAPI-generated clients.

## Why RMI is obsolete

It is Java-only, depends on Java serialization (with its [security problems](chapter-14-saving-objects.md)), is awkward through firewalls and load balancers, and has no schema evolution story. Remote object references pin you to one server instance, which fights horizontal scaling. Almost nobody starts a new system with it.

## What replaced it

| Book's tool | Today | Notes |
|---|---|---|
| RMI | gRPC (Protobuf over HTTP/2), or REST/JSON | gRPC for internal service calls with typed contracts and streaming; REST for public APIs |
| Servlets | Spring MVC / Spring Boot, Jakarta EE, Javalin | A servlet is still the layer underneath: request in, response out, container manages threads |
| Jini service discovery | Kubernetes services, Consul, Eureka | See service discovery |
| EJB | Spring beans, plain services | |

A modern servlet-style handler is one annotated method that maps an HTTP request to a method call; the container pools threads (or uses virtual threads) and you write stateless code.

## What the stub idea hides

A proxy that looks local invites the "fallacies of distributed computing": the network is not reliable, latency is not zero, and a call can succeed on the server while the client sees a timeout. Design remote interfaces to be coarse-grained (one call, not twenty chatty ones), idempotent where retries are possible, and equipped with timeouts. Do not pass live object references; pass data.

## Where this shows up in the handbook

- Gateways and entry points for services: [API gateway](../../../02-building-blocks/01-networking/03-api-gateway.md)
- Finding services dynamically: [service discovery](../../../02-building-blocks/01-networking/04-service-discovery.md)
- Network basics: [networking](../../../01-foundations/02-hardware-and-networking/02-networking.md)
- Timeouts and retry behavior: [overload control and timeouts](../../../03-scaling/06-overload-control-and-timeouts.md)
- Proxy: [proxy-pattern](../../../06-lld/03-design-patterns/02-structural/proxy-pattern.md)
- Previous: [Ch 17](chapter-17-release-your-code.md). Next: [Appendix A](appendix-a-additional-topics.md)
