"""Lab 02 - Stacks, Monotonic Deques, Linked Lists & O(1) LRU/LFU Caches.

Core invariants practiced here:
    1. `MinStack`: pair every pushed value with the prefix minimum seen so far
       (or push to a secondary min-stack whenever `val <= current_min`).
    2. Monotonic stack (`daily_temperatures`, `largest_rectangle_histogram`):
       store indices in sorted order of unresolved elements; popping resolves
       each element exactly once -> O(N) amortized.
    3. Monotonic deque (`sliding_window_maximum`): keep candidates strictly inside
       `[i - k + 1 .. i]` in decreasing value order so `dq[0]` is always the max.
    4. Floyd's cycle entry (`detect_cycle_entry`): if distance from `head` to entry
       is `F`, cycle length is `C`, and meeting point is `k` past entry, then
       `2(F + k) - (F + k) = mC => F = mC - k`. Walking from `head` and the meeting
       point at speed 1 guarantees meeting at the entry after `F` steps.
    5. `LRUCache`: hash map `key -> DLL node` + sentinel-bounded doubly linked list
       gives O(1) promote-to-MRU and O(1) evict-LRU.
    6. `LFUCache`: hash map `key -> LFU node` + `freq -> DLL bucket` + `min_freq`
       gives O(1) frequency bump and O(1) LFU (tie-break LRU) eviction.

Pairs with: ../02-data-structures/05-stack.md,
            ../02-data-structures/06-queue.md,
            ../02-data-structures/07-linked-list.md,
            ../04-practice/data-structures/12-design.md
"""
from __future__ import annotations

from collections import defaultdict, deque


class MinStack:
    """Stack supporting O(1) `push`, `pop`, `top`, and `get_min`."""

    def __init__(self) -> None:
        self._stack: list[tuple[int, int]] = []

    def push(self, val: int) -> None:
        cur_min = val if not self._stack else min(val, self._stack[-1][1])
        self._stack.append((val, cur_min))

    def pop(self) -> int:
        if not self._stack:
            raise IndexError("pop from empty MinStack")
        val, _ = self._stack.pop()
        return val

    def top(self) -> int:
        if not self._stack:
            raise IndexError("top from empty MinStack")
        return self._stack[-1][0]

    def get_min(self) -> int:
        if not self._stack:
            raise IndexError("get_min from empty MinStack")
        return self._stack[-1][1]

    def __len__(self) -> int:
        return len(self._stack)


def daily_temperatures(temps: list[int]) -> list[int]:
    """For each day, return days until a strictly warmer temperature (0 if none).

    Invariant: stack stores indices whose temperatures are non-increasing from
    bottom to top (`temps[stack[0]] >= temps[stack[1]] >= ...`).
    Time: O(N) | Space: O(N).
    """
    ans = [0] * len(temps)
    stack: list[int] = []
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] < t:
            prev = stack.pop()
            ans[prev] = i - prev
        stack.append(i)
    return ans


def largest_rectangle_histogram(heights: list[int]) -> int:
    """Largest rectangular area in a histogram of unit-width bars.

    Invariant: stack holds indices of strictly increasing heights. When a bar of
    height `h <= heights[top]` arrives at `i`, the popped bar `heights[mid]` has
    its right smaller boundary at `i` and left smaller boundary at the new
    `stack[-1]` (or `-1` if empty). A trailing `0` sentinel flushes all bars.
    Time: O(N) | Space: O(N).
    """
    best = 0
    stack: list[int] = []
    n = len(heights)
    for i in range(n + 1):
        cur_h = 0 if i == n else heights[i]
        while stack and heights[stack[-1]] >= cur_h:
            h = heights[stack.pop()]
            left_bound = stack[-1] if stack else -1
            width = i - left_bound - 1
            best = max(best, h * width)
        stack.append(i)
    return best


