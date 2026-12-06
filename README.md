# MiniOS - Operating System Simulator (CS 225)

MiniOS is a command-line simulator of the core operating-system subsystems:
processes, CPU scheduling, synchronization, deadlock avoidance and memory
management. It also contains an experiment (probe) that compares our model
with the real Linux kernel, and a benchmark and analysis part (M6) that
compares scheduling algorithms on different workloads.

## Requirements
- Ubuntu 22.04 or 24.04, Python 3.10+, git
- The core uses only the Python standard library.
- `pandas` and `matplotlib` are used only in `analysis.py`.
- The probe needs `taskset` (util-linux). `pstree` (psmisc) is optional.
- `pytest` for the tests.

## How to run
    python3 -m minios                  # interactive shell
    python3 -m minios --script f.txt   # run commands from a file
    python3 -m minios --seed 42        # reproducible randomness
    python3 -m minios probe            # run the Linux validation experiment (M5)

Run the tests:

    python -m pytest -q

## Project layout
    minios/__main__.py   entry point
    minios/shell.py      command shell (REPL)
    minios/pcb.py        process control block and process table (M0)
    minios/scheduler.py  CPU scheduler (M1)
    minios/sync_lab.py   synchronization lab (M2)
    minios/banker.py     Banker's algorithm (M3)
    minios/memory.py     memory management and paging (M4)
    minios/probe.py      Ubuntu validation experiment (M5)
    minios/bench.py      benchmark generator (M6)
    analysis.py          plots from results/bench.csv (M6)
    tests/               automated tests (pytest)
    workloads/           sample.csv, bankers.txt and other input files
    results/             probe.csv, system.txt, bench.csv, plots

## Command list
| Module | Commands |
|---|---|
| M0 | help, load <file>, ps, spawn <name> <arrival> <burst> <priority>, kill <pid>, reset, exit |
| M1 | sched <algo> [quantum]  (algo: fcfs, sjf, srtf, rr, priority) |
| M2 | sync bounded-buffer, sync race, sync philosophers 5 |
| M3 | bankers <file>, request <pid> <r1 r2 ...> |
| M4 | mem init <KB>, mem, malloc <pid> <KB> <strategy>, free <pid>, pagesize <bytes>, pagetable <pid> <f0 f1 f2 ...>, translate <pid> <logical> |
| M5 | probe |
| M6 | bench (see the M6 section) |

For `malloc` the strategy is one of: first, best, worst.

## M0 - shell and process table
- `spawn <name> <arrival> <burst> <priority>` creates a process.
- `load <file>` reads a CSV workload with the header
  `pid,name,arrival,burst,priority`.
- `ps` prints the table of all PCBs. `kill <pid>` terminates a process.
  `reset` clears the process table.
- A lower priority number means a higher priority.

## M1 - CPU scheduler
`sched <algo> [quantum]` runs a tick-driven simulation with integer time on the
loaded processes. Tie-break rule: earlier arrival first, then lower PID.
It prints the Gantt chart, one row per process (PID CT TAT WT RT) and the
averages (AVG_WT, AVG_TAT, AVG_RT, CPU_UTIL, THROUGHPUT, SWITCHES).

## M2 - synchronization lab
Real threads, locks and semaphores (`threading`):
- `sync bounded-buffer`: producers and consumers, buffer size 5, one mutex and
  two semaphores.
- `sync race`: two threads increment a shared counter, first without a lock
  (lost updates) and then with a lock (correct total).
- `sync philosophers 5`: dining philosophers that do not deadlock.

## M3 - Banker's algorithm
- `bankers <file>` reads available, allocation and max, prints the Need matrix
  and then `SAFE: <sequence>` or `UNSAFE`.
- `request <pid> <r1 r2 ...>` prints GRANTED, DENIED (exceeds need),
  DENIED (insufficient available) or DENIED (unsafe state).

## M4 - memory management and paging
- `mem init <KB>` creates a memory of the given size.
- `malloc <pid> <KB> <strategy>` allocates one contiguous block using first fit,
  best fit or worst fit. The PID must exist in the process table.
- `free <pid>` releases the block of that process.
- `mem` prints the memory map (blocks and holes), the total free memory
  (external fragmentation) and the largest hole.
- `pagesize <bytes>` sets the page size and `pagetable <pid> <f0 f1 ...>` maps
  page 0, 1, 2 ... of a process to the given frames.
- `translate <pid> <logical>` prints
  `PAGE=<p> OFFSET=<o> FRAME=<f> PHYSICAL=<addr>`
  or `INVALID: page beyond page table.`

