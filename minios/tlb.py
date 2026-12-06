"""Translation Lookaside Buffer with LRU replacement."""

from collections import OrderedDict


class TLB:
    def __init__(self, capacity=4):
        if capacity <= 0:
            raise ValueError("TLB capacity must be positive")

        self.capacity = capacity
        self.entries = OrderedDict()
        self.hits = 0
        self.misses = 0

    def lookup(self, pid, page):
        key = (pid, page)

        if key not in self.entries:
            self.misses += 1
            return None

        self.hits += 1
        self.entries.move_to_end(key)
        return self.entries[key]

    def insert(self, pid, page, frame):
        key = (pid, page)

        if key in self.entries:
            self.entries.move_to_end(key)
        else:
            if len(self.entries) >= self.capacity:
                self.entries.popitem(last=False)

        self.entries[key] = frame

    def invalidate_pid(self, pid):
        for key in list(self.entries):
            if key[0] == pid:
                del self.entries[key]

    def clear(self):
        self.entries.clear()
        self.hits = 0
        self.misses = 0

    @property
    def total_accesses(self):
        return self.hits + self.misses

    @property
    def hit_ratio(self):
        if self.total_accesses == 0:
            return 0.0
        return self.hits / self.total_accesses

    def effective_access_time(self, memory_ns=100, tlb_ns=10):
        hit = self.hit_ratio
        return (
            hit * (tlb_ns + memory_ns)
            + (1 - hit) * (tlb_ns + 2 * memory_ns)
        )

    def show_stats(self):
        print(f"TLB CAPACITY: {self.capacity}")
        print(f"TLB HITS: {self.hits}")
        print(f"TLB MISSES: {self.misses}")
        print(f"TLB HIT RATIO: {self.hit_ratio:.2%}")
        print(
            "EFFECTIVE ACCESS TIME: "
            f"{self.effective_access_time():.2f} ns"
        )
        print(f"TLB ENTRIES: {list(self.entries.items())}")