def sliding_window_maximum(nums: list[int], k: int) -> list[int]:
    """Maximum of every contiguous size-`k` window using a monotonic deque.

    Invariant: `dq` stores indices in strictly decreasing value order inside the
    current window `[i - k + 1 .. i]`. Any smaller/equal older index can never
    become the maximum of this or any future window.
    Time: O(N) | Space: O(k).
    """
    if k <= 0:
        raise ValueError("k must be positive")
    if not nums or k > len(nums):
        return []

    dq: deque[int] = deque()
    out: list[int] = []
    for i, x in enumerate(nums):
        while dq and nums[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out


class ListNode:
    """Singly linked list node."""

    def __init__(self, val: int = 0, next: ListNode | None = None) -> None:
        self.val = val
        self.next = next

    def __repr__(self) -> str:
        return f"ListNode({self.val})"


def build_linked_list(values: list[int]) -> ListNode | None:
    """Build a singly linked list from Python list values."""
    dummy = ListNode()
    tail = dummy
    for v in values:
        tail.next = ListNode(v)
        tail = tail.next
    return dummy.next


def linked_list_to_list(head: ListNode | None) -> list[int]:
    """Convert an acyclic singly linked list to a Python list."""
    out: list[int] = []
    seen: set[int] = set()
    cur = head
    while cur is not None:
        if id(cur) in seen:
            raise ValueError("cycle detected while serializing linked list")
        seen.add(id(cur))
        out.append(cur.val)
        cur = cur.next
    return out


def reverse_linked_list(head: ListNode | None) -> ListNode | None:
    """Reverse a singly linked list in-place in O(N) time, O(1) space."""
    prev: ListNode | None = None
    curr = head
    while curr is not None:
        nxt = curr.next
        curr.next = prev
        prev = curr
        curr = nxt
    return prev


def detect_cycle_entry(head: ListNode | None) -> ListNode | None:
    """Return the node where a cycle begins, or `None` if acyclic (Floyd's F = C - k).

    Proof: let `F` = steps from head to cycle entry, `C` = cycle length,
    `k` = offset from entry to first collision (`0 <= k < C`).
    At collision, `fast` traveled `2(F + k)` and `slow` traveled `F + k`, so
    `(F + k) = m * C` => `F = m * C - k`. Resetting one pointer to `head` and
    stepping both by 1 moves `F` steps: the head pointer reaches the entry, and
    the cycle pointer moves `m * C - k` from offset `+k`, landing at the entry.
    Time: O(N) | Space: O(1).
    """
    slow = head
    fast = head
    while fast is not None and fast.next is not None:
        assert slow is not None
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            ptr = head
            while ptr is not slow:
                assert ptr is not None and slow is not None
                ptr = ptr.next
                slow = slow.next
            return ptr
    return None


class _LRUNode:
    __slots__ = ("key", "val", "prev", "next")

    def __init__(self, key: int = 0, val: int = 0) -> None:
        self.key = key
        self.val = val
        self.prev: _LRUNode | None = None
        self.next: _LRUNode | None = None


class LRUCache:
    """O(1) get/put cache backed by a hash map and a sentinel-bounded DLL."""

    def __init__(self, capacity: int) -> None:
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        self.capacity = capacity
        self.cache: dict[int, _LRUNode] = {}
        self.head = _LRUNode()  # head.next is MRU
        self.tail = _LRUNode()  # tail.prev is LRU
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node: _LRUNode) -> None:
        prev_n, next_n = node.prev, node.next
        assert prev_n is not None and next_n is not None
        prev_n.next = next_n
        next_n.prev = prev_n

    def _insert_front(self, node: _LRUNode) -> None:
        first = self.head.next
        assert first is not None
        node.prev = self.head
        node.next = first
        self.head.next = node
        first.prev = node

    def get(self, key: int) -> int:
        node = self.cache.get(key)
        if node is None:
            return -1
        self._remove(node)
        self._insert_front(node)
        return node.val

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        node = self.cache.get(key)
        if node is not None:
            node.val = value
            self._remove(node)
            self._insert_front(node)
            return

        if len(self.cache) == self.capacity:
            lru = self.tail.prev
            assert lru is not None and lru is not self.head
            self._remove(lru)
            del self.cache[lru.key]

        fresh = _LRUNode(key, value)
        self.cache[key] = fresh
        self._insert_front(fresh)


class _LFUNode:
    __slots__ = ("key", "val", "freq", "prev", "next")

    def __init__(self, key: int = 0, val: int = 0, freq: int = 1) -> None:
        self.key = key
        self.val = val
        self.freq = freq
        self.prev: _LFUNode | None = None
        self.next: _LFUNode | None = None


