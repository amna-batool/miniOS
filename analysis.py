"""analysis.py - plots and summary table from results/bench.csv (M6).

Lecture 7 (ch. 6): compare scheduling algorithms with the criteria
waiting time, response time and context switches. pandas and matplotlib
are allowed only in this file (rule C1).
"""
import math
import os

import matplotlib
matplotlib.use("Agg")           # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

CSV_PATH = "results/bench.csv"
PLOT_DIR = "results/plots"
WORKLOADS = ["cpu", "interactive", "mixed"]
ALGOS = ["fcfs", "sjf", "srtf", "priority", "rr"]
RR_QUANTUM = 4                  # the RR quantum used in the bar charts

# t values for a 95% confidence interval, indexed by degrees of freedom
# (number of seeds - 1). With 10 seeds the value is 2.262.
T_95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
        7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}


def load_data(path=CSV_PATH):
    """Read bench.csv. The quantum column is empty for non-RR rows."""
    return pd.read_csv(path)


def ci95(values):
    """Return (mean, half-width of the 95% confidence interval)."""
    n = len(values)
    mean = values.mean()
    if n < 2:
        return mean, 0.0
    sem = values.std(ddof=1) / math.sqrt(n)     # standard error
    return mean, T_95.get(n - 1, 1.96) * sem
