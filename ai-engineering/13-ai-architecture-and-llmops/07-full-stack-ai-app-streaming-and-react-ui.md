---
module: "12 — AI System Architecture, Optimization & LLMOps"
topic: "Full-Stack AI Apps"
subtopic: "SSE Streaming Protocol, FastAPI Backend, React/Next.js Chat UI, Cancellation & Safe Rendering"
prerequisites: ["12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md", "01-python-and-api-foundations/02-async-concurrency-and-resilience.md"]
difficulty: intermediate
tags: ["full-stack", "sse", "streaming", "fastapi", "react", "nextjs", "ai-ux"]
status: unread
---

# Full-Stack AI App: Streaming API & React UI

```mermaid
flowchart LR
    U["Browser (React chat UI)"] -->|"POST /api/chat"| B["Next.js route (BFF: auth, quotas)"]
    B -->|"POST /v1/chat/stream"| A["FastAPI agent service"]
    A -->|"stream=true"| M["LLM provider"]
    M -.->|"token deltas"| A
    A -.->|"SSE: meta / token / tool / done"| B
    B -.->|"SSE passthrough"| U
    U -->|"Stop: AbortController"| B
```

## 1. The Problem & Intuition

Most "agentic applications (full stack)" roles want one engineer who can take an LLM feature from the model call to the button the user clicks. The backend half is familiar to ML engineers; the front-end half is where the interview surprises them.

Notice what breaks with the naive version, a `POST /chat` that returns the whole answer as JSON:

- A 600-token answer at 40 tokens per second takes 15 seconds. The user stares at a spinner and assumes it's broken. [Latency engineering](04-latency-engineering-and-ai-ux.md) shows that streaming cuts *perceived* latency to the time to first token (TTFT), often under a second.
- The user hits "Stop" after two lines. Without cancellation wired end to end, the server keeps generating, and you pay for the other 590 tokens.
- An agent calls three tools before answering. A JSON response shows nothing for 20 seconds; a streamed event protocol can show "Searching policies..." as it happens.
- The model emits markdown containing `<img src=x onerror=...>` copied from a retrieved web page. Rendering it as raw HTML is a cross-site scripting hole.

So a full-stack AI app needs four things the classic request/response app doesn't: a **streaming event protocol**, **end-to-end cancellation**, **incremental UI state**, and **safe rendering of untrusted model output**.

## 2. First-Principles Mechanics

### 2.1 Choosing the transport

| Transport | Direction | Reconnect | Through proxies/CDNs | Fit for LLM chat |
|---|---|---|---|---|
| Plain JSON response | One shot | N/A | Easy | Only for short, non-interactive calls |
| Server-Sent Events (SSE) | Server to client | Built in (`Last-Event-ID`) | Usually fine; disable buffering | **Default choice**: one request, a stream of events back |
| WebSocket | Both ways | Manual | Needs upgrade support | Voice, collaborative editing, real-time control |
| Chunked fetch stream (NDJSON) | Server to client | Manual | Fine | Same as SSE when you need POST bodies with `fetch` |

SSE is text over a normal HTTP response with `Content-Type: text/event-stream`. Each event is lines of `event:` and `data:` followed by a blank line. The browser's `EventSource` only supports GET, so chat clients usually `fetch` a POST and parse the SSE stream themselves.

### 2.2 Design the event protocol, not just tokens

Stream typed events so the UI can render more than text:

| Event | Payload | UI action |
|---|---|---|
| `meta` | message id, model | Create assistant bubble |
| `token` | text delta | Append to bubble |
| `tool_start` | tool name, args summary | Show "Searching..." chip |
| `tool_end` | status, short result | Collapse chip, show citation |
| `error` | code, retryable | Show retry button |
| `done` | usage tokens, cost, finish reason | Stop spinner, enable input |

### 2.3 Cancellation must cross every hop

Browser `AbortController` closes the fetch; the Next.js route sees its request signal abort and closes the upstream request; FastAPI sees the client disconnect (`await request.is_disconnected()`) and exits the generator, which closes the provider stream. Break any link and you keep paying.

### 2.4 Backend-for-frontend (BFF)

The browser never calls the model provider or holds provider keys. A Next.js route handler (or any thin server) authenticates the user, attaches the user id and tenant, applies per-user rate limits, and proxies the stream to the agent service. That keeps secrets server-side and gives one place to enforce quotas.

