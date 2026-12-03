"""tests/test_m1a.py - tests for the scheduler engine, FCFS and SJF."""
import os

import pytest

from minios.pcb import ProcessTable, MiniOSError
from minios import scheduler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "workloads", "sample.csv")


def sample_table():
    t = ProcessTable()
    t.load(SAMPLE)
    return t


def test_fcfs_sample_averages():
    r = scheduler.simulate(sample_table().all(), "fcfs")
    assert r["avg_wt"] == 5.75 and r["avg_tat"] == 11.25
    assert r["avg_rt"] == 5.75 and r["switches"] == 3


def test_fcfs_sample_gantt():
    r = scheduler.simulate(sample_table().all(), "fcfs")
    line = scheduler.format_result(r)[0]
    assert line == "GANTT: [0-P1-5] [5-P2-8] [8-P3-16] [16-P4-22]"


def test_sjf_sample_averages():
    r = scheduler.simulate(sample_table().all(), "sjf")
    assert r["avg_wt"] == 5.25 and r["avg_tat"] == 10.75
    assert r["avg_rt"] == 5.25 and r["switches"] == 3


def test_idle_gap_in_gantt():
    t = ProcessTable()
    t.spawn("A", 0, 2, 1)
    t.spawn("B", 5, 2, 1)
    r = scheduler.simulate(t.all(), "fcfs")
    assert scheduler.format_result(r)[0] == \
        "GANTT: [0-A-2] [2-IDLE-5] [5-B-7]"
    assert r["cpu_util"] == pytest.approx(4 / 7 * 100)


def test_tie_break_lower_pid_first():
    t = ProcessTable()
    t.spawn("A", 0, 3, 1)
    t.spawn("B", 0, 3, 1)
    r = scheduler.simulate(t.all(), "sjf")
    assert [s[1] for s in r["gantt"]] == ["A", "B"]


def test_killed_process_is_skipped():
    t = sample_table()
    t.kill(1)
    r = scheduler.simulate(t.all(), "fcfs")
    assert [row["name"] for row in r["rows"]] == ["P2", "P3", "P4"]


def test_unknown_algorithm_and_empty_table():
    with pytest.raises(MiniOSError):
        scheduler.simulate(sample_table().all(), "magic")
    with pytest.raises(MiniOSError):
        scheduler.simulate(ProcessTable().all(), "fcfs")


def test_sched_does_not_change_table():
    t = sample_table()
    scheduler.simulate(t.all(), "fcfs")
    assert all(p.remaining == p.burst and p.state == "NEW" for p in t.all())
