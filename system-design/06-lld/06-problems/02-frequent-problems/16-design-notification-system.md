---
module: "System Design / Low-Level Design"
topic: "Design Notification System"
subtopic: "Pluggable channel Strategy, preference-ordered fallback, exponential-backoff retries, and rate limiting"
prerequisites: ["../../03-design-patterns/03-behavioral/strategy-pattern.md", "../../03-design-patterns/03-behavioral/chain-of-responsibility.md", "../../04-concurrency/producer-consumer.md"]
difficulty: "intermediate"
tags: ["06-lld", "lld", "notification-system", "strategy", "observer", "chain-of-responsibility"]
status: "unread"
---

# Design Notification System

```mermaid
flowchart LR
    Caller["Upstream Service (Order / Billing)"] -->|"emits Notification"| NS["NotificationService"]
    NS --> RL["SlidingWindowRateLimiter"]
    NS --> TE["TemplateEngine"]
    NS --> Prefs["UserPreferences (Ordered Active Channels)"]
    Prefs -->|"1st try (Retry + Backoff)"| Ch1["EmailChannel (Strategy)"]
    Ch1 -->|"exhausted -> fallback"| Ch2["SMSChannel (Strategy)"]
    Ch2 -->|"exhausted -> fallback"| Ch3["PushChannel (Strategy)"]
    Ch1 -->|"async option"| Q["DeliveryQueue -> DeliveryWorker"]
```

## 1. The Problem & Intuition

**Prompt:** Design a notification service that sends alerts to users across Email, SMS, and Push channels, honoring per-user preferences and opt-outs, rendering parameterized templates, retrying transient failures with backoff, and falling back to alternative channels.

### Clarifying Questions & Scope

- **Channels:** Email, SMS, Push—and easily extensible to WhatsApp or Slack without editing core logic.
- **Preferences & opt-out:** Users specify an ordered list of preferred channels (`[EMAIL, SMS, PUSH]`) and can opt out of specific channels.
- **Retries & fallback:** Retry transient failures up to 3 times with exponential backoff before falling back to the next active channel.
- **Sync vs. async:** Implement synchronous dispatch first, then show how an async queue + worker decouples HTTP threads.
- **Templates:** Simple `{{variable}}` placeholder substitution.

**In scope:** Pluggable channel strategies, preference/opt-out filtering, template rendering, exponential-backoff retry + fallback, sliding-window per-user rate limiting, circuit breaker, async worker flow. **Out of scope:** Third-party SMTP/Twilio wire protocols, analytics warehousing.

### The Core Naive Bug

Hardcoding `if channel == "EMAIL" ... elif channel == "SMS"` inside `OrderService` or `NotificationService` forces core code edits for every new channel (Open/Closed violation), mixes rendering/retry/rate-limiting into one method, and—if synchronous retries sleep inside web request threads—causes thread-pool starvation whenever an SMS provider slows down.

## 2. First-Principles Mechanics

### Core Entities & Ownership

| Entity | Responsibility | Key Fields / Invariants |
|---|---|---|
| `NotificationChannel` | Strategy interface (`send(recipient, content) -> bool`) | Implemented by `EmailChannel`, `SMSChannel`, `PushChannel`, `WhatsAppChannel` |
| `User` & `UserPreferences` | Holds contact endpoints (`email`, `phone`, `device_token`) and ordered `preferred_channels` minus `opted_out` | `get_active_channels()` preserves priority order while stripping opt-outs |
| `Notification` | Payload (`template_id`, `variables`, `priority`) | Immutable value object |
| `TemplateEngine` | Renders `{{var}}` placeholders safely in a single pass | Fails fast if template missing or required placeholder unresolved |
| `RetryPolicy` | Configures `max_retries` (e.g., 3) and exponential `base_backoff_s` | Delays `base * 2^attempt` between retries |
| `SlidingWindowRateLimiter` | Caps notifications per user per hour | Prunes timestamps older than `window_s` atomically |
| `ChannelCircuitBreaker` | Fast-skips permanently down providers (`CLOSED -> OPEN -> HALF_OPEN`) | Prevents burning 3 retries per user during an outage |
| `NotificationService` | Coordinates rate limit, template render, channel fallback loop, and logging | Depends strictly on `NotificationChannel` abstraction |

