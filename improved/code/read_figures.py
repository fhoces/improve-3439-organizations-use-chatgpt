"""Read the curves of Figure 3 and Appendix Figure A1 off the images in the paper's arXiv source, and test the last
step of the calculation on them.

  python3 code/read_figures.py ARXIV_SOURCE_DIR OUTDIR

ARXIV_SOURCE_DIR: the unpacked archive of https://arxiv.org/e-print/2608.12236 (not in this repository: its licence does
not allow copies). Output: figure_readings.csv and checks_printed.txt.

What it is: a check that the paper's two figures and its printed numbers agree, and that our last step gives the
printed numbers from the plotted values. What it is not: a calculation from data. The figures are the result.
"""
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokens_growth import BASE, END, PRINTED, three_numbers

STEM = "fig/enterprise_output_tokens_monthly_by_adoption_cohort"
# colours of the legend squares, in the order of the stack from the bottom
COLOURS = [(238, 243, 253), (179, 201, 250), (89, 104, 147), (226, 239, 205), (179, 220, 143),
           (101, 127, 73), (252, 241, 229), (255, 166, 129), (144, 102, 82)]
COHORTS = [str(q) for q in pd.period_range("2024Q1", "2026Q1", freq="Q")]
MONTHS = pd.period_range(BASE, END, freq="M")
TICK = (110, 110, 110)


def load(path):
    return np.array(Image.open(path).convert("RGB")).astype(int)


def runs(idx):
    """Centres of runs of neighbouring pixels."""
    idx = np.asarray(idx)
    return [g.mean() for g in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)] if len(idx) else []


def axes_of(img, y_from, y_to, x_tick_row):
    """Pixel of 0 and pixels per unit from the tick marks; pixel of each month from the date ticks."""
    ys = runs([y for y in range(y_from, y_to) if tuple(img[y, 184]) == TICK])   # top (largest) to bottom (0)
    unit = np.polyfit(range(len(ys)), ys[::-1], 1)
    xs = runs([x for x in range(190, img.shape[1]) if tuple(img[x_tick_row, x]) == TICK])
    dates = [pd.Timestamp(d) for d in ("2025-07-01", "2025-09-01", "2025-11-01", "2026-01-01", "2026-03-01")]
    assert len(xs) == len(dates)
    per_day = np.polyfit([d.toordinal() for d in dates], xs, 1)
    x_month = [np.polyval(per_day, m.to_timestamp().toordinal()) for m in MONTHS]
    return unit[1], -unit[0], x_month, ys, unit, xs, per_day


def column(img, x, y0, y1):
    """Edges in one pixel column: centre of the black line, and the border above each coloured band."""
    c = img[y0:y1, x]
    black = np.where(c.sum(axis=1) < 90)[0]
    black = black[black > 0]
    out = np.full(len(COLOURS), np.nan)
    if len(black) >= 2:
        g = np.split(black, np.where(np.diff(black) > 1)[0] + 1)[0]
        if len(g) >= 2:
            out[-1] = y0 + g.mean()
    pos = [np.where(np.abs(c - np.array(k)).max(axis=1) <= 2)[0] for k in COLOURS]
    for k in range(len(COLOURS) - 1):
        lo, hi = pos[k], pos[k + 1]
        if len(lo) >= 2 and len(hi) >= 2 and 0 < lo.min() - hi.max() <= 4:
            out[k] = y0 + (lo.min() + hi.max()) / 2
    return out


def read(img, y0, y1, axes):
    """Value of each edge at each month: a straight line is fitted on each side of the month and carried to it."""
    zero, per_unit, xm = axes[:3]
    out = np.full((len(MONTHS), len(COLOURS)), np.nan)
    gap = np.zeros_like(out)
    for i, x in enumerate(xm):
        ends = [[] for _ in COLOURS]
        for side in (-1, 1):
            if not 0 <= i + side < len(xm):
                continue
            xs = np.array([int(round(x + side * s)) for s in range(8, 60)])
            e = np.array([column(img, q, y0, y1) for q in xs])
            for k in range(len(COLOURS)):
                ok = ~np.isnan(e[:, k])
                if ok.sum() >= 20:
                    ends[k].append((zero - np.polyval(np.polyfit(xs[ok], e[ok, k], 1), x)) / per_unit)
        for k, v in enumerate(ends):
            if v:
                out[i, k] = np.mean(v)
                gap[i, k] = max(v) - min(v)
    return out, gap


def hide_line_on_axis(v):
    """The black line is 5 pixels thick. Below 0.03 its lower half is cut by the axis and its centre reads too high."""
    v = v.copy()
    v[v[:, 8] < 0.03, 8] = np.nan
    return v


