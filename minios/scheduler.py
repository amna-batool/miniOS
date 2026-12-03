"""scheduler.py - tick-driven CPU scheduling simulator (M1).

Lecture 7 (ch. 6): the CPU scheduler picks which READY process runs next.
Time is an integer tick counter. No time.sleep is used (rule C2).
"""
from minios.pcb import MiniOSError, E_USAGE, E_BAD_NUMBER, E_BAD_STATE

ALGOS = ("fcfs", "sjf", "srtf", "rr", "priority")
DEFAULT_QUANTUM = 4


class Proc:
    """A simple copy of a PCB used during one simulation run."""

    def __init__(self, pcb):
        self.pid = pcb.pid
        self.name = pcb.name
        self.arrival = pcb.arrival
        self.burst = pcb.burst
        self.priority = pcb.priority
        self.remaining = pcb.burst
        self.first_run = None
        self.finish = None


# ---- "who runs next" functions: each returns one Proc from `ready` ----

def pick_fcfs(ready):
    """First-Come First-Served: earliest arrival, then lower PID (rule C5)."""
    return min(ready, key=lambda p: (p.arrival, p.pid))


def pick_sjf(ready):
    """Shortest Job First: smallest burst, ties by arrival then PID."""
    return min(ready, key=lambda p: (p.burst, p.arrival, p.pid))


def pick_srtf(ready):
    """Shortest Remaining Time First: smallest remaining time,
    ties by arrival then PID."""
    return min(ready, key=lambda p: (p.remaining, p.arrival, p.pid))


def pick_priority(ready):
    """Priority: lowest number = highest priority, ties by arrival, PID."""
    return min(ready, key=lambda p: (p.priority, p.arrival, p.pid))


PICKERS = {"fcfs": pick_fcfs, "sjf": pick_sjf, "priority": pick_priority}


# ---- simulation engines: each returns a timeline (one entry per tick) ----

def run_nonpreemptive(procs, pick):
    """Simulate a non-preemptive algorithm tick by tick.
    Return a list with one entry per tick: a Proc, or None for idle."""
    # Lecture 7 (ch. 6): non-preemptive scheduling. Once a process gets the
    # CPU it keeps it until its burst ends; the scheduler only decides
    # when the CPU is free. Here we advance the clock one tick at a time.
    timeline = []
    time = 0
    current = None
    left = len(procs)
    while left > 0:
        if current is None:
            ready = [p for p in procs
                     if p.arrival <= time and p.finish is None]
            if ready:
                current = pick(ready)
                current.first_run = time
        if current is None:
            timeline.append(None)           # CPU idle this tick
        else:
            timeline.append(current)        # current runs for this tick
            current.remaining -= 1
        time += 1
        if current is not None and current.remaining == 0:
            current.finish = time
            current = None
            left -= 1
    return timeline


def run_preemptive(procs, pick):
    """Simulate a pre-emptive algorithm (SRTF): choose again every tick."""
    # Lecture 7 (ch. 6): pre-emptive scheduling. At every tick the
    # scheduler looks at all arrived processes and may take the CPU away
    # from the running one if another process is now a better choice.
    timeline = []
    time = 0
    left = len(procs)
    while left > 0:
        ready = [p for p in procs if p.arrival <= time and p.finish is None]
        if not ready:
            timeline.append(None)           # CPU idle this tick
            time += 1
            continue
        current = pick(ready)
        if current.first_run is None:
            current.first_run = time
        timeline.append(current)
        current.remaining -= 1
        time += 1
        if current.remaining == 0:
            current.finish = time
            left -= 1
    return timeline


def run_round_robin(procs, quantum):
    """Simulate Round Robin with a time quantum."""
    # Lecture 7 (ch. 6): Round Robin. Processes wait in a FIFO ready queue
    # and each gets the CPU for at most `quantum` ticks. If it is not
    # finished it goes to the back of the queue. Rule C5: arrivals at the
    # tick a quantum ends are added BEFORE the pre-empted process.
    waiting = sorted(procs, key=lambda p: (p.arrival, p.pid))  # not arrived
    ready = []                  # the ready queue (front = index 0)
    timeline = []
    time = 0
    current = None
    used = 0                    # ticks used in the current quantum
    preempted = None
    left = len(procs)
    while left > 0:
        while waiting and waiting[0].arrival <= time:
            ready.append(waiting.pop(0))        # new arrivals first
        if preempted is not None:
            ready.append(preempted)             # then the pre-empted one
            preempted = None
        if current is None and ready:
            current = ready.pop(0)
            used = 0
            if current.first_run is None:
                current.first_run = time
        if current is None:
            timeline.append(None)               # CPU idle this tick
            time += 1
            continue
        timeline.append(current)
        current.remaining -= 1
        used += 1
        time += 1
        if current.remaining == 0:
            current.finish = time
            left -= 1
            current = None
        elif used == quantum:
            preempted = current                 # quantum over, not finished
            current = None
    return timeline


