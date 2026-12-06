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


def algo_rows(data, workload, algo):
    """Rows of one algorithm on one workload (RR: only the chosen quantum)."""
    rows = data[(data["workload"] == workload) & (data["algo"] == algo)]
    if algo == "rr":
        rows = rows[rows["quantum"] == RR_QUANTUM]
    return rows


def plot_bars(data, column, ylabel, title, filename):
    """One bar chart per workload: mean of `column` per algorithm with
    95% confidence-interval error bars across the seeds."""
    # Lecture 7 (ch. 6): scheduling criteria. We average over the seeds
    # because one random workload could favour one algorithm by luck.
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, workload in zip(axes, WORKLOADS):
        means, errors = [], []
        for algo in ALGOS:
            mean, half = ci95(algo_rows(data, workload, algo)[column])
            means.append(mean)
            errors.append(half)
        ax.bar(ALGOS, means, yerr=errors, capsize=4, color="#4c78a8")
        ax.set_title("%s workload" % workload)
        ax.set_xlabel("Scheduling algorithm (RR quantum = %d)" % RR_QUANTUM)
        ax.set_ylabel(ylabel)
    fig.suptitle(title)
    fig.tight_layout()
    os.makedirs(PLOT_DIR, exist_ok=True)
    fig.savefig(os.path.join(PLOT_DIR, filename), dpi=120)
    plt.close(fig)


def plot_quantum(data, filename="rr_quantum.png"):
    """RR quantum versus waiting time (left) and switches (right)."""
    # Lecture 7 (ch. 6): Round Robin. A small quantum means many context
    # switches; a large quantum makes RR behave like FCFS.
    rr = data[data["algo"] == "rr"]
    fig, (ax_wt, ax_sw) = plt.subplots(1, 2, figsize=(11, 4))
    for workload in WORKLOADS:
        part = rr[rr["workload"] == workload]
        by_q = part.groupby("quantum")
        ax_wt.plot(by_q["avg_wt"].mean(), marker="o", label=workload)
        ax_sw.plot(by_q["switches"].mean(), marker="o", label=workload)
    ax_wt.set_title("RR: quantum vs average waiting time")
    ax_wt.set_xlabel("Time quantum (ticks)")
    ax_wt.set_ylabel("Average waiting time (ticks, log scale)")
    ax_wt.set_yscale("log")     # cpu waits are much larger than the others
    ax_sw.set_title("RR: quantum vs context switches")
    ax_sw.set_xlabel("Time quantum (ticks)")
    ax_sw.set_ylabel("Context switches per run (count)")
    for ax in (ax_wt, ax_sw):
        ax.set_xscale("log", base=2)
        ax.set_xticks([1, 2, 4, 8, 16])
        ax.set_xticklabels(["1", "2", "4", "8", "16"])
        ax.legend()
    fig.tight_layout()
    os.makedirs(PLOT_DIR, exist_ok=True)
    fig.savefig(os.path.join(PLOT_DIR, filename), dpi=120)
    plt.close(fig)


def summary_table(data):
    """Mean average waiting time per workload and algorithm (for the report)."""
    rows = []
    for workload in WORKLOADS:
        row = {"workload": workload}
        for algo in ALGOS:
            row[algo] = round(algo_rows(data, workload, algo)["avg_wt"].mean(), 1)
        rows.append(row)
    return pd.DataFrame(rows).set_index("workload")


def main():
    """Make all plots from results/bench.csv and print the summary."""
    # Lecture 7 (ch. 6): comparing scheduling algorithms. The benchmark
    # numbers become plots and one table, so the policies can be compared.
    data = load_data()
    plot_bars(data, "avg_wt", "Average waiting time (ticks)",
              "Average waiting time per algorithm (mean, 95% CI, 10 seeds)",
              "avg_wait.png")
    plot_quantum(data)
    fair = load_data("results/fairness.csv")
    plot_bars(fair, "max_wt", "Maximum waiting time (ticks)",
              "Longest wait of any process per algorithm (mean, 95% CI, 10 seeds)",
              "max_wait.png")
    plot_bars(data, "avg_rt", "Average response time (ticks)",
              "Average response time per algorithm (mean, 95% CI, 10 seeds)",
              "avg_response.png")
    print("Mean average waiting time (ticks), RR quantum = %d:" % RR_QUANTUM)
    print(summary_table(data))
    print("plots saved in %s/" % PLOT_DIR)


if __name__ == "__main__":
    main()
