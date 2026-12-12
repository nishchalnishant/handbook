"""Lab 09: distributed ID generation.

  * Snowflake: 64-bit = 1 unused sign bit | 41-bit ms timestamp since a custom
    epoch | 10-bit worker id | 12-bit sequence. 4096 IDs per ms per worker,
    ~69 years of timestamps. Handles clock moving backwards (wait or raise)
    and sequence overflow (spin to the next millisecond).
  * UUIDv4: 122 random bits; no ordering, which scatters B-tree inserts.
  * UUIDv7-style: 48-bit ms timestamp + random bits; roughly sortable.
  * ULID-like: 48-bit timestamp + 80 random bits in 26 Crockford base32 chars.
  * base62: compact short-URL encoding of an integer ID.
"""
from __future__ import annotations

import os
import random
import time
import uuid
from typing import Callable

EPOCH_MS = 1_700_000_000_000
WORKER_BITS, SEQ_BITS = 10, 12
MAX_WORKER = (1 << WORKER_BITS) - 1
MAX_SEQ = (1 << SEQ_BITS) - 1


class ClockMovedBackwards(Exception):
    pass


class Snowflake:
    def __init__(self, worker_id: int, clock_ms: Callable[[], int] | None = None,
                 max_backwards_wait_ms: int = 5, sleep: Callable[[float], None] | None = None) -> None:
        if not 0 <= worker_id <= MAX_WORKER:
            raise ValueError("worker_id out of range")
        self.worker = worker_id
        self.clock = clock_ms or (lambda: int(time.time() * 1000))
        self.max_wait = max_backwards_wait_ms
        self.sleep = sleep or (lambda s: None)
        self.last_ms = -1
        self.seq = 0

    def next_id(self) -> int:
        now = self.clock()
        if now < self.last_ms:
            behind = self.last_ms - now
            if behind > self.max_wait:
                raise ClockMovedBackwards(f"clock is {behind} ms behind")
            self.sleep(behind / 1000)          # small skew: wait it out
            now = self.clock()
            if now < self.last_ms:
                raise ClockMovedBackwards("clock still behind after waiting")
        if now == self.last_ms:
            self.seq = (self.seq + 1) & MAX_SEQ
            if self.seq == 0:                  # overflow: spin to next ms
                while now <= self.last_ms:
                    now = self.clock()
        else:
            self.seq = 0
        self.last_ms = now
        return ((now - EPOCH_MS) << (WORKER_BITS + SEQ_BITS)) | (self.worker << SEQ_BITS) | self.seq


def decode_snowflake(i: int) -> dict[str, int]:
    return {"timestamp_ms": (i >> (WORKER_BITS + SEQ_BITS)) + EPOCH_MS,
            "worker": (i >> SEQ_BITS) & MAX_WORKER, "sequence": i & MAX_SEQ}


def uuid4() -> str:
    return str(uuid.UUID(bytes=os.urandom(16), version=4))


def uuid7(ts_ms: int | None = None, rng: random.Random | None = None) -> str:
    """UUIDv7 layout: 48-bit ms | 4-bit version 7 | 12 random | 2-bit variant | 62 random."""
    ts = int(time.time() * 1000) if ts_ms is None else ts_ms
    r = (rng.getrandbits(74) if rng else int.from_bytes(os.urandom(10), "big") & ((1 << 74) - 1))
    rand_a, rand_b = r >> 62, r & ((1 << 62) - 1)
    n = (ts << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=n))


CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def ulid(ts_ms: int | None = None, rng: random.Random | None = None) -> str:
    ts = int(time.time() * 1000) if ts_ms is None else ts_ms
    rand = rng.getrandbits(80) if rng else int.from_bytes(os.urandom(10), "big")
    n = (ts << 80) | rand                       # 128 bits -> 26 base32 chars
    return "".join(CROCKFORD[(n >> (5 * i)) & 31] for i in reversed(range(26)))


B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def base62_encode(n: int) -> str:
    if n == 0:
        return B62[0]
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(B62[r])
    return "".join(reversed(out))


def base62_decode(s: str) -> int:
    n = 0
    for ch in s:
        n = n * 62 + B62.index(ch)
    return n


if __name__ == "__main__":
    t = [EPOCH_MS + 1000]
    sf = Snowflake(worker_id=7, clock_ms=lambda: t[0])
    ids = [sf.next_id() for _ in range(3)]
    print("Snowflake (same ms, sequence increments)")
    for i in ids:
        print(f"  {i}  {decode_snowflake(i)}")
    t[0] -= 20
    try:
        sf.next_id()
    except ClockMovedBackwards as e:
        print(f"  clock moved back 20 ms -> refused: {e}")

    rng = random.Random(1)
    print("\nTime-ordered vs random IDs (3 IDs, 1 ms apart)")
    for k in range(3):
        print(f"  v4 {uuid4()}   v7 {uuid7(1_700_000_000_000 + k, rng)}")
    print(f"  ULID {ulid(1_700_000_000_000, rng)}  ({len(ulid())} chars)")

    print("\nbase62 short URLs")
    for n in (125, 10**6, 2**41, 62**7 - 1):
        print(f"  {n:<16} -> {base62_encode(n)}")
    print(f"  7 chars cover 62^7 = {62**7:,} URLs")
