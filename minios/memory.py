"""M4: Contiguous memory allocation and paging."""

from minios.tlb import TLB

from minios.pcb import (
    MiniOSError, E_BAD_NUMBER, E_BAD_STATE, E_NO_SUCH_PID
)


class MemoryManager:
    def __init__(self):
        self.total_kb = None
        self.allocations = {}
        self.page_size = None
        self.page_tables = {}
        self.tlb = TLB(capacity=4)

    def init(self, size_kb):
        if size_kb <= 0:
            raise MiniOSError(E_BAD_NUMBER, "memory size must be positive")

        self.total_kb = size_kb
        self.allocations.clear()
        print(f"OK: initialized {size_kb} KB memory")

    def _require_memory(self):
        if self.total_kb is None:
            raise MiniOSError(E_BAD_STATE, "run mem init <KB> first")

    def _holes(self):
        self._require_memory()
        holes = []
        cursor = 0

        for pid, (start, size) in sorted(
            self.allocations.items(), key=lambda item: item[1][0]
        ):
            if start > cursor:
                holes.append((cursor, start - cursor))
            cursor = start + size

        if cursor < self.total_kb:
            holes.append((cursor, self.total_kb - cursor))

        return holes

    def malloc(self, pid, size_kb, strategy):
        self._require_memory()

        if pid <= 0 or size_kb <= 0:
            raise MiniOSError(E_BAD_NUMBER, "PID and size must be positive")

        if pid in self.allocations:
            raise MiniOSError(E_BAD_STATE, f"PID {pid} already allocated")

        strategy = strategy.lower()

        if strategy not in ("first", "best", "worst"):
            raise MiniOSError(E_BAD_NUMBER, "strategy must be first, best or worst")

        holes = self._holes()
        candidates = [h for h in holes if h[1] >= size_kb]

        if not candidates:
            raise MiniOSError(E_BAD_STATE, "not enough contiguous memory")

        if strategy == "first":
            chosen = candidates[0]
        elif strategy == "best":
            chosen = min(candidates, key=lambda h: (h[1], h[0]))
        else:
            chosen = max(candidates, key=lambda h: (h[1], -h[0]))

        start = chosen[0]
        self.allocations[pid] = (start, size_kb)

        print(
            f"OK: allocated PID {pid}: START={start} KB "
            f"SIZE={size_kb} KB ({strategy.upper()} FIT)"
        )

    def free(self, pid):
        self._require_memory()

        if pid not in self.allocations:
            raise MiniOSError(E_NO_SUCH_PID, f"PID {pid} has no allocation")

        start, size = self.allocations.pop(pid)

        print(f"OK: freed PID {pid}: START={start} KB SIZE={size} KB")

    def show_memory(self):
        self._require_memory()

        print(f"MEMORY MAP: {self.total_kb} KB")

        cursor = 0

        for pid, (start, size) in sorted(
            self.allocations.items(), key=lambda item: item[1][0]
        ):
            if start > cursor:
                print(f"HOLE: START={cursor} KB SIZE={start-cursor} KB")

            print(f"PID {pid}: START={start} KB SIZE={size} KB")
            cursor = start + size

        if cursor < self.total_kb:
            print(f"HOLE: START={cursor} KB SIZE={self.total_kb-cursor} KB")

        holes = self._holes()
        total = sum(size for _, size in holes)
        largest = max((size for _, size in holes), default=0)

        print(f"TOTAL FREE / EXTERNAL FRAGMENTATION: {total} KB")
        print(f"LARGEST HOLE: {largest} KB")

    def set_page_size(self, size):
        if size <= 0:
            raise MiniOSError(E_BAD_NUMBER, "page size must be positive")

        self.page_size = size
        self.page_tables.clear()
        self.tlb.clear()

        print(f"OK: page size set to {size} bytes")

    def set_page_table(self, pid, frames):
        if self.page_size is None:
            raise MiniOSError(E_BAD_STATE, "run pagesize <bytes> first")

        if pid <= 0 or not frames or any(f < 0 for f in frames):
            raise MiniOSError(E_BAD_NUMBER, "invalid PID or frame numbers")

        self.page_tables[pid] = list(frames)
        self.tlb.invalidate_pid(pid)
        print(f"OK: page table set for PID {pid}: {frames}")

    def translate(self, pid, logical):
        if self.page_size is None:
            raise MiniOSError(E_BAD_STATE, "run pagesize <bytes> first")

        if logical < 0:
            raise MiniOSError(E_BAD_NUMBER, "logical address cannot be negative")

        if pid not in self.page_tables:
            raise MiniOSError(E_NO_SUCH_PID, f"no page table for PID {pid}")

        page = logical // self.page_size
        offset = logical % self.page_size
        frames = self.page_tables[pid]

        if page >= len(frames):
            print("INVALID: page beyond page table.")
            return

        frame = self.tlb.lookup(pid, page)
        status = "HIT"

        if frame is None:
            status = "MISS"
            frame = frames[page]
            self.tlb.insert(pid, page, frame)

        physical = frame * self.page_size + offset

        print(
            f"PAGE={page} OFFSET={offset} "
            f"FRAME={frame} PHYSICAL={physical} TLB={status}"
        )
