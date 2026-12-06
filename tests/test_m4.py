import pytest

from minios.memory import MemoryManager
from minios.pcb import MiniOSError


def fragmented():
    """Memory with three holes: (100,300), (500,200), (800,400)."""
    m = MemoryManager()
    m.init(1200)
    for pid, size in [(1, 100), (2, 300), (3, 100), (4, 200), (5, 100)]:
        m.malloc(pid, size, "first")
    m.free(2)
    m.free(4)
    return m


def test_first_fit_allocates_at_start(capsys):
    m = MemoryManager()
    m.init(1024)
    m.malloc(1, 200, "first")

    assert m.allocations[1] == (0, 200)
    assert "START=0 KB SIZE=200 KB (FIRST FIT)" in capsys.readouterr().out


def test_first_fit_picks_first_hole():
    m = fragmented()
    m.malloc(6, 150, "first")
    assert m.allocations[6] == (100, 150)


def test_best_fit_picks_smallest_hole():
    m = fragmented()
    m.malloc(6, 150, "best")
    assert m.allocations[6] == (500, 150)


def test_worst_fit_picks_largest_hole():
    m = fragmented()
    m.malloc(6, 150, "worst")
    assert m.allocations[6] == (800, 150)


def test_external_fragmentation_report(capsys):
    m = fragmented()
    capsys.readouterr()
    m.show_memory()
    out = capsys.readouterr().out

    assert "TOTAL FREE / EXTERNAL FRAGMENTATION: 900 KB" in out
    assert "LARGEST HOLE: 400 KB" in out


def test_fragmentation_blocks_large_request():
    m = fragmented()
    # 900 KB free in total, but the largest hole is only 400 KB.
    with pytest.raises(MiniOSError):
        m.malloc(6, 500, "first")


def test_free_makes_space_reusable():
    m = MemoryManager()
    m.init(100)
    m.malloc(1, 100, "first")
    m.free(1)
    m.malloc(2, 100, "first")
    assert m.allocations[2] == (0, 100)


def test_memory_errors():
    m = MemoryManager()
    with pytest.raises(MiniOSError):
        m.malloc(1, 10, "first")          # mem init not done
    m.init(100)
    m.malloc(1, 10, "first")
    with pytest.raises(MiniOSError):
        m.malloc(1, 10, "first")          # duplicate PID
    with pytest.raises(MiniOSError):
        m.malloc(2, 10, "random")         # bad strategy
    with pytest.raises(MiniOSError):
        m.free(99)                        # no such allocation
    with pytest.raises(MiniOSError):
        m.init(0)                         # size must be positive


def test_translate_pdf_selfcheck(capsys):
    m = MemoryManager()
    m.set_page_size(4096)
    m.set_page_table(1, [5, 2, 7, 1])
    capsys.readouterr()

    m.translate(1, 9000)
    assert "PAGE=2 OFFSET=808 FRAME=7 PHYSICAL=29480" in capsys.readouterr().out


def test_translate_page_beyond_table(capsys):
    m = MemoryManager()
    m.set_page_size(4096)
    m.set_page_table(1, [5, 2, 7, 1])
    capsys.readouterr()

    m.translate(1, 16400)
    assert "INVALID: page beyond page table." in capsys.readouterr().out


def test_translate_small_page_example(capsys):
    m = MemoryManager()
    m.set_page_size(256)
    m.set_page_table(1, [2, 4, 6])
    capsys.readouterr()

    m.translate(1, 300)
    assert "PAGE=1 OFFSET=44 FRAME=4 PHYSICAL=1068" in capsys.readouterr().out


def test_paging_errors():
    m = MemoryManager()
    with pytest.raises(MiniOSError):
        m.set_page_table(1, [1, 2])       # pagesize not set
    m.set_page_size(256)
    with pytest.raises(MiniOSError):
        m.translate(1, 10)                # no page table for PID
    m.set_page_table(1, [3])
    with pytest.raises(MiniOSError):
        m.translate(1, -5)                # negative address
