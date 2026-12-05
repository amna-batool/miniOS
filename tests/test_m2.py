
import threading

import pytest

from minios import sync_lab
from minios import shell
from minios.pcb import ProcessTable


def test_bounded_buffer_results():
    result = sync_lab.run_bounded_buffer()

    assert result["capacity"] == 5
    assert result["produced"] == 10
    assert result["consumed"] == 10
    assert result["remaining"] == 0


def test_bounded_buffer_all_threads_finish():
    result = sync_lab.run_bounded_buffer()
    assert result["produced"] == result["consumed"]


def test_race_counter_locked_result():
    result = sync_lab.run_race()

    assert result["expected"] == 2_000_000
    assert result["locked"] == 2_000_000


def test_race_demonstrates_lost_update():
    result = sync_lab.run_race()

    assert result["unlocked"] < result["expected"]
    assert result["lost_updates"] > 0


def test_philosophers_all_eat():
    result = sync_lab.run_philosophers()

    assert result["philosophers"] == 5
    assert result["forks"] == 5
    assert result["eaten"] == 5


def test_shell_sync_bounded_buffer(capsys):
    state = {"seed": None, "table": ProcessTable()}

    assert shell.safe_execute("sync bounded-buffer", state)

    output = capsys.readouterr().out
    assert "Bounded Buffer Summary" in output


def test_shell_sync_race(capsys):
    state = {"seed": None, "table": ProcessTable()}

    assert shell.safe_execute("sync race", state)

    output = capsys.readouterr().out
    assert "Race Condition" in output


def test_shell_sync_philosophers(capsys):
    state = {"seed": None, "table": ProcessTable()}

    assert shell.safe_execute("sync philosophers 5", state)

    output = capsys.readouterr().out
    assert "Dining Philosophers Summary" in output


def test_shell_rejects_invalid_philosopher_count(capsys):
    state = {"seed": None, "table": ProcessTable()}

    assert shell.safe_execute("sync philosophers 4", state)

    output = capsys.readouterr().out
    assert "ERR 2:" in output


def test_shell_rejects_invalid_sync_command(capsys):
    state = {"seed": None, "table": ProcessTable()}

    assert shell.safe_execute("sync unknown", state)

    output = capsys.readouterr().out
    assert "ERR 2:" in output
