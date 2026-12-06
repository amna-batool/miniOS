"""Tests for analysis.py: confidence interval and summary table."""
import pandas as pd
import pytest

from analysis import ci95, summary_table, load_data


def test_ci95_known_values():
    mean, half = ci95(pd.Series([1, 2, 3]))
    assert mean == 2
    assert half == pytest.approx(2.4843, rel=1e-3)


def test_ci95_single_value_has_no_interval():
    assert ci95(pd.Series([5.0])) == (5.0, 0.0)


def test_summary_table_has_all_workloads_and_algos():
    table = summary_table(load_data())
    assert list(table.index) == ["cpu", "interactive", "mixed"]
    assert list(table.columns) == ["fcfs", "sjf", "srtf", "priority", "rr"]
