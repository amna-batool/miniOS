"""tests/test_m1b.py - tests for SRTF, Round Robin and Priority."""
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


def gantt_line(result):
    return scheduler.format_result(result)[0]


def test_srtf_sample_averages():
    r = scheduler.simulate(sample_table().all(), "srtf")
    assert r["avg_wt"] == 5.00 and r["avg_tat"] == 10.50
    assert r["avg_rt"] == 4.25 and r["switches"] == 4


def test_srtf_sample_gantt():
    r = scheduler.simulate(sample_table().all(), "srtf")
    assert gantt_line(r) == \
        "GANTT: [0-P1-1] [1-P2-4] [4-P1-8] [8-P4-14] [14-P3-22]"


def test_rr_sample_averages():
    r = scheduler.simulate(sample_table().all(), "rr", 4)
    assert r["avg_wt"] == 9.25 and r["avg_tat"] == 14.75
    assert r["avg_rt"] == 4.00 and r["switches"] == 6


def test_rr_sample_gantt():
    r = scheduler.simulate(sample_table().all(), "rr", 4)
    assert gantt_line(r) == ("GANTT: [0-P1-4] [4-P2-7] [7-P3-11] [11-P4-15] "
                             "[15-P1-16] [16-P3-20] [20-P4-22]")


def test_rr_arrival_at_quantum_end_goes_first():
    t = ProcessTable()
    t.spawn("A", 0, 4, 1)
    t.spawn("B", 2, 1, 1)       # arrives exactly when A's quantum ends
    r = scheduler.simulate(t.all(), "rr", 2)
    assert gantt_line(r) == "GANTT: [0-A-2] [2-B-3] [3-A-5]"


def test_priority_picks_lower_number():
    t = ProcessTable()
    t.spawn("A", 0, 5, 3)
    t.spawn("B", 1, 2, 2)
    t.spawn("C", 1, 2, 1)       # higher priority than B
    r = scheduler.simulate(t.all(), "priority")
    assert [s[1] for s in r["gantt"]] == ["A", "C", "B"]


def test_priority_sample():
    r = scheduler.simulate(sample_table().all(), "priority")
    assert gantt_line(r) == "GANTT: [0-P1-5] [5-P2-8] [8-P4-14] [14-P3-22]"
    assert r["avg_wt"] == 5.25 and r["switches"] == 3


def test_srtf_idle_gap():
    t = ProcessTable()
    t.spawn("A", 0, 2, 1)
    t.spawn("B", 5, 2, 1)
    r = scheduler.simulate(t.all(), "srtf")
    assert gantt_line(r) == "GANTT: [0-A-2] [2-IDLE-5] [5-B-7]"


def test_rr_default_quantum_is_4():
    r = scheduler.simulate(sample_table().all(), "rr")
    assert r["avg_wt"] == 9.25


def test_rr_large_quantum_behaves_like_fcfs():
    r = scheduler.simulate(sample_table().all(), "rr", 100)
    assert r["avg_wt"] == 5.75 and r["switches"] == 3


def test_rr_bad_quantum():
    with pytest.raises(MiniOSError):
        scheduler.simulate(sample_table().all(), "rr", 0)


def test_all_algorithms_give_sane_numbers():
    for algo in scheduler.ALGOS:
        r = scheduler.simulate(sample_table().all(), algo)
        assert r["cpu_util"] == 100.0
        for row in r["rows"]:
            assert row["wt"] >= 0 and 0 <= row["rt"] <= row["wt"]
