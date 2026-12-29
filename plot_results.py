# VisionUAV-Navigation 6.1.0 - Sidharth Mohan Nair
# 2026-12-26: first version.
"""Draw the graph of the README from results/benchmark.csv.

    python benchmark.py path/to/odm_data_aukerman/images --save results/benchmark.csv
    python plot_results.py
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from points import MIN_AGREE

HERE = Path(__file__).parent / "results"
INK, GREY = "#191919", "#666666"
GROUPS = [("agree_same_flight", "Map from the\nsame flight", "#257de0"),
          ("agree_area_erased", "Same map, photo's\nown area erased", "#f47230"),
          ("agree_public_map", "Public map,\nanother year", "#00b894")]


def spread(values, step=0.022, height=2.1):
    """Sideways positions, so that dots with nearly the same value do not cover each other."""
    placed = []
    for v in values:
        k = 0
        while True:
            x = step * ((k + 1) // 2) * (1 if k % 2 else -1)
            if all(abs(x - px) >= step * 0.99 or abs(v - pv) >= height for px, pv in placed):
                break
            k += 1
        placed.append((x, v))
    return [x for x, _ in placed]


def main():
    with open(HERE / "benchmark.csv", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == "test"]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": INK})
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=160)
    for i, (key, _, colour) in enumerate(GROUPS):
        group = sorted((r for r in rows if r[key] != ""), key=lambda r: int(r[key]))
        values = [int(r[key]) for r in group]
        for r, v, x in zip(group, values, spread(values)):
            refused = key == "agree_same_flight" and v >= MIN_AGREE and r["answer_same_flight"] != "found"
            ax.plot(i + x, v, "o", ms=8.5 if refused else 6.5, mew=2 if refused else 0.7,
                    mfc="white" if refused else colour, mec=INK if refused else "white", zorder=4 if refused else 3)
            if refused:
                name = r["photo"].split(".")[0]
                ax.annotate(f"{name}: refused by the shape check", (i + x, v), (0.31, v), va="center",
                            fontsize=11, arrowprops=dict(arrowstyle="-", color=GREY, lw=1, shrinkB=6), zorder=2)

    ax.axhline(MIN_AGREE, color=INK, lw=1.5, ls=(0, (5, 3)), zorder=2)
    ax.text(2.45, MIN_AGREE + 1.5, f"limit: {MIN_AGREE} points", ha="right", fontsize=11)
    counts = [sum(r[key] != "" for r in rows) for key, _, _ in GROUPS]
    ax.set_xticks(range(3), [f"{name}\n({n} photos)" for (_, name, _), n in zip(GROUPS, counts)])
    ax.set_xlim(-0.35, 2.5)
    ax.set_ylim(-3, 115)
    ax.set_ylabel("Agreeing points", color=GREY)
    ax.set_title("Only photos on the matching map pass the limit", loc="left", fontsize=15, fontweight="bold", pad=14)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.tick_params(axis="y", colors=GREY)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.tight_layout()
    fig.savefig(HERE / "agreeing_points.png")
    print(f"Graph saved: {HERE / 'agreeing_points.png'}, dots per group: {counts}")


if __name__ == "__main__":
    main()
