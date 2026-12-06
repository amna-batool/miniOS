"""shell.py - the MiniOS command shell (REPL).

M0 commands: help, load, ps, spawn, kill, reset, exit.
Later phases add sched, sync, bankers, request, mem, probe, bench.
"""
import random
import re
import sys
import time

from minios.pcb import (
    MiniOSError, ProcessTable, parse_int,
    E_UNKNOWN_COMMAND, E_USAGE, E_FILE, E_INTERNAL,
    E_BAD_STATE
)

from minios import scheduler
from minios import sync_lab
from minios import banker
from minios import probe
from minios import bench
from minios import paging
from minios.memory import MemoryManager

PROMPT = "minios> "

HELP_TEXT = """Commands:
  help                                        show this help
  load <file>                                 load processes from a CSV file
  ps                                          show the process table
  spawn <name> <arrival> <burst> <priority>   create a process
  kill <pid>                                  terminate a process
  sched <algo> [quantum] [--animate]          run scheduling with optional animation
  sync bounded-buffer | race | philosophers 5
  bankers <file>
  request <pid> <r1 r2 ...>
  mem init <KB> | mem
  malloc <pid> <KB> <first|best|worst>
  free <pid>
  pagesize <bytes>
  pagetable <pid> <f0 f1 f2 ...>
  translate <pid> <logical>\n  tlb [stats|clear]
  tlb                                        show TLB statistics
  page <fifo|lru|opt> <frames> <pages...>
  probe                                       run the Linux validation experiment
  bench                                       run the scheduler benchmark (results/bench.csv)
  reset                                       remove all processes
  exit                                        leave MiniOS"""


def err(code, message):
    """Print an error in the exact required format."""
    print(f"ERR {code}: {message}")


def usage_error(usage):
    """Raise ERR 2 with a usage message."""
    raise MiniOSError(E_USAGE, f"usage: {usage}")


def show(value):
    """Print None as '-' (value not known yet)."""
    return "-" if value is None else str(value)


# ---------------- command handlers (M0) ----------------

def cmd_help(args, state):
    if args:
        usage_error("help")
    print(HELP_TEXT)


def cmd_exit(args, state):
    # Only reached when exit has extra arguments (plain 'exit' is handled
    # in execute()).
    usage_error("exit")


def cmd_ps(args, state):
    """Print every PCB as a table."""
    if args:
        usage_error("ps")
    procs = state["table"].all()
    name_w = max([4] + [len(p.name) for p in procs])
    row = "{:<5} {:<%d} {:<11} {:>7} {:>5} {:>9} {:>8} {:>9} {:>6}" % name_w
    print(row.format("PID", "NAME", "STATE", "ARRIVAL", "BURST",
                     "REMAINING", "PRIORITY", "FIRST_RUN", "FINISH"))
    for p in procs:
        print(row.format(p.pid, p.name, p.state, p.arrival, p.burst,
                         p.remaining, p.priority, show(p.first_run),
                         show(p.finish)))
    if not procs:
        print("(no processes)")


def cmd_spawn(args, state):
    """Create a new process (it starts in the NEW state)."""
    if len(args) != 4:
        usage_error("spawn <name> <arrival> <burst> <priority>")
    arrival = parse_int(args[1], "arrival", 0)
    burst = parse_int(args[2], "burst", 1)
    priority = parse_int(args[3], "priority", 0)
    pcb = state["table"].spawn(args[0], arrival, burst, priority)
    print(f"OK: spawned PID {pcb.pid} ({pcb.name})")


def cmd_kill(args, state):
    if len(args) != 1:
        usage_error("kill <pid>")
    pid = parse_int(args[0], "pid", 1)
    pcb = state["table"].kill(pid)
    print(f"OK: killed PID {pcb.pid} ({pcb.name})")


def cmd_reset(args, state):
    if args:
        usage_error("reset")
    state["table"].clear()
    print("OK: process table cleared")


def cmd_load(args, state):
    if len(args) != 1:
        usage_error("load <file>")
    count = state["table"].load(args[0])
    print(f"OK: loaded {count} processes from {args[0]}")