### Patterns Justified vs. Rejected

- **Strategy (`NotificationChannel`):** Justified—adding `WhatsAppChannel` requires registering one new class with zero edits to `NotificationService`.
- **Chain of Responsibility (Channel Fallback):** Justified conceptually because exhausted retries on channel $i$ fall through to channel $i+1$ in preference order.
- **Observer (`OrderService` $\rightarrow$ `NotificationService`):** Justified at the integration boundary so domain services publish events without knowing delivery channels.
- **Factory (Registry map `Dict[ChannelType, NotificationChannel]`):** Justified for O(1) channel lookup.
- **Template Method (Rejected for channels):** Sending an email via SMTP and sending a push via APNS share no complex multi-step skeleton beyond `send(recipient, content)`.

## 3. Worked Numerical / Trace Example

User Alice (`user_id="u1"`): `email="alice@example.com"`, `phone="+15550199"`, `device_token="tok123"`, `preferred_channels=[EMAIL, SMS, PUSH]`, `opted_out={SMS}`. `RetryPolicy(max_retries=3, base_backoff_s=0.1)`.

| Step | Component | Action / Evaluation | State / Output |
|---|---|---|---|
| 1 | `RateLimiter` | `allow("u1")`: 0 events in last 3600 s (< cap 10) | Allowed (count=1) |
| 2 | `UserPreferences` | `[EMAIL, SMS, PUSH]` minus `{SMS}` | `active_channels = [EMAIL, PUSH]` |
| 3 | `TemplateEngine` | Renders `"Your order {{order_id}} is confirmed."` | `"Your order ORD-99 is confirmed."` |
| 4 | `EmailChannel` (Try 0, 1, 2) | Fails all 3 attempts (provider outage); backoff `0.1 s`, `0.2 s` | `EmailChannel` exhausted (`False`) |
| 5 | Fallback $\rightarrow$ `PushChannel` | `PushChannel.send("tok123", content)` succeeds on attempt 0 | Returns `DeliveryResult.SUCCESS` via `PUSH`; `NotificationLog` records `SENT` |

## 4. Minimal Code / Config / Execution Pattern

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import re
import threading
import time
from typing import Callable, Deque, Dict, List, Optional, Set
import uuid


class ChannelType(Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    PUSH = "PUSH"
    WHATSAPP = "WHATSAPP"


class DeliveryResult(Enum):
    SUCCESS = "SUCCESS"
    USER_NOT_FOUND = "USER_NOT_FOUND"
    NO_CHANNEL = "NO_CHANNEL"
    RATE_LIMITED = "RATE_LIMITED"
    ALL_FAILED = "ALL_FAILED"


class DeliveryStatus(Enum):
    QUEUED = "QUEUED"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    READ = "READ"
    FAILED = "FAILED"


@dataclass
class UserPreferences:
    preferred_channels: List[ChannelType]
    opted_out: Set[ChannelType] = field(default_factory=set)

    def get_active_channels(self) -> List[ChannelType]:
        return [c for c in self.preferred_channels if c not in self.opted_out]


@dataclass
class User:
    user_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    device_token: Optional[str] = None
    preferences: UserPreferences = field(
        default_factory=lambda: UserPreferences([ChannelType.EMAIL, ChannelType.PUSH])
    )

    def endpoint_for(self, channel: ChannelType) -> Optional[str]:
        mapping = {
            ChannelType.EMAIL: self.email,
            ChannelType.SMS: self.phone,
            ChannelType.PUSH: self.device_token,
            ChannelType.WHATSAPP: self.phone,
        }
        return mapping.get(channel)


@dataclass(frozen=True)
class Notification:
    template_id: str
    variables: Dict[str, str]
    critical: bool = False


class TemplateEngine:
    _TOKEN_RE = re.compile(r"\{\{(\w+)\}\}")

    def __init__(self) -> None:
        self._templates: Dict[str, str] = {}

    def register(self, template_id: str, template: str) -> None:
        self._templates[template_id] = template

    def render(self, template_id: str, variables: Dict[str, str]) -> str:
        if template_id not in self._templates:
            raise KeyError(f"Template not found: {template_id}")
        raw = self._templates[template_id]

        # Single-pass regex prevents recursive template injection from variable values
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in variables:
                raise KeyError(f"Missing template variable: {key}")
            return str(variables[key])

        return self._TOKEN_RE.sub(replace, raw)


class NotificationChannel(ABC):
    @abstractmethod
    def channel_type(self) -> ChannelType:
        pass

    @abstractmethod
    def send(self, recipient: str, content: str) -> bool:
        pass


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 3
    base_backoff_s: float = 0.0  # Use >0 in production; 0.0 keeps unit tests instant


class SlidingWindowRateLimiter:
    def __init__(self, max_per_window: int, window_seconds: int = 3600) -> None:
        self.max_per_window = max_per_window
        self.window_seconds = window_seconds
        self._events: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, user_id: str, now_ts: Optional[float] = None) -> bool:
        now = now_ts if now_ts is not None else time.monotonic()
        with self._lock:
            q = self._events.setdefault(user_id, deque())
            cutoff = now - self.window_seconds
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.max_per_window:
                return False
            q.append(now)
            return True


