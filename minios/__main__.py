"""__main__.py - entry point: python3 -m minios [probe] [--script FILE] [--seed N]"""
import argparse

from minios import shell
from minios.pcb import MiniOSError


def main():
    parser = argparse.ArgumentParser(
        prog="python3 -m minios",
        description="MiniOS - Operating System Simulator")
    parser.add_argument("command", nargs="?", choices=["probe"],
                        help="probe: run the Linux validation experiment")
    parser.add_argument("--script", metavar="FILE",
                        help="run commands from FILE instead of typing them")
    parser.add_argument("--seed", type=int, default=None,
                        help="random seed for reproducible runs")
    args = parser.parse_args()
    if args.command == "probe":
        from minios import probe
        try:
            probe.run_probe()
        except MiniOSError as exc:
            print(f"ERR {exc.code}: {exc.message}")
        return
    shell.run_shell(script=args.script, seed=args.seed)


if __name__ == "__main__":
    main()
