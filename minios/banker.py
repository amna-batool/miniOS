
"""banker.py - Banker's deadlock avoidance algorithm.

Lecture 10 and 11 (ch. 7):
Safety algorithm and resource-request algorithm.
"""

from minios.pcb import MiniOSError, E_FILE


class BankerSystem:
    """Resource allocation state for Banker's algorithm."""

    def __init__(self, available, allocation, maximum):
        self.available = available[:]
        self.allocation = [row[:] for row in allocation]
        self.maximum = [row[:] for row in maximum]
        self.n = len(allocation)
        self.m = len(available)

        self.need = [
            [maximum[i][j] - allocation[i][j]
             for j in range(self.m)]
            for i in range(self.n)
        ]

    @classmethod
    def load(cls, path):
        """Read and validate a Banker's input file."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = [
                    line.strip() for line in f
                    if line.strip()
                ]
        except OSError as exc:
            raise MiniOSError(
                E_FILE, f"cannot read '{path}': {exc}"
            )

        try:
            if not lines or not lines[0].startswith("available "):
                raise ValueError("expected available row")

            available = list(map(int, lines[0].split()[1:]))

            if not available or any(x < 0 for x in available):
                raise ValueError("invalid available resources")

            if lines[1].lower() != "allocation":
                raise ValueError("expected allocation section")

            max_index = lines.index("max")

            allocation = [
                list(map(int, lines[i].split()))
                for i in range(2, max_index)
            ]

            maximum = [
                list(map(int, lines[i].split()))
                for i in range(max_index + 1, len(lines))
            ]

            if not allocation or len(allocation) != len(maximum):
                raise ValueError("allocation/max process count mismatch")

            m = len(available)

            for matrix in (allocation, maximum):
                for row in matrix:
                    if len(row) != m or any(x < 0 for x in row):
                        raise ValueError("invalid matrix dimensions or values")

            for i in range(len(allocation)):
                for j in range(m):
                    if allocation[i][j] > maximum[i][j]:
                        raise ValueError("allocation exceeds maximum")

            return cls(available, allocation, maximum)

        except (ValueError, IndexError) as exc:
            raise MiniOSError(E_FILE, f"bad Banker's file: {exc}")

    def safety_check(self):
        """Lecture concept: find a safe sequence using Work and Finish."""
        work = self.available[:]
        finish = [False] * self.n
        sequence = []

        while len(sequence) < self.n:
            found = False

            for i in range(self.n):
                if finish[i]:
                    continue

                if all(self.need[i][j] <= work[j]
                       for j in range(self.m)):
                    for j in range(self.m):
                        work[j] += self.allocation[i][j]

                    finish[i] = True
                    sequence.append(i + 1)
                    found = True
                    break

            if not found:
                return False, []

        return True, sequence

    def request_resources(self, pid, request):
        """Lecture concept: tentatively allocate, check safety, rollback."""
        if pid < 1 or pid > self.n:
            raise MiniOSError(4, f"no such process: PID {pid}")

        if len(request) != self.m:
            raise MiniOSError(
                2, f"request requires {self.m} resource values"
            )

        if any(value < 0 for value in request):
            raise MiniOSError(3, "request values must be non-negative")

        i = pid - 1

        if any(request[j] > self.need[i][j]
               for j in range(self.m)):
            return "DENIED (exceeds need)"

        if any(request[j] > self.available[j]
               for j in range(self.m)):
            return "DENIED (insufficient available)"

        old_available = self.available[:]
        old_allocation = self.allocation[i][:]
        old_need = self.need[i][:]

        for j in range(self.m):
            self.available[j] -= request[j]
            self.allocation[i][j] += request[j]
            self.need[i][j] -= request[j]

        safe, sequence = self.safety_check()

        if not safe:
            self.available = old_available
            self.allocation[i] = old_allocation
            self.need[i] = old_need
            return "DENIED (unsafe state)"

        return "GRANTED"

    def print_need(self):
        """Print the Need matrix."""
        print("NEED MATRIX")
        print("PID " + " ".join(f"R{j + 1}" for j in range(self.m)))

        for i, row in enumerate(self.need):
            print(f"P{i + 1}   " + " ".join(map(str, row)))

    def print_safety(self):
        """Print the safety algorithm result."""
        safe, sequence = self.safety_check()

        if safe:
            formatted = ",".join(f"P{pid}" for pid in sequence)
            print(f"SAFE: <{formatted}>")
        else:
            print("UNSAFE")

        return safe
