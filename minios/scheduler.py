"""scheduler.py - tick-driven CPU scheduling simulator (M1).

Lecture 7 (ch. 6): the CPU scheduler picks which READY process runs next.
Time is an integer tick counter. No time.sleep is used (rule C2).
"""
from minios.pcb import MiniOSError, E_USAGE, E_BAD_STATE

ALGOS = ("fcfs", "sjf")      # Part 2 adds srtf, rr, priority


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
    algo = algo.lower()
    if algo not in ALGOS:
        raise MiniOSError(E_USAGE,
                          "unknown algorithm '%s' (use %s)"
                          % (algo, "|".join(ALGOS)))
    procs = [Proc(p) for p in pcbs if p.state != "TERMINATED"]
    if not procs:
        raise MiniOSError(E_BAD_STATE, "no runnable processes (use load or spawn)")
    if algo == "fcfs":
        timeline = run_nonpreemptive(procs, pick_fcfs)
    else:
        timeline = run_nonpreemptive(procs, pick_sjf)
    return summarize(procs, timeline)


def summarize(procs, timeline):
    """Compute CT, TAT, WT, RT per process and the averages."""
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