def cmd_sched(args, state):
    """Run scheduling algorithms with optional live Gantt animation."""
    animate = "--animate" in args
    clean_args = [x for x in args if x != "--animate"]

    if not clean_args or len(clean_args) > 2:
        usage_error("sched <algo> [quantum] [--animate]")

    quantum = (
        parse_int(clean_args[1], "quantum", 1)
        if len(clean_args) == 2 else None
    )

    result = scheduler.simulate(
        state["table"].all(), clean_args[0], quantum
    )
    lines = scheduler.format_result(result)

    if animate:
        gantt = next(
            (line for line in lines if line.startswith("GANTT:")),
            None
        )

        if gantt:
            segments = re.findall(r"\\[(\\d+)-(.+?)-(\\d+)\\]", gantt)

            print("\\nLIVE GANTT ANIMATION")
            print("=" * 45)

            for begin, name, finish in segments:
                duration = int(finish) - int(begin)
                bar = "█" * max(1, min(duration, 20))

                sys.stdout.write(
                    f"\\r[{begin}] {bar} {name} [{finish}]"
                )
                sys.stdout.flush()
                time.sleep(0.4)
                print()

            print("=" * 45)
            print("ANIMATION COMPLETE\\n")

    for line in lines:
        print(line)


def cmd_sync(args, state):
    """Run an M2 synchronization demonstration."""

    if not args:
        usage_error("sync <bounded-buffer|race|philosophers 5>")

    problem = args[0]

    if problem == "bounded-buffer" and len(args) == 1:
        sync_lab.run_bounded_buffer()

    elif problem == "race" and len(args) == 1:
        sync_lab.run_race()

    elif problem == "philosophers" and len(args) == 2:
        count = parse_int(args[1], "philosopher count", 1)

        if count != 5:
            usage_error("sync philosophers 5")

        sync_lab.run_philosophers()

    else:
        usage_error("sync <bounded-buffer|race|philosophers 5>")


def cmd_bankers(args, state):
    """Load resource data and run Banker's safety algorithm."""
    if len(args) != 1:
        usage_error("bankers <file>")

    system = banker.BankerSystem.load(args[0])
    state["banker"] = system

    print("AVAILABLE:", *system.available)
    system.print_need()
    system.print_safety()


def cmd_request(args, state):
    """Request resources using Banker's resource-request algorithm."""
    if len(args) < 2:
        usage_error("request <pid> <r1 r2 ...>")

    if state.get("banker") is None:
        raise MiniOSError(E_BAD_STATE, "run bankers <file> first")

    pid = parse_int(args[0], "pid", 1)
    request = [
        parse_int(value, "resource request", 0)
        for value in args[1:]
    ]

    result = state["banker"].request_resources(pid, request)
    print(result)

    if result == "GRANTED":
        state["banker"].print_need()


def cmd_mem(args, state):
    if args == ["init"]:
        usage_error("mem init <KB>")
    elif args and args[0] == "init":
        if len(args) != 2:
            usage_error("mem init <KB>")
        state["memory"].init(parse_int(args[1], "memory size", 1))
    elif not args:
        state["memory"].show_memory()
    else:
        usage_error("mem init <KB> | mem")


def cmd_malloc(args, state):
    if len(args) != 3:
        usage_error("malloc <pid> <KB> <first|best|worst>")
    pid = parse_int(args[0], "pid", 1)
    size = parse_int(args[1], "size", 1)
    state["table"].get(pid)
    state["memory"].malloc(pid, size, args[2])


def cmd_free(args, state):
    if len(args) != 1:
        usage_error("free <pid>")
    state["memory"].free(parse_int(args[0], "pid", 1))


def cmd_pagesize(args, state):
    if len(args) != 1:
        usage_error("pagesize <bytes>")
    state["memory"].set_page_size(parse_int(args[0], "page size", 1))


def cmd_pagetable(args, state):
    if len(args) < 2:
        usage_error("pagetable <pid> <frames>")
    pid = parse_int(args[0], "pid", 1)
    state["table"].get(pid)
    frames = [parse_int(x, "frame", 0) for x in args[1:]]
    state["memory"].set_page_table(pid, frames)


def cmd_translate(args, state):
    if len(args) != 2:
        usage_error("translate <pid> <logical>")
    pid = parse_int(args[0], "pid", 1)
    logical = parse_int(args[1], "logical address", 0)
    state["table"].get(pid)
    state["memory"].translate(pid, logical)


def cmd_page(args, state):
    if len(args) < 3:
        usage_error("page <fifo|lru|opt> <frames> <pages...>")

    algorithms = {
        "fifo": paging.fifo,
        "lru": paging.lru,
        "opt": paging.optimal,
    }

    algorithm = algorithms.get(args[0].lower())
    if algorithm is None:
        usage_error("page <fifo|lru|opt> <frames> <pages...>")

    capacity = parse_int(args[1], "frames", 1)
    references = [
        parse_int(x, "page number", 0) for x in args[2:]
    ]

    result = algorithm(references, capacity)

    print("ALGORITHM:", result["algorithm"])
    print("PAGE FAULTS:", result["faults"])
    print("PAGE HITS:", result["hits"])

    for i, frames in enumerate(result["history"]):
        print(f"STEP {i+1}: {frames}")


