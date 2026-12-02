"""shell.py - the MiniOS command shell (REPL).

Phase 1: skeleton only (help, exit, error handling).
Later phases add ps, spawn, kill, load, reset, sched, sync, ...
"""
import random
PROMPT = "minios> "
# Error codes (the PDF only fixes the format "ERR <code>: <message>").
E_UNKNOWN_COMMAND = 1
E_INTERNAL = 99
def err(code, message):
    """Print an error in the exact required format."""
    print(f"ERR {code}: {message}")
def execute(line, state):
    """Run one command line. Return False if the shell should stop."""
    parts = line.split()
    if not parts:
        return True              # empty line: just show prompt again
    cmd = parts[0]
    if cmd == "exit":
        return False
    if cmd == "help":
        print("Commands: help, exit   (more coming in later phases)")
        return True
    err(E_UNKNOWN_COMMAND, f"unknown command '{cmd}'")
    return True


def safe_execute(line, state):
    """Run a command but never let an exception kill the shell (rule C6)."""
    try:
        return execute(line, state)
    except Exception as exc:     # last safety net
        err(E_INTERNAL, f"internal error: {exc}")
        return True


def run_script(path, state):
    """Run commands from a text file; blank lines and # comments are skipped."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError as exc:
        err(E_INTERNAL, f"cannot read script '{path}': {exc.strerror}")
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
    state = {"seed": seed}
    if seed is not None:
        random.seed(seed)
    if script is not None:
        run_script(script, state)
    else:
        run_interactive(state)
