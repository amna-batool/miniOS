"""pcb.py - Process Control Block (PCB), process table and error type (M0).

Lecture 4 (ch. 3): a PCB is the record the OS keeps about one process.
"""
import csv

# ---- Error codes, used in the format "ERR <code>: <message>" ----
E_UNKNOWN_COMMAND = 1
E_USAGE = 2            # wrong number of arguments
E_BAD_NUMBER = 3       # argument is not a valid number
E_NO_SUCH_PID = 4
E_FILE = 5             # file cannot be read or has a bad format
E_DUPLICATE_PID = 6
E_BAD_STATE = 7        # action not allowed in the current state
E_INTERNAL = 99

STATES = ("NEW", "READY", "RUNNING", "WAITING", "TERMINATED")
CSV_HEADER = ["pid", "name", "arrival", "burst", "priority"]


class MiniOSError(Exception):
    """An error that carries an error code, so the shell can print
    'ERR <code>: <message>'."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def parse_int(text, what, minimum=0):
    """Convert text to an integer >= minimum, or raise MiniOSError."""
    try:
        value = int(text)
    except ValueError:
        raise MiniOSError(E_BAD_NUMBER,
                          f"{what} must be an integer, got '{text}'")
    if value < minimum:
        raise MiniOSError(E_BAD_NUMBER,
                          f"{what} must be >= {minimum}, got {value}")
    return value


class PCB:
    """Process Control Block: everything the OS stores about one process."""

    def __init__(self, pid, name, arrival, burst, priority):
        self.pid = pid
        self.name = name
        self.state = "NEW"
        self.arrival = arrival
        self.burst = burst
        self.remaining = burst      # CPU time still needed
        self.priority = priority    # lower number = higher priority
        self.first_run = None       # tick when it first got the CPU
        self.finish = None          # tick when it finished

    def reset_runtime(self):
        """Put the process back to its starting state (used before a
        scheduling run in Phase 3)."""
        self.state = "NEW"
        self.remaining = self.burst
        self.first_run = None
        self.finish = None


class ProcessTable:
    """All PCBs, stored in a dictionary: pid -> PCB."""

    def __init__(self):
        self.procs = {}
        self.next_pid = 1

    def add(self, pid, name, arrival, burst, priority):
        """Insert a PCB with a given pid."""
        if pid in self.procs:
            raise MiniOSError(E_DUPLICATE_PID, f"PID {pid} already exists")
        pcb = PCB(pid, name, arrival, burst, priority)
        self.procs[pid] = pcb
        if pid >= self.next_pid:
            self.next_pid = pid + 1
        return pcb

    def spawn(self, name, arrival, burst, priority):
        """Create a new process with the next free PID."""
        return self.add(self.next_pid, name, arrival, burst, priority)

    def get(self, pid):
        """Find a PCB by pid or raise ERR 4."""
        if pid not in self.procs:
            raise MiniOSError(E_NO_SUCH_PID, f"no such process: PID {pid}")
        return self.procs[pid]

    def kill(self, pid):
        """Move a process to TERMINATED (it stays visible in ps)."""
        pcb = self.get(pid)
        if pcb.state == "TERMINATED":
            raise MiniOSError(E_BAD_STATE, f"PID {pid} is already TERMINATED")
        pcb.state = "TERMINATED"
        return pcb

    def clear(self):
        """Remove every process and restart PIDs from 1."""
        self.procs = {}
        self.next_pid = 1

    def all(self):
        """All PCBs sorted by pid."""
        return [self.procs[p] for p in sorted(self.procs)]

    def load(self, path):
        """Replace the table with the processes in a CSV file.
        The file is checked completely first, so a bad file changes nothing."""
        entries = read_workload(path)
        self.clear()
        for entry in entries:
            self.add(*entry)
        return len(entries)


def read_workload(path):
    """Read and validate a workload CSV. Return a list of
    (pid, name, arrival, burst, priority) tuples."""
    # Lecture 4 (ch. 3): process creation. Each CSV row describes one
    # process that will later become a PCB in the NEW state.
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    except OSError as exc:
        raise MiniOSError(E_FILE, f"cannot read '{path}': {exc.strerror}")
    except (UnicodeDecodeError, csv.Error):
        raise MiniOSError(E_FILE, f"'{path}' is not a valid text/CSV file")
    rows = [r for r in rows if any(cell.strip() for cell in r)]
    if not rows:
        raise MiniOSError(E_FILE, f"'{path}' is empty")
    if [c.strip().lower() for c in rows[0]] != CSV_HEADER:
        raise MiniOSError(E_FILE,
                          "bad header, expected: " + ",".join(CSV_HEADER))
    entries = []
    seen = set()
    for n, row in enumerate(rows[1:], start=1):
        if len(row) != 5:
            raise MiniOSError(E_FILE,
                              f"row {n}: expected 5 fields, got {len(row)}")
        pid = parse_int(row[0].strip(), f"row {n} pid", 1)
        name = row[1].strip()
        if not name:
            raise MiniOSError(E_FILE, f"row {n}: name is empty")
        arrival = parse_int(row[2].strip(), f"row {n} arrival", 0)
        burst = parse_int(row[3].strip(), f"row {n} burst", 1)
        priority = parse_int(row[4].strip(), f"row {n} priority", 0)
        if pid in seen:
            raise MiniOSError(E_DUPLICATE_PID,
                              f"row {n}: PID {pid} appears twice")
        seen.add(pid)
        entries.append((pid, name, arrival, burst, priority))
    return entries
