"""tests/test_m0.py - automated tests for M0 (PCB, process table, shell)."""
import os

import pytest

from minios import shell
from minios.pcb import (ProcessTable, MiniOSError, parse_int,
                        E_BAD_NUMBER, E_NO_SUCH_PID, E_FILE,
                        E_DUPLICATE_PID, E_BAD_STATE)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "workloads", "sample.csv")


def new_state():
    return {"seed": None, "table": ProcessTable()}


def test_spawn_creates_new_process():
    p = ProcessTable().spawn("A", 2, 5, 1)
    assert (p.pid, p.name, p.state) == (1, "A", "NEW")
    assert p.remaining == 5 and p.first_run is None and p.finish is None


def test_pids_increase():
    t = ProcessTable()
    assert t.spawn("A", 0, 1, 0).pid == 1
    assert t.spawn("B", 0, 1, 0).pid == 2


def test_kill_marks_terminated():
    t = ProcessTable()
    t.spawn("A", 0, 1, 0)
    t.kill(1)
    assert t.get(1).state == "TERMINATED"


def test_kill_twice_fails():
    t = ProcessTable()
    t.spawn("A", 0, 1, 0)
    t.kill(1)
    with pytest.raises(MiniOSError) as info:
        t.kill(1)
    assert info.value.code == E_BAD_STATE


def test_kill_unknown_pid():
    with pytest.raises(MiniOSError) as info:
        ProcessTable().kill(42)
    assert info.value.code == E_NO_SUCH_PID


def test_reset_clears_and_restarts_pids():
    t = ProcessTable()
    t.spawn("A", 0, 1, 0)
    t.clear()
    assert t.all() == []
    assert t.spawn("B", 0, 1, 0).pid == 1


def test_load_sample_workload():
    t = ProcessTable()
    assert t.load(SAMPLE) == 4
    assert [p.name for p in t.all()] == ["P1", "P2", "P3", "P4"]
    assert t.get(3).burst == 8 and t.get(3).priority == 4


def test_spawn_after_load_continues_pids():
    t = ProcessTable()
    t.load(SAMPLE)
    assert t.spawn("P5", 4, 2, 1).pid == 5


def test_load_missing_file():
    with pytest.raises(MiniOSError) as info:
        ProcessTable().load("/no/such/file.csv")
    assert info.value.code == E_FILE


def test_load_bad_header(tmp_path):
    f = tmp_path / "bad.csv"
    f.write_text("id,name\n1,P1\n")
    with pytest.raises(MiniOSError) as info:
        ProcessTable().load(str(f))
    assert info.value.code == E_FILE


def test_load_duplicate_pid(tmp_path):
    f = tmp_path / "dup.csv"
    f.write_text("pid,name,arrival,burst,priority\n1,A,0,1,0\n1,B,0,1,0\n")
    with pytest.raises(MiniOSError) as info:
        ProcessTable().load(str(f))
    assert info.value.code == E_DUPLICATE_PID


def test_failed_load_keeps_old_table(tmp_path):
    t = ProcessTable()
    t.spawn("keep", 0, 1, 0)
    f = tmp_path / "bad.csv"
    f.write_text("pid,name,arrival,burst,priority\n1,A,x,1,0\n")
    with pytest.raises(MiniOSError):
        t.load(str(f))
    assert [p.name for p in t.all()] == ["keep"]


def test_parse_int_rejects_text_and_negative():
    with pytest.raises(MiniOSError) as info:
        parse_int("abc", "arrival")
    assert info.value.code == E_BAD_NUMBER
    with pytest.raises(MiniOSError):
        parse_int("-3", "arrival")


def test_shell_unknown_command(capsys):
    assert shell.execute("foo", new_state()) is True
    assert capsys.readouterr().out.startswith("ERR 1:")


def test_shell_spawn_wrong_args(capsys):
    shell.execute("spawn onlyname", new_state())
    assert capsys.readouterr().out.startswith("ERR 2:")
