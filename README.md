# MiniOS - Operating System Simulator (CS 225)

## How to run
    python3 -m minios                  # interactive shell
    python3 -m minios --script f.txt   # run commands from a file
    python3 -m minios --seed 42        # reproducible randomness

## Command list (planned)
| Module | Commands |
|---|---|
| M0 | help, load <file>, ps, spawn <name> <arrival> <burst> <priority>, kill <pid>, reset, exit |
| M1 | sched <fcfs|sjf|srtf|rr|priority> [quantum] |
| M2 | sync bounded-buffer / race / philosophers 5 |
| M3 | bankers <file>, request <pid> <r1 r2 ...> |
| M4 | mem init <KB>, malloc <pid> <KB> <first|best|worst>, free <pid>, mem, pagesize <bytes>, pagetable <pid> <frames...>, translate <pid> <logical> |
| M5 | probe |
| M6 | bench (then run analysis.py) |

## Error format
Every error prints: `ERR <code>: <message>`

## Task split
| Member | Modules |
|---|---|
| Member 1 (name) | M0, M1 |
| Member 2 (name) | M2, M3 |
| Member 3 (name, optional) | M4, M5, M6 |

## Known limitations
(to be filled in as we go)