# ---- Gantt chart, switches and the main entry point ----

def build_gantt(timeline):
    """Merge consecutive equal ticks into segments [start, label, end, pid]."""
    segments = []
    for t, proc in enumerate(timeline):
        label = "IDLE" if proc is None else proc.name
        if segments and segments[-1][1] == label \
                and (proc is None or segments[-1][3] == proc.pid):
            segments[-1][2] = t + 1
        else:
            segments.append([t, label, t + 1, None if proc is None else proc.pid])
    return segments


def count_switches(timeline):
    """Count how many times the CPU moves to a different process.
    Idle ticks are skipped, so P1 -> idle -> P2 counts as one switch."""
    switches = 0
    last = None
    for proc in timeline:
        if proc is None:
            continue
        if last is not None and proc.pid != last:
            switches += 1
        last = proc.pid
    return switches


def simulate(pcbs, algo, quantum=None):
    """Run a scheduling algorithm on copies of the PCBs.
    Return a dictionary with the Gantt segments, per-process results and
    the summary numbers."""
    # Lecture 7 (ch. 6): the dispatcher. We copy the PCBs, pick the policy
    # (FCFS, SJF, SRTF, RR or Priority) and run the tick-driven simulation.
    algo = algo.lower()
    if algo not in ALGOS:
        raise MiniOSError(E_USAGE,
                          "unknown algorithm '%s' (use %s)"
                          % (algo, "|".join(ALGOS)))
    if quantum is None:
        quantum = DEFAULT_QUANTUM
    if quantum < 1:
        raise MiniOSError(E_BAD_NUMBER, "quantum must be >= 1, got %d" % quantum)
    procs = [Proc(p) for p in pcbs if p.state != "TERMINATED"]
    if not procs:
        raise MiniOSError(E_BAD_STATE, "no runnable processes (use load or spawn)")
    if algo == "rr":
        timeline = run_round_robin(procs, quantum)
    elif algo == "srtf":
        timeline = run_preemptive(procs, pick_srtf)
    else:
        timeline = run_nonpreemptive(procs, PICKERS[algo])
    return summarize(procs, timeline)


def summarize(procs, timeline):
    """Compute CT, TAT, WT, RT per process and the averages."""
    # Lecture 7 (ch. 6): scheduling criteria. CT = finish time,
    # TAT = CT - arrival, WT = TAT - burst, RT = first run - arrival,
    # CPU utilisation = busy ticks / total ticks, throughput = jobs / time.
    total = len(timeline)
    busy = sum(1 for p in timeline if p is not None)
    rows = []
    for p in sorted(procs, key=lambda q: q.pid):
        tat = p.finish - p.arrival
        rows.append({"name": p.name, "ct": p.finish, "tat": tat,
                     "wt": tat - p.burst, "rt": p.first_run - p.arrival})
    n = len(rows)
    return {
        "gantt": build_gantt(timeline),
        "rows": rows,
        "avg_wt": sum(r["wt"] for r in rows) / n,
        "avg_tat": sum(r["tat"] for r in rows) / n,
        "avg_rt": sum(r["rt"] for r in rows) / n,
        "cpu_util": 100.0 * busy / total,
        "throughput": n / total,
        "switches": count_switches(timeline),
    }


def format_result(result):
    """Turn a result dictionary into the exact output lines of the PDF."""
    gantt = " ".join("[%d-%s-%d]" % (s, label, e)
                     for s, label, e, _pid in result["gantt"])
    lines = ["GANTT: " + gantt, "PID CT TAT WT RT"]
    for r in result["rows"]:
        lines.append("%s %d %d %d %d" % (r["name"], r["ct"], r["tat"],
                                         r["wt"], r["rt"]))
    lines.append("AVG_WT=%.2f AVG_TAT=%.2f AVG_RT=%.2f CPU_UTIL=%.2f%% "
                 "THROUGHPUT=%.2f SWITCHES=%d"
                 % (result["avg_wt"], result["avg_tat"], result["avg_rt"],
                    result["cpu_util"], result["throughput"],
                    result["switches"]))
    return lines