### 2.5 Incremental UI state

Keep messages as an array of `{id, role, parts}`; append token deltas to the last assistant message. At 50 to 100 tokens per second, re-rendering on every token is fine for short answers but janky for long ones with markdown parsing; batch deltas per animation frame (about 16 ms).

### 2.6 Rendering untrusted output

Model output is untrusted input: it can echo injected HTML from retrieved documents. Render markdown with a renderer that does **not** allow raw HTML (or sanitises it), never `dangerouslySetInnerHTML` on model text, and open links with `rel="noopener noreferrer"`.

## 3. Worked Numerical / Trace Example

Answer of 600 tokens; provider TTFT 700 ms; 40 tokens/s decode; network RTT 60 ms browser to BFF to service.

**Non-streaming:** time to anything visible $= 0.7 + 600/40 + 0.06 = 15.76$ s.

**Streaming:** time to first visible token $= 0.7 + 0.06 = 0.76$ s. Total time is unchanged (15.76 s), but the user is reading from 0.76 s. Reading speed is about 4 to 5 words per second, roughly the decode speed, so the stream never makes them wait after the first second.

**Cancellation savings.** Users stop 15% of answers on average after about 120 tokens. Per 1,000 answers at \$15 per million output tokens:

- Without end-to-end cancellation: $1000 \times 600 = 600{,}000$ tokens, \$9.00.
- With it: $850 \times 600 + 150 \times 120 = 510{,}000 + 18{,}000 = 528{,}000$ tokens, \$7.92.

That is 12% of output cost saved, purely by wiring an abort signal through three hops.

**Render batching.** At 40 tokens/s, per-token rendering means 40 renders per second; frame batching caps it at 60, so at this speed batching matters only when markdown parsing per render is expensive (long answers with tables and code). Profile before optimising.

## 4. Minimal Code / Config / Execution Pattern

**Backend: FastAPI SSE endpoint with typed events and disconnect handling.**

```python
import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

app = FastAPI()


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def fake_llm_stream(prompt):
    for word in ("Streaming", " keeps", " users", " reading."):
        await asyncio.sleep(0.05)
        yield word


@app.post("/v1/chat/stream")
async def chat_stream(request: Request):
    body = await request.json()

    async def events():
        yield sse("meta", {"message_id": "m1"})
        tokens = 0
        try:
            async for delta in fake_llm_stream(body["message"]):
                if await request.is_disconnected():
                    return
                tokens += 1
                yield sse("token", {"text": delta})
            yield sse("done", {"output_tokens": tokens, "finish_reason": "stop"})
        except Exception:
            yield sse("error", {"code": "upstream_failed", "retryable": True})

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(events(), media_type="text/event-stream", headers=headers)
```

**Next.js route handler (BFF): authenticate, then pass the stream through and propagate aborts.**

```typescript
// app/api/chat/route.ts
export async function POST(req: Request) {
  const user = await getUser(req); // your auth
  if (!user) return new Response("Unauthorized", { status: 401 });
  const upstream = await fetch(`${process.env.AGENT_URL}/v1/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-User-Id": user.id },
    body: await req.text(),
    signal: req.signal, // client abort closes the upstream request
  });
  return new Response(upstream.body, {
    headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-cache" },
  });
}
```

**React hook: parse SSE from a POST, append deltas, support Stop.**

```typescript
import { useRef, useState } from "react";

type Msg = { id: string; role: "user" | "assistant"; text: string };

