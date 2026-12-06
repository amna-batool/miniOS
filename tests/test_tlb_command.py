from minios.shell import execute
from minios.memory import MemoryManager
from minios.pcb import ProcessTable


def make_state():
    memory = MemoryManager()
    memory.tlb.insert(1, 0, 5)
    memory.tlb.lookup(1, 0)

    return {
        "table": ProcessTable(),
        "memory": memory,
        "banker": None,
    }


def test_tlb_stats_command(capsys):
    state = make_state()
    execute("tlb stats", state)

    output = capsys.readouterr().out
    assert "TLB HITS: 1" in output


def test_tlb_clear_command(capsys):
    state = make_state()
    execute("tlb clear", state)

    assert state["memory"].tlb.hits == 0
    assert state["memory"].tlb.entries == {}
    assert "OK: TLB cleared" in capsys.readouterr().out


def test_tlb_invalid_argument(capsys):
    state = make_state()
    execute("tlb invalid", state)

    assert "ERR 2:" in capsys.readouterr().out
