
import pytest

from minios import banker, shell
from minios.pcb import ProcessTable


SAMPLE = "workloads/bankers.txt"


def test_bankers_load_sample():
    system = banker.BankerSystem.load(SAMPLE)

    assert system.available == [3, 3, 2]
    assert system.n == 5
    assert system.m == 3


def test_need_matrix_calculation():
    system = banker.BankerSystem.load(SAMPLE)

    assert system.need == [
        [7, 4, 3],
        [1, 2, 2],
        [6, 0, 0],
        [0, 1, 1],
        [4, 3, 1],
    ]


def test_sample_is_safe():
    system = banker.BankerSystem.load(SAMPLE)

    safe, sequence = system.safety_check()

    assert safe is True
    assert sorted(sequence) == [1, 2, 3, 4, 5]


def test_request_granted():
    system = banker.BankerSystem.load(SAMPLE)

    result = system.request_resources(1, [1, 0, 2])

    assert result == "GRANTED"
    assert system.available == [2, 3, 0]


def test_request_exceeds_need():
    system = banker.BankerSystem.load(SAMPLE)

    result = system.request_resources(1, [8, 0, 0])

    assert result == "DENIED (exceeds need)"
    assert system.available == [3, 3, 2]


def test_request_insufficient_available():
    system = banker.BankerSystem.load(SAMPLE)

    result = system.request_resources(1, [4, 0, 0])

    assert result == "DENIED (insufficient available)"
    assert system.available == [3, 3, 2]


def test_request_unsafe_state_rolls_back():
    system = banker.BankerSystem.load(SAMPLE)

    old_available = system.available[:]
    old_allocation = [row[:] for row in system.allocation]
    old_need = [row[:] for row in system.need]

    result = system.request_resources(1, [3, 3, 0])

    assert result == "DENIED (unsafe state)"
    assert system.available == old_available
    assert system.allocation == old_allocation
    assert system.need == old_need


def test_invalid_pid():
    system = banker.BankerSystem.load(SAMPLE)

    with pytest.raises(Exception):
        system.request_resources(99, [0, 0, 0])


def test_wrong_request_dimensions():
    system = banker.BankerSystem.load(SAMPLE)

    with pytest.raises(Exception):
        system.request_resources(1, [1, 0])


def test_shell_bankers_command(capsys):
    state = {"seed": None, "table": ProcessTable(), "banker": None}

    shell.safe_execute("bankers workloads/bankers.txt", state)

    output = capsys.readouterr().out

    assert "NEED MATRIX" in output
    assert "SAFE:" in output
    assert state["banker"] is not None


def test_shell_request_command(capsys):
    state = {"seed": None, "table": ProcessTable(), "banker": None}

    shell.safe_execute("bankers workloads/bankers.txt", state)
    capsys.readouterr()

    shell.safe_execute("request 1 1 0 2", state)

    output = capsys.readouterr().out
    assert "GRANTED" in output


def test_shell_request_before_loading(capsys):
    state = {"seed": None, "table": ProcessTable(), "banker": None}

    shell.safe_execute("request 1 1 0 2", state)

    assert "ERR 7:" in capsys.readouterr().out
