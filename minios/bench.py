"""bench.py - benchmark generator (M6).

Lecture 7 (ch. 6): different workloads favour different scheduling
algorithms, so we generate seeded workloads and compare the algorithms.
Only the standard library is used (rule C1).
"""
import csv
import os
import random

from minios.pcb import PCB, MiniOSError, E_USAGE
from minios.scheduler import simulate

NUM_PROCS = 50
WORKLOADS = ("cpu", "interactive", "mixed")

SHORT_BURST = (1, 5)        # (min, max) burst length in ticks
LONG_BURST = (20, 60)
# arrival times are spread over this many ticks
ARRIVAL_SPREAD = {"cpu": 200, "interactive": 80, "mixed": 150}


def make_workload(kind, seed, n=NUM_PROCS):
    """Build n PCBs for one workload kind, using the given seed."""
    # Lecture 7 (ch. 6): workload characterisation. CPU-heavy jobs have
    # long bursts, interactive jobs have short bursts, and a mixed
    # workload has 80% short and 20% long jobs. A private random
    # generator makes the same seed give the same workload every time.
    if kind not in WORKLOADS:
        raise MiniOSError(E_USAGE, "unknown workload '%s' (use %s)"
                          % (kind, "|".join(WORKLOADS)))
    rng = random.Random(seed)
    if kind == "cpu":
        lengths = ["long"] * n
    elif kind == "interactive":
        lengths = ["short"] * n
    else:
        n_long = n // 5
        lengths = ["long"] * n_long + ["short"] * (n - n_long)
        rng.shuffle(lengths)
    procs = []
    for pid, length in enumerate(lengths, start=1):
        low, high = SHORT_BURST if length == "short" else LONG_BURST
        arrival = rng.randint(0, ARRIVAL_SPREAD[kind])
        burst = rng.randint(low, high)
        priority = rng.randint(1, 5)
        procs.append(PCB(pid, "P%d" % pid, arrival, burst, priority))
    return procs


COLUMNS = ["workload", "seed", "algo", "quantum", "avg_wt", "avg_tat",
           "avg_rt", "cpu_util", "throughput", "switches"]
SEEDS = tuple(range(1, 11))             # 10 seeds per workload
QUANTA = (1, 2, 4, 8, 16)               # RR quantum sweep
NON_RR_ALGOS = ("fcfs", "sjf", "srtf", "priority")


def run_one(kind, seed, algo, quantum=None):
    """Run one algorithm on one seeded workload; return one CSV row."""
    # Lecture 7 (ch. 6): scheduling criteria. One run of one algorithm gives
    # one CSV row: waiting, turnaround and response time, CPU use and switches.
    pcbs = make_workload(kind, seed)
    result = simulate(pcbs, algo, quantum)
    return {
        "workload": kind,
        "seed": seed,
        "algo": algo,
        "quantum": "" if quantum is None else quantum,
        "avg_wt": round(result["avg_wt"], 4),
        "avg_tat": round(result["avg_tat"], 4),
        "avg_rt": round(result["avg_rt"], 4),
        "cpu_util": round(result["cpu_util"], 4),
        "throughput": round(result["throughput"], 6),
        "switches": result["switches"],
    }


def run_benchmark(seeds=SEEDS):
    """Run every algorithm on every workload for every seed."""
    # Lecture 7 (ch. 6): comparing scheduling algorithms. Non-RR
    # algorithms run once per seed; RR runs once per quantum value.
    rows = []
    for kind in WORKLOADS:
        for seed in seeds:
            for algo in NON_RR_ALGOS:
                rows.append(run_one(kind, seed, algo))
            for quantum in QUANTA:
                rows.append(run_one(kind, seed, "rr", quantum))
    return rows


def write_csv(rows, path, columns=COLUMNS):
    """Write the rows to a CSV file with the exact column names."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


FAIRNESS_COLUMNS = ["workload", "seed", "algo", "quantum", "max_wt", "jain"]


def jain_index(waits):
    """Jain's fairness index of a list of waiting times."""
    squares = sum(w * w for w in waits)
    if squares == 0:
        return 1.0              # nobody waited, so it is perfectly fair
    return sum(waits) ** 2 / (len(waits) * squares)


def fairness(kind, seed, algo, quantum=None):
    """Return the maximum waiting time and Jain's index of one run."""
    # Lecture 7 (ch. 6): starvation and fairness. The longest wait shows
    # which process suffers most when the scheduler favours short jobs.
    result = simulate(make_workload(kind, seed), algo, quantum)
    waits = [row["wt"] for row in result["rows"]]
    return {"workload": kind, "seed": seed, "algo": algo,
            "quantum": "" if quantum is None else quantum,
            "max_wt": max(waits), "jain": round(jain_index(waits), 4)}


def run_fairness(seeds=SEEDS):
    """Fairness numbers for every algorithm, workload and seed."""
    rows = []
    for kind in WORKLOADS:
        for seed in seeds:
            for algo in NON_RR_ALGOS:
                rows.append(fairness(kind, seed, algo))
            for quantum in QUANTA:
                rows.append(fairness(kind, seed, "rr", quantum))
    return rows


def main(path="results/bench.csv", fair_path="results/fairness.csv"):
    """Run the whole benchmark and save it to results/bench.csv."""
    rows = run_benchmark()
    write_csv(rows, path)
    print("wrote %d rows to %s" % (len(rows), path))
    fair_rows = run_fairness()
    write_csv(fair_rows, fair_path, FAIRNESS_COLUMNS)
    print("wrote %d rows to %s" % (len(fair_rows), fair_path))   


if __name__ == "__main__":
    main()
