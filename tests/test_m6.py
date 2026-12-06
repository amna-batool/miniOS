"""Tests for M6: workload generator, benchmark rows and CSV file."""
import csv

import pytest

from minios.bench import (COLUMNS, make_workload, run_benchmark, run_one,
                          write_csv)
from minios.pcb import MiniOSError, PCB
from minios.scheduler import simulate


def table(procs):
    """Return the numbers of a workload as a list of tuples."""
    return [(p.arrival, p.burst, p.priority) for p in procs]


def test_same_seed_gives_same_workload():
    assert table(make_workload("mixed", 3)) == table(make_workload("mixed", 3))


def test_different_seed_gives_different_workload():
    assert table(make_workload("cpu", 1)) != table(make_workload("cpu", 2))


def test_workload_has_50_processes():
    for kind in ("cpu", "interactive", "mixed"):
        assert len(make_workload(kind, 1)) == 50


def test_mixed_has_20_percent_long_jobs():
    longs = [p for p in make_workload("mixed", 1) if p.burst >= 20]
    assert len(longs) == 10


def test_unknown_workload_raises_error():
    with pytest.raises(MiniOSError):
        make_workload("nothing", 1)


def test_benchmark_has_270_rows():
    assert len(run_benchmark()) == 270


def test_csv_header_and_rows(tmp_path):
    path = tmp_path / "bench.csv"
    write_csv(run_benchmark(seeds=(1,)), str(path))
    with open(path) as f:
        rows = list(csv.reader(f))
    assert rows[0] == COLUMNS
    assert len(rows) == 1 + 27


def test_run_one_row_has_all_columns():
    row = run_one("interactive", 1, "fcfs")
    assert list(row.keys()) == COLUMNS
    assert row["quantum"] == ""


def test_hand_computed_fcfs_on_sample():
    sample = [PCB(1, "P1", 0, 5, 2), PCB(2, "P2", 1, 3, 1),
              PCB(3, "P3", 2, 8, 4), PCB(4, "P4", 3, 6, 3)]
    assert simulate(sample, "fcfs")["avg_wt"] == 5.75
    assert simulate(sample, "sjf")["avg_wt"] == 5.25


def test_shell_bench_rejects_arguments(capsys):
    from minios import shell
    shell.execute("bench now", {})
    assert capsys.readouterr().out.startswith("ERR 2:")


def test_shell_bench_is_a_known_command():
    from minios import shell
    assert "bench" in shell.COMMANDS