Example (page size 4096, page table 5 2 7 1):

    minios> spawn p1 0 5 1
    minios> pagesize 4096
    minios> pagetable 1 5 2 7 1
    minios> translate 1 9000
    PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480
    minios> translate 1 16400
    INVALID: page beyond page table.

## M5 - Ubuntu validation experiment
Our simulator is only a model, so `probe` checks it against the real Linux
kernel. Run it with `probe` inside the shell or `python3 -m minios probe`.

What it does:
1. Starts 3 CPU-bound and 3 I/O-bound child processes with nice values
   0, 5 and 10 in each group, all pinned to one core with `taskset -c 0`.
2. For every child it reads
   - `voluntary_ctxt_switches` and `nonvoluntary_ctxt_switches` from
     `/proc/<pid>/status`
   - user and system CPU time from `/proc/<pid>/stat`
   - the wall-clock completion time with `time.perf_counter`
3. Writes `results/probe.csv` (one row per child: group, nice, pid, wall_s,
   utime_s, stime_s, voluntary, nonvoluntary) and prints a summary table.
4. Writes `results/system.txt` with the output of `uname -r`,
   `ps -eo pid,ni,pri,stat,comm` and `pstree -p`.

Example run (the numbers change a little from run to run):

    GROUP NICE   PID  WALL(s) UTIME STIME  VOL  NONVOL
    cpu      0  10741    4.513  2.71  0.14     1     261
    cpu      5  10742    8.346  3.69  0.12     1     347
    cpu     10  10743    10.58  3.39  0.09     1     223
    io       0  10744    1.618  0.02  0.05   101      11
    io       5  10745    1.884  0.01  0.06   101      15
    io      10  10746     2.65  0.02  0.04   101      20

What the numbers show:
- CPU-bound children have many non-voluntary switches (the kernel pre-empts
  them) and almost no voluntary ones.
- I/O-bound children have about 100 voluntary switches (they sleep on every
  round) and few non-voluntary ones.
- A higher nice value makes a CPU-bound child finish later.

Each run overwrites `results/probe.csv` and `results/system.txt`.

## M6 - benchmark and analysis (status: not finished yet)
This part follows the assignment text and is the work of Member 3.
- `bench` generates 3 seeded workloads of 50 processes each: CPU-heavy (long
  bursts), interactive (many short bursts) and mixed (80% short, 20% long).
- It runs fcfs, sjf, srtf, priority and rr on each workload, with at least 10
  seeds and an RR quantum sweep of 1, 2, 4, 8 and 16.
- Results are written to `results/bench.csv` with the columns
  `workload,seed,algo,quantum,avg_wt,avg_tat,avg_rt,cpu_util,throughput,switches`.
- `python3 analysis.py` reads `results/bench.csv` and saves at least 3 plots to
  `results/plots/` (average waiting time per algorithm and workload with a 95%
  confidence interval, RR quantum versus waiting time and switches, and one
  more).

## Error format
Every error prints `ERR <code>: <message>` and the shell returns to the prompt.

## Error codes
| Code | Meaning |
|---|---|
| 1 | unknown command |
| 2 | wrong number of arguments (usage) |
| 3 | invalid number |
| 4 | no such PID |
| 5 | file cannot be read or has a bad format |
| 6 | duplicate PID |
| 7 | action not allowed in this state |
| 99 | internal error |

## Task split
| Member | Modules |
|---|---|
| Member 1 (amna-batool) | M0, M1, M2, M3, M4 |
| Member 2 (nayab-gul701) | M5 (probe), tests for M4 and M5, README |
| Member 3 (Khansa279) | M6 (bench.py, analysis.py) |

## Known limitations
- `probe` needs Linux with `taskset` and `/proc`. If `pstree` is missing,
  `system.txt` says so.
- `probe` takes about 10 to 15 seconds, because all six children share one core.
- `malloc`, `pagetable` and `translate` need the PID to exist in the process
  table first (use `spawn` or `load`).
- `pagesize` clears all existing page tables.
- Memory is simulated in whole KB and there is no compaction, so external
  fragmentation can block a request even when enough total memory is free.
- Stretch items for M4 (TLB, page replacement) and M5 (other scheduling
  policies such as SCHED_RR) are not implemented.
- M5 stretch, SCHED_BATCH: `run_probe(batch=True, tag='_batch')` runs the
  children with the SCHED_BATCH policy. Results are in
  `results/probe_batch.csv` and `results/system_batch.txt`.
- M5 stretch, 1 core versus all cores: `run_probe(pin=False, tag='_allcores')`
  runs the same children without `taskset`. It is not a shell command yet.
  Results are in `results/probe_allcores.csv` and `results/system_allcores.txt`.
- M6 (`bench.py`, `analysis.py`) is not finished yet.
