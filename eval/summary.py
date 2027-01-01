"""Summarizes both runs of the evaluation: success of every model, Wilson interval 95%, and a graph.

Run: python -m pip install matplotlib
     python eval/summary.py
The graph is saved in eval/graph.png.
"""
import csv
from math import sqrt
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
RUNS = {"run 1": "results_run1.csv", "run 2": "results.csv"}
TYPES = {"רגילה": "regular", "מקרה קצה": "edge", "בלי תשובה": "no answer"}


def wilson(c, r, z=1.96):
    """The range where the real success rate probably is, when c of r runs succeeded."""
    p = c / r
    middle = (p + z * z / (2 * r)) / (1 + z * z / r)
    half = z * sqrt(p * (1 - p) / r + z * z / (4 * r * r)) / (1 + z * z / r)
    return middle - half, middle + half


def count(rows):
    return sum(row["correct"] == "yes" for row in rows), len(rows)


def summarize(rows):
    """Returns for every model: correct, total, low, high, and the counts of every type."""
    result = {}
    for model in dict.fromkeys(row["model"] for row in rows):
        mine = [row for row in rows if row["model"] == model]
        c, r = count(mine)
        low, high = wilson(c, r)
        result[model] = {"c": c, "r": r, "low": low, "high": high, "types": {
            name: count([row for row in mine if row["type"] == hebrew])
            for hebrew, name in TYPES.items()}}
    return result


def draw(summary, file=FOLDER / "graph.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
    names = list(summary)
    for y, name in enumerate(reversed(names)):
        s = summary[name]
        rate = 100 * s["c"] / s["r"]
        ax.errorbar(rate, y, xerr=[[rate - 100 * s["low"]], [100 * s["high"] - rate]], fmt="o",
                    color="#2f5d8c", markersize=10, elinewidth=2, capsize=6, capthick=2)
        ax.annotate(f"{s['c']}/{s['r']} = {rate:.0f}%", (rate, y), xytext=(0, 12),
                    textcoords="offset points", ha="center", color="#1f2937", fontsize=12)
        for edge, side in ((s["low"], "right"), (s["high"], "left")):
            ax.annotate(f"{100 * edge:.0f}%", (100 * edge, y), color="#4b5563", fontsize=11,
                        xytext=(-9 if side == "right" else 9, 0), textcoords="offset points",
                        ha=side, va="center")
    ax.set_yticks(range(len(names)), reversed(names), fontsize=12, color="#1f2937")
    ax.set_ylim(-0.5, len(names) - 0.4)
    ax.set_xlim(50, 102)
    ax.set_xticks(range(50, 101, 10), [f"{x}%" for x in range(50, 101, 10)], color="#4b5563")
    ax.grid(axis="x", color="#e2e8f0")
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c5cfdd")
    fig.tight_layout()
    fig.savefig(file)


def main():
    runs = {}
    for run, file in RUNS.items():
        with open(FOLDER / file, newline="", encoding="utf-8-sig") as f:
            runs[run] = summarize(list(csv.DictReader(f)))
    summary = {f"{model}, {run}": runs[run][model] for model in runs["run 1"] for run in RUNS}
    for name, s in summary.items():
        types = ", ".join(f"{t} {c}/{r}" for t, (c, r) in s["types"].items())
        print(f"{name}: {s['c']}/{s['r']}, Wilson 95% [{s['low']:.2f}, {s['high']:.2f}], {types}")
    draw(summary)


if __name__ == "__main__":
    main()