def cmd_tlb(args, state):
    """Display or clear Translation Lookaside Buffer."""
    tlb = state["memory"].tlb

    if not args or args == ["stats"]:
        tlb.show_stats()
    elif args == ["clear"]:
        tlb.clear()
        print("OK: TLB cleared")
    else:
        usage_error("tlb [stats|clear]")


def cmd_pagecompare(args, state):
    """Compare FIFO, LRU and OPT page replacement algorithms."""
    if len(args) < 3:
        usage_error("pagecompare <frames> <pages...>")

    capacity = parse_int(args[0], "frames", 1)
    pages = [parse_int(x, "page", 0) for x in args[1:]]

    results = [
        paging.fifo(pages, capacity),
        paging.lru(pages, capacity),
        paging.optimal(pages, capacity),
    ]

    print("PAGE REPLACEMENT COMPARISON")
    print("-" * 45)

    for result in results:
        print(
            f'{result["algorithm"]}: '
            f'FAULTS={result["faults"]} '
            f'HITS={result["hits"]}'
        )

    best = min(results, key=lambda result: result["faults"])
    print(f'BEST ALGORITHM: {best["algorithm"]}')


def cmd_probe(args, state):
    """M5: run the real-Linux experiment (nice, context switches)."""
    if args:
        usage_error("probe")
    probe.run_probe()

def cmd_bench(args, state):
    """M6: run all algorithms on 3 seeded workloads, write bench.csv."""
    if args:
        usage_error("bench")
    try:
        bench.main()
    except OSError as exc:
        raise MiniOSError(E_FILE, "cannot write bench.csv: %s" % exc.strerror)

COMMANDS = {
    "help": cmd_help,
    "exit": cmd_exit,
    "ps": cmd_ps,
    "spawn": cmd_spawn,
    "kill": cmd_kill,
    "reset": cmd_reset,
    "load": cmd_load,
    "sched": cmd_sched,
    "sync": cmd_sync,
    "bankers": cmd_bankers,
    "request": cmd_request,
    "mem": cmd_mem,
    "malloc": cmd_malloc,
    "free": cmd_free,
    "pagesize": cmd_pagesize,
    "pagetable": cmd_pagetable,
    "translate": cmd_translate,
    "tlb": cmd_tlb,
    "page": cmd_page,
    "pagecompare": cmd_pagecompare,
    "probe": cmd_probe,
    "bench": cmd_bench,
}


# ---------------- the shell loop ----------------

def execute(line, state):
    """Run one command line. Return False if the shell should stop."""
    parts = line.split()
    if not parts:
        return True              # empty line: just show the prompt again
    cmd, args = parts[0], parts[1:]
    if cmd == "exit" and not args:
        return False
    handler = COMMANDS.get(cmd)
    if handler is None:
        err(E_UNKNOWN_COMMAND, f"unknown command '{cmd}'")
        return True
    try:
        handler(args, state)
    except MiniOSError as exc:   # expected errors: bad input, missing pid ...
        err(exc.code, exc.message)
    return True


def safe_execute(line, state):
    """Run a command but never let an exception kill the shell (rule C6)."""
    try:
        return execute(line, state)
    except Exception as exc:     # last safety net for unexpected bugs
        err(E_INTERNAL, f"internal error: {exc}")
        return True


def run_script(path, state):
    """Run commands from a text file; blank lines and # comments are skipped."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as exc:
        err(E_FILE, f"cannot read script '{path}': {exc.strerror}")
        return
    for line in lines:
        if not line.strip() or line.strip().startswith("#"):
            continue
        print(PROMPT + line)     # echo so the output reads like a session
        if not safe_execute(line, state):
            break


def run_interactive(state):
    """Classic REPL: read a line, run it, repeat until exit or Ctrl-D."""
    while True:
        try:
            line = input(PROMPT)
        except EOFError:         # Ctrl-D
            print()
            break
        except KeyboardInterrupt:  # Ctrl-C should not crash us
            print()
            continue
        if not safe_execute(line, state):
            break


def run_shell(script=None, seed=None):
    """Create the shell state and start script or interactive mode."""
    state = {
        "seed": seed,
        "table": ProcessTable(),
        "banker": None,
        "memory": MemoryManager(),
    }
    if seed is not None:
        random.seed(seed)
    if script is not None:
        run_script(script, state)
    else:
        run_interactive(state)