def main(src, outdir):
    img3, imga = load(os.path.join(src, STEM + ".png")), load(os.path.join(src, STEM + "_by_scope.png"))
    parts = {
        "figure3_both": (img3, 62, 554, axes_of(img3, 60, 560, 559)),
        "figureA1_chatgpt": (imga, 62, 434, axes_of(imga, 60, 440, 439)),
        "figureA1_codex": (imga, 530, 902, axes_of(imga, 560, 908, 907)),
    }
    rows, lev, lines = [], {}, []
    say = lines.append
    say("Readings of the figures. Edges are cumulative: the value under each edge is the sum of the cohorts below it.")
    for name, (img, y0, y1, ax) in parts.items():
        fit = np.abs(np.polyval(ax[4], range(len(ax[3]))) - ax[3][::-1]).max() / ax[1]
        fx = np.abs(np.polyval(ax[6], [pd.Timestamp(d).toordinal() for d in
                    ("2025-07-01", "2025-09-01", "2025-11-01", "2026-01-01", "2026-03-01")]) - np.array(ax[5])).max()
        lev[name], gap = read(img, y0, y1, ax)
        lev[name] = hide_line_on_axis(lev[name])
        say(f"{name}: one pixel = {1/ax[1]:.4f}; worst tick against the fitted axis {fit:.4f} (vertical), "
            f"{fx:.2f} pixels (horizontal); worst gap between the two sides of a month {np.nanmax(gap):.4f}; "
            f"{np.isfinite(lev[name]).sum()} of {lev[name].size} edges readable")
        for i, m in enumerate(MONTHS):
            for k, q in enumerate(COHORTS):
                rows.append((name, str(m), "total" if k == 8 else "adopted by " + q, round(lev[name][i, k], 4)))
    pd.DataFrame(rows, columns=["figure", "month", "edge", "value"]).to_csv(
        os.path.join(outdir, "figure_readings.csv"), index=False)

    f3 = lev["figure3_both"]
    say("")
    say("1. Our last step on the values plotted in Figure 3 (PDF page 26), against the paper's words: sevenfold, roughly fourfold, about half")
    t = pd.DataFrame([(MONTHS[i], pd.Period(q, "Q"), v) for i in (0, len(MONTHS) - 1)
                      for q, v in (("2025Q2", f3[i, 5] if i else f3[i, 8]),
                                   ("2026Q1", f3[i, 8] - (f3[i, 5] if i else f3[i, 8])))],
                     columns=["month", "cohort", "total"])
    for k, v in three_numbers(t).items():
        say(f"   {k}: {v:.3f}, paper {PRINTED[k]:g}, " +
            ("agrees when rounded" if round(v) == PRINTED[k] else "DIFFERS"))
    say(f"   total in June 2025: {f3[0, 8]:.3f}, expected 1")

    say("")
    say("2. Figure A1 (ChatGPT plus Codex) against Figure 3, totals")
    a, b = lev["figureA1_chatgpt"], lev["figureA1_codex"]
    for i, m in enumerate(MONTHS):
        if np.isnan(b[i, 8]):
            say(f"   {m}: Codex line lies on the axis, not readable")
        else:
            s = a[i, 8] + b[i, 8]
            say(f"   {m}: {a[i, 8]:.3f} + {b[i, 8]:.3f} = {s:.3f}, Figure 3 {f3[i, 8]:.3f}, difference {s - f3[i, 8]:+.3f}")
    d = (a + b - f3)
    ok = np.isfinite(d)
    say(f"   all readable edges ({ok.sum()}, cohorts and totals): largest difference {np.abs(d[ok]).max():.3f}")

    say("")
    say("3. Share of Codex in all output tokens, read off Figure A1 (PDF page 55)")
    for i in range(len(MONTHS)):
        if np.isfinite(b[i, 8]):
            say(f"   {MONTHS[i]}: {100 * b[i, 8] / (a[i, 8] + b[i, 8]):.0f} percent")
    use = np.where(np.isfinite(b[:, 8]), b[:, 8], 0.0)       # zero where the line lies on the axis
    say(f"   all ten months together: {100 * use.sum() / (a[:, 8] + use).sum():.0f} percent")
    say(f"   share of the growth from June 2025 to March 2026 that is Codex: "
        f"{100 * b[-1, 8] / (a[-1, 8] + b[-1, 8] - a[0, 8]):.0f} percent (June taken as zero)")
    say(f"   ChatGPT alone, March 2026 over June 2025: {a[-1, 8] / a[0, 8]:.2f}")

    say("")
    say("4. Which rule puts weeks in months? Month-on-month growth of tokens per day or per week in Figure 3, under four")
    say("   readings of the horizontal axis. The smoother the series, the more plausible the reading. An inference, not proof.")
    say("   It speaks against whole weeks that begin on one day for all firms. It cannot tell calendar months from whole weeks")
    say("   that begin on each firm's own adoption day, because those spread evenly over the days of a month.")
    days = pd.date_range("2025-06-01", "2026-03-31")
    for name, keep in (("calendar months (tokens per day)", days),
                       ("whole weeks by their Monday", days[days.weekday == 0]),
                       ("whole weeks by their Sunday", days[days.weekday == 6]),
                       ("whole weeks by their Thursday", days[days.weekday == 3])):
        n = pd.Series(1, index=keep.to_period("M")).groupby(level=0).sum().reindex(MONTHS).values
        r = f3[1:, 8] / n[1:] / (f3[:-1, 8] / n[:-1])
        say(f"   {name}: " + " ".join(f"{x:.2f}" for x in r) + f"; standard deviation of the logs {np.log(r).std(ddof=1):.2f}"
            f"; units in June 2025 and March 2026: {n[0]} and {n[-1]}")
    text = "\n".join(lines)
    with open(os.path.join(outdir, "checks_printed.txt"), "w") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
