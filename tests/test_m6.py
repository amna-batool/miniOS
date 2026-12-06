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
