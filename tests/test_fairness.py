"""Tests for the M6 fairness numbers (max waiting time, Jain's index)."""
import pytest

from minios.bench import FAIRNESS_COLUMNS, fairness, jain_index, run_fairness


def test_jain_index_equal_waits_is_one():
    assert jain_index([5, 5, 5]) == 1.0


def test_jain_index_sample_fcfs_waits():
    # waits of the sample workload under FCFS are 0, 4, 6 and 13
    assert jain_index([0, 4, 6, 13]) == pytest.approx(0.5984, rel=1e-3)


def test_jain_index_all_zero_is_one():
    assert jain_index([0, 0]) == 1.0
def test_fairness_row_has_the_right_columns():
    row = fairness("mixed", 1, "fcfs")
    assert list(row.keys()) == FAIRNESS_COLUMNS


def test_run_fairness_has_270_rows():
    assert len(run_fairness()) == 270

