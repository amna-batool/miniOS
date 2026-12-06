"""M5: Ubuntu validation experiment (real Linux scheduler vs our model)."""

import csv
import os
import shutil
import subprocess
import sys
import time

from minios.pcb import MiniOSError, E_BAD_STATE

NICE_VALUES = (0, 5, 10)
CPU_ITERATIONS = 8_000_000
IO_ROUNDS = 100
IO_SLEEP = 0.01

CPU_CODE = (
    "x = 0\n"
    f"for i in range({CPU_ITERATIONS}):\n"
    "    x += i * i\n"
)
IO_CODE = (
    "import time\n"
    f"for _ in range({IO_ROUNDS}):\n"
    "    sum(range(1000))\n"
    f"    time.sleep({IO_SLEEP})\n"
)


def _launch(group, code, nice, pin=True, batch=False):
    """Start one child pinned to core 0 with the given nice value."""
    def set_nice():
        os.nice(nice)
        if batch:
            os.sched_setscheduler(0, os.SCHED_BATCH, os.sched_param(0))

    cmd = [sys.executable, "-c", code]
    if pin:
        cmd = ["taskset", "-c", "0"] + cmd
    proc = subprocess.Popen(cmd, preexec_fn=set_nice)
    return {"group": group, "nice": nice, "proc": proc, "pid": proc.pid}


def _read_switches(pid):
    """Read context-switch counters from /proc/<pid>/status."""
    result = {}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            if line.startswith("voluntary_ctxt_switches:"):
                result["voluntary"] = int(line.split()[1])
            elif line.startswith("nonvoluntary_ctxt_switches:"):
                result["nonvoluntary"] = int(line.split()[1])
    return result


def _read_cpu_times(pid):
    """Read user and system CPU seconds from /proc/<pid>/stat."""
    with open(f"/proc/{pid}/stat") as f:
        data = f.read()
    # The command name sits in (...) and may contain spaces, so split after ')'.
    fields = data.rsplit(")", 1)[1].split()
    ticks = os.sysconf("SC_CLK_TCK")
    return int(fields[11]) / ticks, int(fields[12]) / ticks


def _has_exited(pid):
    """True once the child ended; WNOWAIT keeps /proc readable."""
    try:
        state = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return True
    return state is not None


def _save_system_info(path):
    """Lectures 3 and 4: save uname, ps and pstree output for the experiment.
    ps shows the process state (STAT), nice value (NI) and priority (PRI);
    pstree shows the parent-child process tree."""
    commands = [
        ["uname", "-r"],
        ["ps", "-eo", "pid,ni,pri,stat,comm"],
        ["pstree", "-p"],
    ]
    with open(path, "w") as f:
        for cmd in commands:
            f.write("$ " + " ".join(cmd) + "\n")
            try:
                out = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=10
                ).stdout
            except FileNotFoundError:
                out = f"(command not found: {cmd[0]})\n"
            f.write(out + "\n")


def run_probe(outdir="results", pin=True, tag="", batch=False):
    """Lectures 3, 4 and 7: compare real Linux scheduling (nice, context
    switches, CPU-bound vs I/O-bound) with our simulated scheduler."""
    if pin and shutil.which("taskset") is None:
        raise MiniOSError(E_BAD_STATE, "taskset not found (install util-linux)")

    os.makedirs(outdir, exist_ok=True)
    start = time.perf_counter()

    children = []
    for nice in NICE_VALUES:
        children.append(_launch("cpu", CPU_CODE, nice, pin, batch))
    for nice in NICE_VALUES:
        children.append(_launch("io", IO_CODE, nice, pin, batch))

    time.sleep(0.3)  # let all children start, then snapshot the system
    _save_system_info(os.path.join(outdir, f"system{tag}.txt"))

    pending = list(children)
    while pending:
        for child in list(pending):
            if _has_exited(child["pid"]):
                child["wall"] = time.perf_counter() - start
                child.update(_read_switches(child["pid"]))
                child["utime"], child["stime"] = _read_cpu_times(child["pid"])
                child["proc"].wait()  # reap the child now
                pending.remove(child)
        time.sleep(0.005)

    _write_results(children, outdir, tag)


def _write_results(children, outdir, tag=""):
    """Lecture 7: write results/probe.csv and print the summary table.
    The columns (wall time, CPU time, voluntary and non-voluntary switches)
    are the scheduling metrics we compare with our simulator."""
    header = ["group", "nice", "pid", "wall_s", "utime_s", "stime_s",
              "voluntary", "nonvoluntary"]
    rows = [
        [c["group"], c["nice"], c["pid"], round(c["wall"], 3),
         c["utime"], c["stime"], c["voluntary"], c["nonvoluntary"]]
        for c in children
    ]
    with open(os.path.join(outdir, f"probe{tag}.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    print("GROUP NICE   PID  WALL(s) UTIME STIME  VOL  NONVOL")
    for r in rows:
        print(f"{r[0]:<5} {r[1]:>4} {r[2]:>6} {r[3]:>8} {r[4]:>5} "
              f"{r[5]:>5} {r[6]:>5} {r[7]:>7}")
    print(f"OK: wrote {outdir}/probe{tag}.csv and {outdir}/system{tag}.txt")


if __name__ == "__main__":
    run_probe()
