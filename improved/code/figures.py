"""Draw Figure 3 and Appendix Figure A1 from monthly.csv, the output of tokens_growth.py.

  python3 code/figures.py OUTDIR/monthly.csv OUTDIR
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def panel(ax, t, col, title):
    w = t.pivot(index="month", columns="cohort", values=col)
    x = pd.PeriodIndex(w.index, freq="M").to_timestamp()
    ax.stackplot(x, w.T.values, labels=list(w.columns), colors=plt.cm.tab20.colors, edgecolor="white", linewidth=0.5)
    ax.plot(x, w.sum(axis=1), color="black", linewidth=2, label="Total")
    ax.axhline(1, color="grey", linestyle="--", linewidth=1)
    ax.set_title(title, loc="left")
    ax.set_ylabel("Monthly output tokens\n(both products, June 2025 = 1)")
    ax.set_ylim(bottom=0)
    ax.set_xticks(x[1::2], [d.strftime("%b %Y") for d in x[1::2]])


def main(path, outdir):
    t = pd.read_csv(path, dtype={"cohort": str})
    fig, ax = plt.subplots(figsize=(8, 5))
    panel(ax, t, "index_total", "ChatGPT + Codex")
    ax.legend(title="Adoption cohort", ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    fig.savefig(os.path.join(outdir, "figure3.png"), dpi=150, bbox_inches="tight")
    fig, axes = plt.subplots(2, 1, figsize=(8, 8), sharex=True, sharey=True)
    panel(axes[0], t, "index_chatgpt", "ChatGPT")
    panel(axes[1], t, "index_codex", "Codex")
    axes[1].legend(title="Adoption cohort", ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=False)
    fig.savefig(os.path.join(outdir, "figureA1.png"), dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
