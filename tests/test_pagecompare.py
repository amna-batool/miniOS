from minios.shell import execute
from minios.pcb import ProcessTable
from minios.memory import MemoryManager


def test_page_comparison(capsys):
    state = {
        "table": ProcessTable(),
        "memory": MemoryManager(),
        "banker": None,
    }

    execute("pagecompare 3 1 2 3 1 4 5", state)

    output = capsys.readouterr().out

    assert "FIFO:" in output
    assert "LRU:" in output
    assert "OPT:" in output
    assert "BEST ALGORITHM:" in output


def test_page_comparison_invalid_arguments(capsys):
    state = {
        "table": ProcessTable(),
        "memory": MemoryManager(),
        "banker": None,
    }

    execute("pagecompare", state)

    assert "ERR" in capsys.readouterr().out
