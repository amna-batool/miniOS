import pytest

from minios.paging import fifo, lru, optimal


REFERENCE = [1, 2, 3, 1, 4, 5]


def test_fifo_page_faults():
    result = fifo(REFERENCE, 3)
    assert result["faults"] == 5
    assert result["hits"] == 1


def test_lru_page_faults():
    result = lru(REFERENCE, 3)
    assert result["faults"] == 5
    assert result["hits"] == 1


def test_optimal_page_faults():
    result = optimal(REFERENCE, 3)
    assert result["faults"] == 5
    assert result["hits"] == 1


def test_fifo_history():
    result = fifo([1, 2, 3, 4], 3)
    assert result["history"][-1] == [2, 3, 4]


def test_algorithms_reject_zero_frames():
    for algorithm in (fifo, lru, optimal):
        with pytest.raises(ValueError):
            algorithm([1, 2, 3], 0)


def test_empty_reference_string():
    for algorithm in (fifo, lru, optimal):
        result = algorithm([], 3)
        assert result["faults"] == 0
        assert result["hits"] == 0
