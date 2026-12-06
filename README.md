# MiniOS - Operating System Simulator (CS 225)

MiniOS is a small command-line simulator of the main parts of an operating
system. You type commands at a `minios>` prompt (or feed them from a script
file) and it simulates:

- **processes** (a process table with PCBs),
- **CPU scheduling** (FCFS, SJF, SRTF, Round Robin, Priority),
- **synchronization** (producer/consumer, race condition, dining philosophers),
- **deadlock avoidance** (Banker's algorithm),
- **memory management** (first/best/worst-fit allocation, paging, a 4-entry LRU TLB, and FIFO/LRU/Optimal page replacement).

Two extra parts check and compare the model: `probe` runs a real experiment on
the Linux kernel and compares it with our model (M5), and `bench` with
`analysis.py` compares the scheduling algorithms on many generated workloads
(M6).

## Requirements

- Ubuntu 22.04 or 24.04, Python 3.10 or newer, git
- The simulator itself uses **only the Python standard library**.
- `pandas` and `matplotlib` are used **only** in `analysis.py` (the plots).
- `probe` needs `taskset` (package `util-linux`). `pstree` (package `psmisc`)
  is optional.
- `pytest` is needed to run the tests.

Setup used by the team:

    git clone https://github.com/amna-batool/miniOS.git
    cd miniOS
    python3 -m venv .venv
    source .venv/bin/activate
    pip install pytest pandas matplotlib

## How to run

    python3 -m minios                  # interactive shell
    python3 -m minios --script f.txt   # run the commands in a file
    python3 -m minios --seed 42        # reproducible randomness in the shell
    python3 -m minios probe            # run the Linux validation experiment (M5)

Run everything from the project folder (the one that contains `minios/` and
`analysis.py`), because the result files are written to `results/` relative to
the current folder.

Run the tests:

    python -m pytest -q

Run the benchmark and make the plots (M6):

    python3 -m minios.bench     # writes results/bench.csv and results/fairness.csv
    python3 analysis.py         # reads those files, saves the plots in results/plots/

## Project layout

    minios/__main__.py   entry point (the only one: python3 -m minios)
    minios/shell.py      command shell (REPL) and all command handlers
    minios/pcb.py        process control block, process table, error codes (M0)
    minios/scheduler.py  CPU scheduler (M1)
    minios/sync_lab.py   synchronization lab (M2)
    minios/banker.py     Banker's algorithm (M3)
    minios/memory.py     memory management, paging and TLB integration (M4)
    minios/tlb.py        Translation Lookaside Buffer with LRU replacement
    minios/paging.py     FIFO, LRU and Optimal page replacement
    minios/probe.py      Ubuntu validation experiment (M5)
    minios/bench.py      workload generator, benchmark and fairness numbers (M6)
    analysis.py          plots and summary table from the CSV files (M6)
    tests/               automated tests (pytest)
    workloads/           sample.csv, bankers.txt and other input files
    results/             probe and benchmark CSV files, system info, plots/
    report_m5.txt, report_nayab.txt, report_khansa.txt   report text of the members

## Command list

| Module | Commands |
|---|---|
| M0 | help, load <file>, ps, spawn <name> <arrival> <burst> <priority>, kill <pid>, reset, exit |
| M1 | sched <algo> [quantum] [--animate]  (algo: fcfs, sjf, srtf, rr, priority) |
| M2 | sync bounded-buffer, sync race, sync philosophers 5 |
| M3 | bankers <file>, request <pid> <r1 r2 ...> |
| M4 | mem init <KB>, mem, malloc <pid> <KB> <strategy>, free <pid>, pagesize <bytes>, pagetable <pid> <f0 f1 f2 ...>, translate <pid> <logical>, tlb [stats|clear], page <fifo|lru|opt> <frames> <pages...>, pagecompare <frames> <pages...> |
| M5 | probe |
| M6 | bench |

For `malloc` the strategy is one of: first, best, worst.

## M0 - shell and process table

- `spawn <name> <arrival> <burst> <priority>` creates a process. The PID is
  given automatically (1, 2, 3, ...).
- `load <file>` reads a CSV workload with the header
  `pid,name,arrival,burst,priority`. Loading a file replaces the table.
- `ps` prints the table of all PCBs. `kill <pid>` terminates a process.
  `reset` clears the process table.
- A **lower priority number means a higher priority**.

Example workload (`workloads/sample.csv`):

    pid,name,arrival,burst,priority
    1,P1,0,5,2
    2,P2,1,3,1
    3,P3,2,8,4
    4,P4,3,6,3

## M1 - CPU scheduler

`sched <algo> [quantum] [--animate]` runs a **tick-driven** simulation: time is an integer
counter that goes up one tick at a time, and the scheduler decides at every
tick which process runs. There is no `sleep`, so a run is instant and
repeatable. If no process has arrived yet the CPU is shown as `IDLE`.

Tie-break rule: earlier arrival first, then lower PID. The default quantum for
`rr` is 4.

It prints the Gantt chart, one row per process and the averages. Add `--animate` to display the Gantt segments sequentially in the terminal. For example,
`sched srtf` on the sample workload gives:

    GANTT: [0-P1-1] [1-P2-4] [4-P1-8] [8-P4-14] [14-P3-22]
    PID CT TAT WT RT
    P1 8 8 3 0
    P2 4 3 0 0
    P3 22 20 12 12
    P4 14 11 5 5
    AVG_WT=5.00 AVG_TAT=10.50 AVG_RT=4.25 CPU_UTIL=100.00% THROUGHPUT=0.18 SWITCHES=4

What the columns mean:

| Name | Meaning |
|---|---|
| CT | completion time (the tick when the process finishes) |
| TAT | turnaround time = CT - arrival |
| WT | waiting time = TAT - burst |
| RT | response time = first time on the CPU - arrival |
| CPU_UTIL | percentage of ticks in which the CPU was not idle |
| THROUGHPUT | finished processes per tick |
| SWITCHES | how many times the CPU moved to a different process |

## M2 - synchronization lab

Real threads, locks and semaphores (`threading`):

- `sync bounded-buffer`: producers and consumers share a buffer of size 5.
  One mutex protects the buffer and two semaphores (`empty` and `full`) make
  producers wait when it is full and consumers wait when it is empty. The
  summary shows that everything produced was consumed.
- `sync race`: two threads increment a shared counter, first without a lock
  (updates are lost, so the total is too small) and then with a lock (the
  total is correct). The lost-update number changes from run to run.
- `sync philosophers 5`: dining philosophers. At most four of them may try to
  pick up forks at the same time, so a circular wait cannot happen and the run
  does not deadlock.

## M3 - Banker's algorithm

- `bankers <file>` reads the available resources, the allocation matrix and
  the max matrix, prints the Need matrix (need = max - allocation) and then
  `SAFE: <sequence>` or `UNSAFE`.
- `request <pid> <r1 r2 ...>` checks a request of one process and prints
  `GRANTED`, `DENIED (exceeds need)`, `DENIED (insufficient available)` or
  `DENIED (unsafe state)`. A granted request changes the state.

The input file (`workloads/bankers.txt`) has three parts: a line
`available ...`, then the word `allocation` followed by one row per process,
then the word `max` followed by one row per process.

## M4 - memory management and paging

- `mem init <KB>` creates a memory of the given size.
- `malloc <pid> <KB> <strategy>` allocates one contiguous block using first
  fit, best fit or worst fit. The PID must exist in the process table.
- `free <pid>` releases the block of that process.
- `mem` prints the memory map (blocks and holes), the total free memory
  (external fragmentation) and the largest hole.
- `pagesize <bytes>` sets the page size and `pagetable <pid> <f0 f1 ...>` maps
  page 0, 1, 2 ... of a process to the given frames.
- `translate <pid> <logical>` prints the page, offset, frame and physical address, plus `TLB=HIT` or `TLB=MISS`; an out-of-range page prints `INVALID: page beyond page table.`. Translation uses a 4-entry LRU TLB cache.
- `tlb` or `tlb stats` displays TLB capacity, hits, misses, hit ratio, effective access time and current entries. `tlb clear` clears its entries and counters.
- `page fifo <frames> <pages...>`, `page lru <frames> <pages...>` and `page opt <frames> <pages...>` simulate the corresponding page-replacement algorithm and print page faults, hits and frame history. `opt` selects the Optimal algorithm.
- `pagecompare <frames> <pages...>` runs FIFO, LRU and Optimal on the same reference string and reports the algorithm with the fewest page faults.

Example (page size 4096, page table 5 2 7 1):

    minios> spawn p1 0 5 1
    minios> pagesize 4096
    minios> pagetable 1 5 2 7 1
    minios> translate 1 9000
    PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480 TLB=MISS
    minios> translate 1 16400
    INVALID: page beyond page table.

(9000 = page 2 x 4096 + offset 808, page 2 is in frame 7, so the physical
address is 7 x 4096 + 808 = 29480.)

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

Each run overwrites `results/probe.csv` and `results/system.txt`. The written
answers are in `report_m5.txt` and `report_nayab.txt`.

## M6 - benchmark and analysis

Different workloads favour different scheduling algorithms, so M6 generates
many seeded workloads and compares all algorithms on them.

**`bench`** (also `python3 -m minios.bench`) builds 3 workloads of 50
processes each:

| Workload | Jobs | Arrivals spread over |
|---|---|---|
| cpu | all long (20 to 60 ticks) | 200 ticks |
| interactive | all short (1 to 5 ticks) | 80 ticks |
| mixed | 80% short, 20% long | 150 ticks |

The priority of each process is random (1 to 5). Every workload is made with
its own `random.Random(seed)`, so the same seed always gives the same
processes. `bench` always uses the seeds 1 to 10 and does not use `--seed`.
For each seed it runs fcfs, sjf, srtf and priority, and rr with the quantum
sweep 1, 2, 4, 8 and 16. That is 3 x 10 x 9 = 270 runs.

Output files:
- `results/bench.csv`, columns
  `workload,seed,algo,quantum,avg_wt,avg_tat,avg_rt,cpu_util,throughput,switches`
  (the quantum is empty for algorithms other than rr).
- `results/fairness.csv`, columns `workload,seed,algo,quantum,max_wt,jain`
  (longest waiting time of any process and Jain's fairness index).

**`python3 analysis.py`** reads the two CSV files and saves four plots in
`results/plots/`, each with a title, axis labels and units:
- `avg_wait.png`: average waiting time per algorithm and workload, with a 95%
  confidence interval over the 10 seeds (RR uses quantum 4).
- `avg_response.png`: the same for average response time.
- `max_wait.png`: the longest waiting time of any process.
- `rr_quantum.png`: RR quantum against waiting time and context switches.

It also prints a table of the mean waiting time.

Main results (mean waiting time in ticks over 10 seeds, RR quantum 4):

| Workload | fcfs | sjf | srtf | priority | rr |
|---|---|---|---|---|---|
| cpu | 867.6 | 712.0 | 708.4 | 880.0 | 1458.1 |
| interactive | 36.0 | 24.0 | 23.8 | 36.5 | 41.9 |
| mixed | 179.4 | 50.1 | 42.5 | 164.0 | 103.6 |

Recommended policy: SJF for cpu and interactive, SRTF for mixed. The price is
fairness: SJF and SRTF are the least fair (Jain's index 0.17 to 0.62) and they
need to know the burst length in advance. RR is fairer and answers faster but
makes many more context switches. The full explanation, all tables and the
limits of the study are in `report_khansa.txt`.

## Tests

`python -m pytest -q` runs the automated tests (110 passed in the latest test run shared by the project team):

| File | What it tests |
|---|---|
| tests/test_m0.py | shell, process table, load, error codes |
| tests/test_m1a.py | scheduler engine, FCFS and SJF |
| tests/test_m1b.py | SRTF, Round Robin and Priority |
| tests/test_m2.py | synchronization lab |
| tests/test_m3.py | Banker's algorithm |
| tests/test_m4.py | memory allocation, paging and TLB |
| tests/test_paging.py | FIFO, LRU and Optimal page replacement |
| tests/test_pagecompare.py | Page replacement comparison |
| tests/test_probe.py | probe experiment |
| tests/test_m6.py | workload generator, benchmark rows, CSV format, bench command |
| tests/test_analysis.py | confidence interval and summary table |
| tests/test_fairness.py | Jain's index and fairness rows |

## Error format

Every error prints `ERR <code>: <message>` and the shell returns to the prompt.
The shell does not crash on bad input.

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
| Member 3 (Khansa279) | M6 (bench.py, analysis.py, benchmark and fairness results, plots, tests for M6) |

## Known limitations

- `probe` needs Linux with `taskset` and `/proc`. If `pstree` is missing,
  `system.txt` says so.
- `probe` takes about 10 to 15 seconds, because all six children share one core.
- `malloc`, `pagetable` and `translate` need the PID to exist in the process
  table first (use `spawn` or `load`).
- `pagesize` clears all existing page tables.
- Memory is simulated in whole KB and there is no compaction, so external
  fragmentation can block a request even when enough total memory is free.
- `sync philosophers` only accepts 5 philosophers.
- Page replacement is a simulation over the supplied reference string; it does not model disk I/O or a full virtual-memory subsystem.
- M5 stretch, SCHED_BATCH: `run_probe(batch=True, tag='_batch')` runs the
  children with the SCHED_BATCH policy. Results are in
  `results/probe_batch.csv` and `results/system_batch.txt`.
- M5 stretch, 1 core versus all cores: `run_probe(pin=False, tag='_allcores')`
  runs the same children without `taskset`. It is not a shell command yet.
  Results are in `results/probe_allcores.csv` and `results/system_allcores.txt`.
- M6: the simulator has one CPU, no I/O and a context switch costs zero ticks
  (it is only counted). Priorities in the generated workloads are random.
- M6: `bench` and `analysis.py` write and read the `results/` folder of the
  current directory, so run them from the project folder. `bench` does not
  draw plots; run `analysis.py` after it.
- M6 stretch: the fairness numbers (longest wait and Jain's index) are done.
  A starvation demo with aging and a Little's formula check are not
  implemented.