class ChannelCircuitBreaker:
    def __init__(self, failure_threshold: int = 5, recovery_seconds: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_seconds = recovery_seconds
        self._failures = 0
        self._opened_at: Optional[float] = None
        self._lock = threading.Lock()

    def allow_request(self) -> bool:
        with self._lock:
            if self._opened_at is None:
                return True
            if time.monotonic() - self._opened_at >= self.recovery_seconds:
                return True  # Half-open probe
            return False

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._opened_at = None

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._opened_at = time.monotonic()


@dataclass
class NotificationLog:
    log_id: str
    user_id: str
    channel: ChannelType
    status: DeliveryStatus
    sent_at: datetime


class NotificationService:
    def __init__(
        self,
        users: Dict[str, User],
        template_engine: TemplateEngine,
        retry_policy: Optional[RetryPolicy] = None,
        rate_limiter: Optional[SlidingWindowRateLimiter] = None,
    ) -> None:
        self._users = users
        self._templates = template_engine
        self._retry = retry_policy or RetryPolicy()
        self._rate_limiter = rate_limiter
        self._channels: Dict[ChannelType, NotificationChannel] = {}
        self._breakers: Dict[ChannelType, ChannelCircuitBreaker] = {}
        self.logs: List[NotificationLog] = []

    def register_channel(self, channel: NotificationChannel) -> None:
        ctype = channel.channel_type()
        self._channels[ctype] = channel
        self._breakers[ctype] = ChannelCircuitBreaker()

    def send(self, user_id: str, notification: Notification) -> DeliveryResult:
        user = self._users.get(user_id)
        if user is None:
            return DeliveryResult.USER_NOT_FOUND
        if (
            self._rate_limiter is not None
            and not notification.critical
            and not self._rate_limiter.allow(user_id)
        ):
            return DeliveryResult.RATE_LIMITED

        active = user.preferences.get_active_channels()
        if not active:
            return DeliveryResult.NO_CHANNEL

        content = self._templates.render(notification.template_id, notification.variables)
        for ctype in active:
            channel = self._channels.get(ctype)
            recipient = user.endpoint_for(ctype)
            if channel is None or not recipient:
                continue
            if not self._breakers[ctype].allow_request():
                continue
            if self._send_with_retry(channel, self._breakers[ctype], recipient, content):
                self.logs.append(
                    NotificationLog(
                        log_id=str(uuid.uuid4()),
                        user_id=user_id,
                        channel=ctype,
                        status=DeliveryStatus.SENT,
                        sent_at=datetime.now(timezone.utc),
                    )
                )
                return DeliveryResult.SUCCESS
        return DeliveryResult.ALL_FAILED

    def _send_with_retry(
        self,
        channel: NotificationChannel,
        breaker: ChannelCircuitBreaker,
        recipient: str,
        content: str,
    ) -> bool:
        for attempt in range(self._retry.max_retries):
            try:
                if channel.send(recipient, content):
                    breaker.record_success()
                    return True
            except Exception:
                pass
            breaker.record_failure()
            if attempt < self._retry.max_retries - 1 and self._retry.base_backoff_s > 0:
                time.sleep(self._retry.base_backoff_s * (2 ** attempt))
        return False


class StubChannel(NotificationChannel):
    def __init__(self, ctype: ChannelType, fn: Callable[[str, str], bool]) -> None:
        self._ctype = ctype
        self._fn = fn

    def channel_type(self) -> ChannelType:
        return self._ctype

    def send(self, recipient: str, content: str) -> bool:
        return self._fn(recipient, content)


if __name__ == "__main__":
    alice = User(
        user_id="alice",
        email="alice@example.com",
        phone="+15550199",
        device_token="tok123",
        preferences=UserPreferences(
            preferred_channels=[ChannelType.EMAIL, ChannelType.SMS, ChannelType.PUSH],
            opted_out={ChannelType.SMS},
        ),
    )
    te = TemplateEngine()
    te.register("ORDER_CONFIRM", "Your order {{order_id}} has been confirmed.")

    sent_records: List[str] = []
    svc = NotificationService({"alice": alice}, te, rate_limiter=SlidingWindowRateLimiter(2))
    svc.register_channel(StubChannel(ChannelType.EMAIL, lambda r, c: False))  # Email down
    svc.register_channel(StubChannel(ChannelType.SMS, lambda r, c: sent_records.append(f"SMS:{r}") or True))
    svc.register_channel(StubChannel(ChannelType.PUSH, lambda r, c: sent_records.append(f"PUSH:{r}:{c}") or True))

    res = svc.send("alice", Notification("ORDER_CONFIRM", {"order_id": "ORD-99"}))
    assert res == DeliveryResult.SUCCESS
    # SMS was opted out, Email failed -> fell back to PUSH
    assert sent_records == ["PUSH:tok123:Your order ORD-99 has been confirmed."]
    assert svc.send("alice", Notification("ORDER_CONFIRM", {"order_id": "ORD-100"})) == DeliveryResult.SUCCESS
    assert svc.send("alice", Notification("ORDER_CONFIRM", {"order_id": "ORD-101"})) == DeliveryResult.RATE_LIMITED
    print("Notification system smoke test passed:", sent_records)
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Synchronous `Thread.sleep()` retries | Web API threads stall during SMS gateway brownout | Retrying inside the synchronous HTTP handler | Publish `DeliveryJob` to an async queue (Kafka/SQS) and run retries/fallback in `DeliveryWorker` |
| Hammering a dead provider | Every user request wastes 3 retries on an offline channel | No outage short-circuiting | Wrap each channel in a `ChannelCircuitBreaker` to fast-skip when `OPEN` |
| Template injection | User-supplied `name="{{secret}}"` expands recursively | Repeated `.replace()` loop over rendered output | Use single-pass regex substitution (`re.sub`) and HTML-escape email outputs |
| Duplicate alerts on worker retry | User receives 3 identical OTP texts | Worker crashes after provider `send()` before queue `ack` | Pass an idempotency/deduplication key per `(notification_id, channel)` to the provider or store |
| Critical security alerts throttled | Password-reset / 2FA blocked by marketing cap | Global per-user counter with no priority separation | Separate `CRITICAL` transactional quota from `MARKETING` frequency caps, enforced by an allowlisted policy |

**What breaks first in practice:** Thread exhaustion from synchronous retries and alert fatigue at scale. Even a single 2-second SMTP timeout multiplied by 3 retries blocks a thread for 6+ seconds; moving delivery behind an async message queue plus per-channel circuit breakers isolates the user-facing API, while a dedicated frequency-capping policy engine stops marketing campaigns from causing users to mute push notifications globally.

## 6. Interview Angles

**[Easy] How do you add a new channel like WhatsApp without modifying existing dispatch logic?**
Define `WhatsAppChannel` implementing `NotificationChannel.send(recipient, content) -> bool` and register it in `NotificationService`'s channel map (`ChannelType.WHATSAPP -> WhatsAppChannel`). Because `NotificationService` loops over `active_channels` polymorphically using the Strategy interface, zero conditional branches inside `send()` change (Open/Closed Principle).
**Cross-questions to expect:** How are user opt-outs enforced cleanly? How do you avoid sending to a channel whose contact field (`device_token`) is `None`?
**Trap:** Leaving a `switch(channelType)` inside `NotificationService` even after creating channel classes.

**[Medium] Walk through synchronous vs. asynchronous retry and fallback, plus handling a permanently down channel.**
In synchronous mode, `sendWithRetry` loops up to `maxRetries` with exponential backoff before trying the next preferred channel—simple to debug, but blocks the caller thread. In production, `send()` resolves preferences quickly and enqueues a `DeliveryJob(channel=first_active)`; a `DeliveryWorker` executes retries with dead-letter or delayed-retry queues and publishes a fallback job for `next_channel` only on exhaustion. Pair each channel with a **Circuit Breaker** so once error rate crosses a threshold, requests immediately skip straight to the fallback channel without wasting retry budget.
**Cross-questions to expect:** How do you track `QUEUED -> SENT -> DELIVERED -> READ`? (Return provider receipt ID and ingest Twilio/SES/APNS webhooks into `NotificationLog`.)
**Trap:** Retrying non-retryable `4xx` errors (like invalid phone number or unsubscribed device token) 3 times with backoff instead of immediately falling back.

**[Hard] At 50M notifications/day, users are muting notifications due to over-messaging. Design a frequency-capping policy layer separate from transport, while letting critical security alerts bypass caps safely.**
Decouple a **Policy / Eligibility Service** ahead of the transport queues: evaluate per-user, per-category (`MARKETING`, `DIGEST`, `TRANSACTIONAL`, `SECURITY`) sliding-window budgets in Redis, quiet-hours preferences, and deduplication windows before any message reaches Kafka/workers. Encode priority via **allowlisted template-level classification** (e.g., `SECURITY` templates require security-team approval and an explicit bypass contract, never a free-form `critical=True` boolean flag set by arbitrary callers) and isolate `SECURITY` onto dedicated high-priority Kafka topics and provider pools so a marketing blast can never starve 2FA codes.
**Cross-questions to expect:** How do you prevent a downstream bug from bypassing rate limits? How do you handle timezone-aware quiet hours?
**Trap:** Letting calling teams pass `priority="CRITICAL"` in request payloads—within months, every team marks promotional alerts critical and defeats the cap.

## 7. Takeaways & Connections

- **Extensibility:** `NotificationChannel` Strategy + registry map lets you plug in new channels (WhatsApp, Slack) with zero edits to `NotificationService`.
- **Resilience:** Combine `UserPreferences` filtering, single-pass `TemplateEngine`, exponential-backoff retries, preference-ordered fallback, and per-channel circuit breakers.
- **Production architecture:** Offload retries to async queues (`DeliveryWorker`), enforce category-scoped frequency caps, and isolate critical transactional alerts from bulk traffic.
- Patterns & principles: [Strategy Pattern](../../03-design-patterns/03-behavioral/strategy-pattern.md), [Chain of Responsibility](../../03-design-patterns/03-behavioral/chain-of-responsibility.md), [Observer Pattern](../../03-design-patterns/03-behavioral/observer-pattern.md), [Factory Pattern](../../03-design-patterns/01-creational/factory-pattern.md), [Open/Closed](../../02-solid-principles/02-open-closed.md).
- Companion lessons & problems: [Producer-Consumer](../../04-concurrency/producer-consumer.md), [Futures & Async Patterns](../../04-concurrency/futures-async-patterns.md), [Design Pub/Sub](../03-domain-specific/23-design-pub-sub.md), [Design Rate Limiter](../01-core-problems/02-design-rate-limiter.md), [LLD Template](../../../07-interview-templates/01-frameworks/02-lld-template.md).
- HLD counterpart: [Notification Service](../../../05-hld-problems/02-medium/notification-service.md) covers the same fan-out at queue, provider and multi-region scale.