class _FreqList:
    """Doubly linked list bucket for keys sharing the same access frequency."""

    def __init__(self) -> None:
        self.head = _LFUNode()  # MRU at head.next
        self.tail = _LFUNode()  # LRU at tail.prev
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    def append_front(self, node: _LFUNode) -> None:
        first = self.head.next
        assert first is not None
        node.prev = self.head
        node.next = first
        self.head.next = node
        first.prev = node
        self.size += 1

    def remove(self, node: _LFUNode) -> None:
        prev_n, next_n = node.prev, node.next
        assert prev_n is not None and next_n is not None
        prev_n.next = next_n
        next_n.prev = prev_n
        node.prev = None
        node.next = None
        self.size -= 1

    def pop_lru(self) -> _LFUNode:
        assert self.size > 0
        lru = self.tail.prev
        assert lru is not None and lru is not self.head
        self.remove(lru)
        return lru


class LFUCache:
    """O(1) get/put cache evicting lowest frequency, breaking ties by LRU."""

    def __init__(self, capacity: int) -> None:
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        self.capacity = capacity
        self.nodes: dict[int, _LFUNode] = {}
        self.freq_buckets: dict[int, _FreqList] = defaultdict(_FreqList)
        self.min_freq = 0

    def _touch(self, node: _LFUNode) -> None:
        old_freq = node.freq
        old_bucket = self.freq_buckets[old_freq]
        old_bucket.remove(node)
        if old_freq == self.min_freq and old_bucket.size == 0:
            self.min_freq += 1
        if old_bucket.size == 0:
            del self.freq_buckets[old_freq]

        node.freq = old_freq + 1
        self.freq_buckets[node.freq].append_front(node)

    def get(self, key: int) -> int:
        node = self.nodes.get(key)
        if node is None:
            return -1
        self._touch(node)
        return node.val

    def put(self, key: int, value: int) -> None:
        if self.capacity == 0:
            return
        node = self.nodes.get(key)
        if node is not None:
            node.val = value
            self._touch(node)
            return

        if len(self.nodes) == self.capacity:
            victim_bucket = self.freq_buckets[self.min_freq]
            victim = victim_bucket.pop_lru()
            if victim_bucket.size == 0:
                del self.freq_buckets[self.min_freq]
            del self.nodes[victim.key]

        fresh = _LFUNode(key, value, freq=1)
        self.nodes[key] = fresh
        self.freq_buckets[1].append_front(fresh)
        self.min_freq = 1


def demo() -> None:
    print("=== Lab 02: Stack, Deque, Linked List & LRU/LFU ===")
    ms = MinStack()
    for x in (3, 1, 1, 2):
        ms.push(x)
    print(f"MinStack min after [3,1,1,2]: {ms.get_min()}, pop={ms.pop()}, min={ms.get_min()}")

    temps = [73, 74, 75, 71, 69, 72, 76, 73]
    print(f"daily_temperatures({temps}) -> {daily_temperatures(temps)}")
    hist = [2, 1, 5, 6, 2, 3]
    print(f"largest_rectangle_histogram({hist}) -> {largest_rectangle_histogram(hist)}")
    swm = [1, 3, -1, -3, 5, 3, 6, 7]
    print(f"sliding_window_maximum({swm}, k=3) -> {sliding_window_maximum(swm, 3)}")

    head = build_linked_list([1, 2, 3, 4])
    rev = reverse_linked_list(head)
    print(f"reverse_linked_list([1, 2, 3, 4]) -> {linked_list_to_list(rev)}")

    n1, n2, n3, n4 = ListNode(10), ListNode(20), ListNode(30), ListNode(40)
    n1.next, n2.next, n3.next, n4.next = n2, n3, n4, n2
    entry = detect_cycle_entry(n1)
    print(f"detect_cycle_entry -> {entry}")

    lru = LRUCache(2)
    lru.put(1, 10)
    lru.put(2, 20)
    _ = lru.get(1)
    lru.put(3, 30)  # evicts key 2
    print(f"LRUCache(2) get(1)={lru.get(1)}, get(2)={lru.get(2)}, get(3)={lru.get(3)}")

    lfu = LFUCache(2)
    lfu.put(1, 100)
    lfu.put(2, 200)
    _ = lfu.get(1)  # key 1 freq=2, key 2 freq=1
    lfu.put(3, 300)  # evicts key 2
    print(f"LFUCache(2) get(1)={lfu.get(1)}, get(2)={lfu.get(2)}, get(3)={lfu.get(3)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Lab 02: Stack, Deque, Linked List & LRU/LFU demo.")
    parser.parse_args()
    demo()