export function useChat() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const ctrl = useRef<AbortController | null>(null);

  async function send(text: string) {
    ctrl.current = new AbortController();
    const id = crypto.randomUUID();
    setMessages(m => [...m, { id: id + "u", role: "user", text }, { id, role: "assistant", text: "" }]);
    const res = await fetch("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message: text }),
      signal: ctrl.current.signal,
    });
    const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += value;
      const frames = buf.split("\n\n");
      buf = frames.pop()!; // keep the partial frame
      for (const f of frames) {
        const event = f.match(/^event: (.*)$/m)?.[1];
        const data = JSON.parse(f.match(/^data: (.*)$/m)?.[1] ?? "{}");
        if (event === "token")
          setMessages(m => m.map(x => (x.id === id ? { ...x, text: x.text + data.text } : x)));
      }
    }
  }

  const stop = () => ctrl.current?.abort();
  return { messages, send, stop };
}
```

Render `text` with a markdown component configured to disallow raw HTML, never with `dangerouslySetInnerHTML`.

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Stream arrives in one burst | Nothing, then the whole answer | Proxy or gzip buffering (nginx, CDN, compression middleware) | `X-Accel-Buffering: no`, disable compression on the stream route, flush per event |
| Split frames | `JSON.parse` errors mid-stream | A network chunk ends inside an SSE frame | Buffer until the blank-line delimiter, keep the remainder |
| Paying after Stop | Cost doesn't drop when users cancel | Abort not propagated across a hop | Pass `req.signal` upstream; check disconnect in the generator; close provider stream |
| Idle timeouts | Long tool calls cut the stream at 30 to 60 s | Load balancer idle timeout | Send `: keep-alive` comment frames every 15 s; raise LB timeout |
| XSS through model output | Script runs from a rendered answer | Raw HTML in markdown | Sanitise or disable HTML; treat model text as untrusted |
| Lost answer on refresh | Reload mid-stream shows nothing | State only in the browser | Persist messages server-side; resume with message id or regenerate |
| Janky typing effect | UI stutters on long answers | Re-parsing markdown on every delta | Batch per animation frame; memoise finished blocks |

**What breaks first in practice:** buffering. The demo streams perfectly on localhost, then arrives in one chunk behind the company proxy or CDN, and the team spends a day discovering a compression middleware.

## 6. Interview Angles

**[Easy] SSE or WebSockets for an LLM chat app?**
Model answer: SSE by default: the interaction is one request with a stream of events back, it's plain HTTP (auth, proxies, load balancers just work), and reconnection semantics exist. WebSockets when you truly need bidirectional real-time traffic, like voice or collaborative editing.
**Cross-questions to expect:** "How do you send a POST body with SSE?" (fetch and parse the stream; `EventSource` is GET-only.)
**Trap:** Choosing WebSockets "because it's real-time" without naming what needs client-to-server streaming.

**[Medium] The user clicks Stop. Walk through what happens.**
Model answer: `AbortController.abort()` closes the browser fetch; the BFF's request signal aborts and cancels its upstream fetch; FastAPI detects the disconnect and returns from the generator, which closes the provider stream so generation and billing stop. Persist the partial answer with `finish_reason=cancelled`.
**Cross-questions to expect:** "How would you verify cancellation actually works?" (Compare provider-reported output tokens with tokens delivered, in a test that aborts at N tokens.)
**Trap:** Stopping only the UI animation.

**[Medium] Your stream works locally but arrives all at once in production. Why?**
Model answer: Something on the path buffers: reverse proxy buffering, gzip compression middleware, a CDN, or a serverless platform that doesn't support streaming responses. Disable buffering and compression for the route and test with `curl -N`.
**Cross-questions to expect:** "How do you keep a stream alive during a 40-second tool call?" (Heartbeat comment frames.)
**Trap:** Blaming the model provider.

**[Hard] Design the front end for an agent that calls tools and may need human approval mid-run.**
Model answer: Typed events (`tool_start`, `tool_end`, `approval_required`); the UI renders a step timeline; on `approval_required` the server checkpoints agent state durably and ends the stream; the user's approve/deny is a new POST that resumes the run from the checkpoint and opens a new stream. Persist every event so refresh rebuilds the timeline.
**Cross-questions to expect:** "Where does agent state live while waiting?" (Durable store keyed by run id, see [agent frameworks and durable execution](../07-agents-and-agentic-systems/05-agent-frameworks-and-durable-execution.md).)
**Trap:** Holding the HTTP stream open for minutes while a human decides.

## 7. Takeaways & Connections

- Stream typed events over SSE; tokens are only one event type.
- Wire cancellation through every hop, or Stop is cosmetic and you keep paying.
- Keep provider keys behind a backend-for-frontend that also does auth and quotas.
- Treat model output as untrusted HTML; never render it raw.
- Buffering on the network path is the most common production surprise.
- Latency budgets and TTFT: [04-latency-engineering-and-ai-ux.md](04-latency-engineering-and-ai-ux.md). Gateway and quotas: [01-ai-application-architecture-and-gateway.md](01-ai-application-architecture-and-gateway.md). Tracing the stream: [06-observability-tracing-and-incident-response.md](06-observability-tracing-and-incident-response.md). Human approval flows: [../09-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md](../07-agents-and-agentic-systems/07-agent-reliability-debugging-and-hitl.md).
